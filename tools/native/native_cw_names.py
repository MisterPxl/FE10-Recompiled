"""CodeWarrior (MWCC) mangled names, read into the form llvm-cxxfilt gives Itanium names, so that a game name
(fn_XXXXXXXX, renamed in units.json or symbols.txt to a CodeWarrior name) can be matched to the symbol clang
emits for the same function in a native object.

Covers what NW4R uses: qualified names (Q<n>), const methods, the builtin types, pointers, references, const,
unsigned, function pointers (F..._<ret>) and arrays. Names that it cannot read return None (they are reported,
never guessed): templates and operators other than the constructor, destructor and assignment.
"""

BUILTIN = {'v': 'void', 'b': 'bool', 'c': 'char', 's': 'short', 'i': 'int', 'l': 'long', 'x': 'long long',
           'f': 'float', 'd': 'double', 'w': 'wchar_t', 'e': '...'}


class _Reader:
    def __init__(self, text: str):
        self.text, self.pos = text, 0

    def peek(self) -> str:
        return self.text[self.pos] if self.pos < len(self.text) else ''

    def take(self) -> str:
        c = self.peek()
        self.pos += 1
        return c

    def number(self) -> int:
        start = self.pos
        while self.peek().isdigit():
            self.pos += 1
        if start == self.pos:
            raise ValueError('number expected')
        return int(self.text[start:self.pos])

    def name(self) -> str:
        length = self.number()
        part = self.text[self.pos:self.pos + length]
        self.pos += length
        if '<' in part:
            raise ValueError('template')
        return part

    def qualified(self) -> list[str]:
        if self.peek() == 'Q':
            self.take()
            count = int(self.take())
            return [self.name() for _ in range(count)]
        return [self.name()]

    def type(self) -> str:
        quals = []
        while self.peek() in ('C', 'V', 'U', 'S'):
            quals.append(self.take())
        c = self.peek()
        if c == 'P' or c == 'R':
            self.take()
            inner = self.type()
            suffix = '*' if c == 'P' else '&'
            base = _join_pointer(inner, suffix)
        elif c == 'F':
            self.take()
            params = self.params(stop='_')
            self.take()  # '_'
            ret = self.type()
            return _function_type(ret, params, quals)
        elif c == 'A':
            self.take()
            size = self.number()
            if self.take() != '_':
                raise ValueError('array')
            return f'{self.type()} [{size}]'
        elif c == 'Q' or c.isdigit():
            base = '::'.join(self.qualified())
        elif c in BUILTIN:
            self.take()
            base = BUILTIN[c]
            if 'U' in quals:
                base = 'unsigned ' + base
            elif 'S' in quals and c == 'c':
                base = 'signed char'
        else:
            raise ValueError(f'type {c!r}')
        if 'V' in quals:
            base += ' volatile'
        if 'C' in quals:
            base += ' const'
        return base

    def params(self, stop: str = '') -> list[str]:
        params = []
        while self.peek() and self.peek() != stop:
            params.append(self.type())
        return params


def _join_pointer(inner: str, suffix: str) -> str:
    if '(*)' in inner or '(&)' in inner:  # pointer to a function pointer: rare, keep the text readable
        return inner.replace('(', '(' + suffix, 1)
    if inner.endswith(')') and '(' in inner and not inner.startswith('('):
        # a function type: "void (int)" -> "void (*)(int)"
        ret, args = inner.split(' (', 1)
        return f'{ret} ({suffix})({args}'
    return inner + suffix


def _function_type(ret: str, params: list[str], quals: list[str]) -> str:
    args = ', '.join(p for p in params if p != 'void')
    return f'{ret} ({args})'


SPECIAL = {'__ct': None, '__dt': None, '__as': 'operator='}


def demangle(symbol: str) -> str | None:
    """'InitSoundSystem__Q34nw4r3snd11SoundSystemFll' -> 'nw4r::snd::SoundSystem::InitSoundSystem(long, long)'.
    Free functions and static data without a class are returned as they are when they carry no '__'."""
    if symbol.startswith('@') or '<' in symbol:
        return None
    split = symbol.find('__', 1)
    if split < 0:
        return None
    base, rest = symbol[:split], symbol[split + 2:]
    if symbol.startswith('__'):
        split = symbol.find('__', 2)
        base, rest = symbol[:split], symbol[split + 2:]
    try:
        reader = _Reader(rest)
        scope: list[str] = []
        if reader.peek() == 'Q' or reader.peek().isdigit():
            scope = reader.qualified()
        const = False
        if reader.peek() == 'C':
            reader.take()
            const = True
        if reader.peek() != 'F':
            if reader.peek():
                return None
            if base in SPECIAL or not scope:
                return None
            return '::'.join([*scope, base])  # static data member
        reader.take()
        params = reader.params()
        if reader.pos != len(reader.text):
            return None
    except (ValueError, IndexError):
        return None
    if base == '__ct':
        if not scope:
            return None
        base = scope[-1]
    elif base == '__dt':
        if not scope:
            return None
        base = '~' + scope[-1]
    elif base in SPECIAL:
        base = SPECIAL[base]
    elif base.startswith('__'):
        return None
    args = ', '.join(p for p in params if p != 'void')
    name = '::'.join([*scope, base])
    return f'{name}({args})' + (' const' if const else '')
