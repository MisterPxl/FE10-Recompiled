"""Give the Proc payload views of the game the native Proc header.

On the console a Proc header is 0x30 bytes and the data of each kind of procedure starts at 0x30. The
game reads that data through views: structures whose first member is a byte array covering the
header (``u8 pad[0x30]``, or longer when the view skips the first fields), or raw offsets
(``M2C_FIELD(arg0, s32 *, 0x34)``, ``*(int*)(p + 0x34)``). The native header (rJ_800799AC/proc.h) is ten
pointers and seven bytes, so the data starts at FE10_PROC_PAYLOAD_OFFSET and these views write over
the links of the header.

Nothing here names a procedure. The views are found from the DOL: every function a Proc script calls
with its procedure (native_dol_proc_scripts.script_callbacks) is located in the sources, and the type
of its first parameter, or of a cast of it, is the view. The callbacks of one script, and the scripts
that share a view, form one group. Every view of a group contributes facts: where it keeps pointers
and where it keeps scalars, as Wii offsets. Pointers are four bytes on the console and eight here,
so one group has one native layout:

    native(o) = FE10_PROC_PAYLOAD_OFFSET + (o - 0x30) + four bytes for each pointer before o,
                plus the padding that puts each pointer on eight bytes,

and header offsets below 0x30 map to the fields of the native header. A group is converted only when
all its views can be read and agree; otherwise each of its views is reported with the reason and left
as it is. Each converted structure keeps its original in the #else of a TARGET_PC block and is
followed by offset checks the compiler enforces; each converted function with raw offsets is copied
whole into the TARGET_PC branch with the offsets rewritten.

check_native_proc_payloads.py reports the plan (LAST_PLAN) and checks the native header.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
import json
import re
from typing import Callable

import native_proc_payload_evidence as proc_evidence

GAME = 'src/game'
WII_HEADER: int = 0x30
WII_CAPACITY: int = 0xB0
PAYLOAD: str = 'FE10_PROC_PAYLOAD_OFFSET'
NATIVE_PORT = Path(__file__).resolve().parents[3] / 'native-port'

# ---------------------------------------------------------------------------------------------------
# Preprocessor: which parts of a file the native build compiles.

DIRECTIVE = re.compile(r'^[ \t]*#[ \t]*(if|ifdef|ifndef|elif|else|endif)\b(.*)$', re.M)


def inactive_spans(text: str) -> list[tuple[int, int]]:
    """Spans the native build skips: the #else of `#if TARGET_PC` and the body of `#if !TARGET_PC`."""
    spans: list[tuple[int, int]] = []
    stack: list[tuple[bool | None, int | None]] = []   # (known value on PC, start of an inactive span)
    for match in DIRECTIVE.finditer(text):
        kind, rest = match[1], match[2].strip()
        if kind in ('if', 'ifdef', 'ifndef'):
            value: bool | None = None
            if kind == 'if' and re.fullmatch(r'TARGET_PC|defined\s*\(?\s*TARGET_PC\s*\)?', rest):
                value = True
            elif kind == 'if' and re.fullmatch(r'!\s*TARGET_PC|!\s*defined\s*\(?\s*TARGET_PC\s*\)?', rest):
                value = False
            elif kind == 'ifdef' and rest == 'TARGET_PC':
                value = True
            elif kind == 'ifndef' and rest == 'TARGET_PC':
                value = False
            stack.append((value, match.end() if value is False else None))
        elif kind in ('else', 'elif') and stack:
            value, start = stack[-1]
            if start is not None:
                spans.append((start, match.start()))
            if value is None:
                stack[-1] = (None, None)
            else:
                stack[-1] = (not value, match.end() if value else None)
        elif kind == 'endif' and stack:
            value, start = stack.pop()
            if start is not None:
                spans.append((start, match.start()))
    return spans


def active(spans: list[tuple[int, int]], position: int) -> bool:
    return not any(start <= position < end for start, end in spans)


def strip_comments(text: str) -> str:
    """The text with comments blanked, offsets unchanged."""
    def blank(match: re.Match) -> str:
        return re.sub(r'[^\n]', ' ', match[0])
    return re.sub(r'/\*.*?\*/|//[^\n]*|"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'', lambda m: blank(m)
                  if m[0].startswith('/') else m[0], text, flags=re.S)


def matching(text: str, start: int, opening: str = '{', closing: str = '}') -> int:
    """Index just after the bracket that closes the one at `start`."""
    depth: int = 0
    for index in range(start, len(text)):
        if text[index] == opening:
            depth += 1
        elif text[index] == closing:
            depth -= 1
            if depth == 0:
                return index + 1
    raise ValueError('unbalanced brackets')


# ---------------------------------------------------------------------------------------------------
# Types and structure layouts, on the console.

@dataclass(frozen=True)
class Layout:
    """Size, alignment and pointer offsets of a type on the console."""
    size: int
    align: int
    pointers: tuple[int, ...] = ()
    scalars: tuple[tuple[int, int], ...] = ()   # (offset, size) of the non-pointer leaves
    # Starts and ends of the aggregates that hold pointers: natively aligned on a pointer.
    boundaries: tuple[int, ...] = ()


def scalar(size: int, align: int | None = None) -> Layout:
    return Layout(size, align or size, (), ((0, size),))


POINTER = Layout(4, 4, (0,), ())
BASE_TYPES: dict[str, Layout] = {
    **{name: scalar(1) for name in ('u8', 's8', 'char', 'bool', '_Bool', 'BOOL8', 'GXBool', 'uchar', 'int8_t',
                                     'uint8_t')},
    **{name: scalar(2) for name in ('u16', 's16', 'short', 'int16_t', 'uint16_t', 'wchar_t')},
    **{name: scalar(4) for name in ('u32', 's32', 'int', 'unsigned', 'long', 'f32', 'float', 'BOOL', 'int32_t',
                                     'uint32_t', 'OSTime32')},
    **{name: scalar(8) for name in ('u64', 's64', 'f64', 'double', 'int64_t', 'uint64_t', 'OSTime')},
    # Pointer-sized integers grow like pointers.
    **{name: POINTER for name in ('uintptr_t', 'intptr_t', 'size_t', 'ptrdiff_t')},
}
QUALIFIERS = frozenset({'const', 'volatile', 'struct', 'union', 'enum', 'class', 'typename', 'mutable'})
# Parameter and cast types that are no structure view of the procedure data.
NOT_VIEWS = frozenset(BASE_TYPES) | {'void', 'Proc'}


class Unknown(Exception):
    """A layout the parser cannot establish."""


@dataclass
class Member:
    name: str
    offset: int            # console offset in the structure
    layout: Layout
    pad: bool              # a byte array that only reserves space
    span: tuple[int, int]  # declaration in the comment-free body, for rewriting pads
    count: int = 1
    dims: str = ''


@dataclass
class TypeIndex:
    """Structures and typedefs visible from a file: its own, then its includes, then unique names."""
    tree: Path
    source: Callable[[Path], str]

    def __post_init__(self) -> None:
        self.files: dict[Path, tuple[dict[str, str], dict[str, str], list[Path]]] = {}
        self.closures: dict[Path, list[Path]] = {}

    def parsed(self, path: Path):
        if path not in self.files:
            text = strip_comments(self.source(path))
            spans = inactive_spans(text)
            structs: dict[str, str] = {}
            typedefs: dict[str, str] = {}
            for definition in struct_definitions(text, spans):
                if not definition.base:
                    structs.setdefault(definition.name, definition.body)
            for match in re.finditer(r'\btypedef\s+([^;{}()]+?)\s*\b(\w+)\s*((?:\[[^\]]*\])*)\s*;', text):
                if active(spans, match.start()):
                    typedefs.setdefault(match[2], match[1] + ' ' + match[3])
            for match in re.finditer(r'\btypedef\s+[^;{}]*?\(\s*\*\s*(\w+)\s*\)\s*\([^;]*\)\s*;', text):
                typedefs.setdefault(match[1], 'void *')
            includes = []
            for match in re.finditer(r'^[ \t]*#[ \t]*include[ \t]*"([^"]+)"', text, re.M):
                if not active(spans, match.start()):
                    continue
                for base in (self.tree / 'src', self.tree / path.parent, NATIVE_PORT):
                    candidate = (base / match[1])
                    if candidate.exists():
                        includes.append(candidate.relative_to(self.tree) if candidate.is_relative_to(self.tree)
                                        else candidate)
                        break
            self.files[path] = (structs, typedefs, includes)
        return self.files[path]

    def closure(self, path: Path) -> list[Path]:
        if path in self.closures:
            return self.closures[path]
        seen: list[Path] = []
        pending = [path]
        while pending:
            current = pending.pop(0)
            if current in seen:
                continue
            seen.append(current)
            try:
                pending.extend(self.parsed(current)[2])
            except OSError:
                continue
        self.closures[path] = seen
        return seen

    def lookup(self, path: Path, name: str) -> tuple[str, str] | None:
        """('struct', body) or ('typedef', declaration) for `name` as seen from `path`."""
        for current in self.closure(path):
            try:
                structs, typedefs, _ = self.parsed(current)
            except OSError:
                continue
            if name in structs:
                return 'struct', structs[name]
            if name in typedefs:
                return 'typedef', typedefs[name]
        return None


def evaluate(expression: str) -> int:
    expression = expression.strip()
    if not re.fullmatch(r'[0-9A-Fa-fxX+\-*/()\s]+', expression):
        raise Unknown(f'dimension {expression!r}')
    try:
        value = eval(expression.replace('/', '//'), {'__builtins__': {}})  # digits and operators only
    except Exception as exc:
        raise Unknown(f'dimension {expression!r}') from exc
    return int(value)


def type_layout(index: TypeIndex, path: Path, base: str, depth: int = 0) -> Layout:
    words = [word for word in base.replace('*', ' * ').split() if word not in QUALIFIERS]
    if '*' in words:
        return POINTER
    if re.search(r'\bptr32\s*<|FE10_P32|FE10_VM_ADDRESS\s*\(', base):
        return scalar(4)
    if '(' in base:
        raise Unknown(f'type from a macro {base.strip()[:40]!r}')
    if not words:
        raise Unknown('empty type')
    name = ' '.join(words)
    if name in ('unsigned char', 'signed char'):
        return scalar(1)
    if name in ('unsigned short', 'short int', 'unsigned short int'):
        return scalar(2)
    if name in ('unsigned int', 'signed int', 'unsigned long', 'long int', 'signed'):
        return scalar(4)
    if name in ('long long', 'unsigned long long'):
        return scalar(8)
    if len(words) > 1:
        name = words[-1]
    if name in BASE_TYPES:
        return BASE_TYPES[name]
    if depth > 8:
        raise Unknown(f'type {name}')
    if re.match(r'enum\b', base.strip()):
        return scalar(4)
    found = index.lookup(path, name)
    if found is None:
        raise Unknown(f'type {name}')
    kind, text = found
    if kind == 'struct':
        members, layout, _ = parse_members(index, path, text, depth + 1)
        return aggregate(layout)
    dims = re.findall(r'\[([^\]]*)\]', text)
    inner = type_layout(index, path, re.sub(r'\[[^\]]*\]', '', text), depth + 1)
    return repeat(inner, dims)


def aggregate(layout: Layout) -> Layout:
    """`layout` as a member: a structure holding pointers starts and ends on a native pointer boundary."""
    if not layout.pointers:
        return layout
    return Layout(layout.size, layout.align, layout.pointers, layout.scalars,
                  tuple(sorted({0, layout.size, *layout.boundaries})))


def repeat(layout: Layout, dims: list[str]) -> Layout:
    count: int = 1
    for dim in dims:
        count *= evaluate(dim)
    if count == 1:
        return layout
    pointers = tuple(i * layout.size + p for i in range(count) for p in layout.pointers)
    scalars = tuple((i * layout.size + o, s) for i in range(count) for o, s in layout.scalars)
    boundaries = tuple(sorted({i * layout.size + b for i in range(count) for b in layout.boundaries}))
    return Layout(layout.size * count, layout.align, pointers, scalars, boundaries)


def split_top(text: str, separator: str) -> list[tuple[int, str]]:
    """Pieces of `text` split at `separator` outside brackets, with their start offsets."""
    pieces: list[tuple[int, str]] = []
    depth: int = 0
    start: int = 0
    for index, char in enumerate(text):
        if char in '([{<':
            depth += 1
        elif char in ')]}>':
            depth -= 1
        elif char == separator and depth == 0:
            pieces.append((start, text[start:index]))
            start = index + 1
    pieces.append((start, text[start:]))
    return pieces


def statements(body: str) -> list[tuple[int, int, str]]:
    """Member statements of a structure body: (start, end, text), member functions dropped."""
    result: list[tuple[int, int, str]] = []
    depth: int = 0
    start: int = 0
    index: int = 0
    while index < len(body):
        char = body[index]
        if char in '({[':
            depth += 1
        elif char in ')}]':
            depth -= 1
            if char == '}' and depth == 0 and '(' in body[start:index] and \
                    body[start:body.index('{', start)].rstrip().endswith((')', 'const')):
                start = index + 1   # inline member function
        elif char == ';' and depth == 0:
            result.append((start, index, body[start:index]))
            start = index + 1
        index += 1
    return result


def parse_members(index: TypeIndex, path: Path, body: str, depth: int = 0,
                  header: int | None = None) -> tuple[list[Member], Layout, bool]:
    """Members of a structure body with console offsets. `header` fixes the size of the first byte
    array (an adapted view). Returns (members, layout, is_union)."""
    members: list[Member] = []
    offset: int = 0
    align: int = 1
    pointers: list[int] = []
    scalars: list[tuple[int, int]] = []
    boundaries: list[int] = []
    for start, end, statement in statements(body):
        base: str = ''
        text = re.sub(r'^\s*(?:public|private|protected)\s*:', '', statement).strip()
        lead = len(statement) - len(statement.lstrip())
        if not text or re.match(r'(static|typedef|using|friend|enum\s+\w*\s*\{|template)\b', text):
            continue
        if re.search(r'\bvirtual\b', text):
            raise Unknown('virtual function')
        if ':' in re.sub(r'::', '', text) and not re.search(r'\?', text) and re.search(r'\w\s*:\s*\d', text):
            raise Unknown('bit-field')
        nested = re.match(r'(struct|union)\s*(\w*)\s*\{', text)
        declarators: list[tuple[str, Layout, str, int]] = []
        if nested:
            close = matching(text, text.index('{'))
            inner, inner_layout, is_union = parse_members(index, path, text[text.index('{') + 1:close - 1],
                                                          depth + 1)
            inner_layout = union_layout(inner) if nested[1] == 'union' else aggregate(inner_layout)
            names = text[close:].strip()
            if not names:
                # Anonymous member: its fields belong to the enclosing structure.
                offset = (offset + inner_layout.align - 1) // inner_layout.align * inner_layout.align
                for member in inner:
                    inner_offset = offset if nested[1] == 'union' else offset + member.offset
                    members.append(Member(member.name, inner_offset, member.layout, False, (start + lead, end),
                                          member.count, member.dims))
                pointers.extend(offset + p for p in inner_layout.pointers)
                scalars.extend((offset + o, s) for o, s in inner_layout.scalars)
                boundaries.extend(offset + b for b in inner_layout.boundaries)
                offset += inner_layout.size
                align = max(align, inner_layout.align)
                continue
            for _, declarator in split_top(names, ','):
                decl = re.fullmatch(r'\s*(\**)\s*(\w+)\s*((?:\[[^\]]*\])*)\s*', declarator)
                if not decl:
                    raise Unknown(f'member {text[:40]!r}')
                layout = POINTER if decl[1] else repeat(inner_layout, re.findall(r'\[([^\]]*)\]', decl[3]))
                declarators.append((decl[2], layout, decl[3], 1))
            if not names:
                raise Unknown('anonymous member')
        elif macro := re.fullmatch(r'(\w+\s*\([^()]*\))\s*((?:\*\s*)*)(?!(?:const|override|throw)\b)(\w+)\s*'
                                   r'((?:\[[^\]]*\])*)', text):
            # A type spelled by a macro of the port (`FE10_VM_ADDRESS(int) sp`).
            element = POINTER if macro[2] else type_layout(index, path, macro[1], depth)
            dims = re.findall(r'\[([^\]]*)\]', macro[4])
            count = 1
            for dim in dims:
                count *= evaluate(dim)
            declarators.append((macro[3], repeat(element, dims), macro[4], count))
            base = macro[1]
        elif re.search(r'\(\s*\*', text):
            fp = re.match(r'.*?\(\s*\*\s*(\w+)\s*\)\s*\(.*\)\s*((?:\[[^\]]*\])*)\s*$', text, re.S)
            if not fp:
                raise Unknown(f'member {text[:40]!r}')
            declarators.append((fp[1], repeat(POINTER, re.findall(r'\[([^\]]*)\]', fp[2])), fp[2], 1))
        elif '(' in text:
            continue   # member function declaration
        else:
            head = re.match(r'((?:(?:const|volatile|struct|union|enum|class|unsigned|signed|long|short)\s+)*'
                            r'[A-Za-z_]\w*(?:::\w+)*(?:\s*<[^;]*?>)?)', text)
            if not head:
                raise Unknown(f'member {text[:40]!r}')
            base = head[1]
            rest = text[head.end():]
            words = base.split()
            if len(words) > 1 and words[-2] in ('unsigned', 'signed', 'long', 'short') and \
                    words[-1] not in ('int', 'long', 'char', 'short', 'double') and \
                    re.match(r'\s*(?:[,;\[=]|$)', rest):
                # `short x, y`: the last word is the first declarator, not part of the type.
                base = base[:base.rindex(words[-1])].rstrip()
                rest = text[head.end() - len(words[-1]):]
            if base.split()[-1] in ('unsigned', 'signed', 'long', 'short') and re.match(r'\s+(int|long|char|short)\b',
                                                                                       rest):
                word = re.match(r'\s+(\w+)', rest)
                base += ' ' + word[1]
                rest = rest[word.end():]
            for _, declarator in split_top(rest, ','):
                decl = re.fullmatch(r'\s*((?:\*\s*(?:const\s*)?)*)\s*(\w+)\s*((?:\[[^\]]*\])*)\s*(?:=.*)?', declarator,
                                    re.S)
                if not decl:
                    raise Unknown(f'member {text[:40]!r}')
                element = POINTER if '*' in decl[1] else type_layout(index, path, base, depth)
                dims = re.findall(r'\[([^\]]*)\]', decl[3])
                count = 1
                if not members and header is not None and not declarators and dims:
                    layout = Layout(header, 1, (), ())
                else:
                    layout = repeat(element, dims)
                    for dim in dims:
                        count *= evaluate(dim)
                declarators.append((decl[2], layout, decl[3], count))
        for name, layout, dims, count in declarators:
            offset = (offset + layout.align - 1) // layout.align * layout.align
            pad = bool(not nested and '(' not in text and re.fullmatch(
                r'(?:unsigned\s+)?(?:u8|s8|char|uchar)', base.strip()) and dims and
                (re.match(r'_*(pad|p|unk|hdr|header|proc|base|res|reserved|_)', name, re.I) or not members))
            members.append(Member(name, offset, layout, bool(pad), (start + lead, end), count, dims))
            pointers.extend(offset + p for p in layout.pointers)
            scalars.extend((offset + o, s) for o, s in layout.scalars)
            boundaries.extend(offset + b for b in layout.boundaries)
            offset += layout.size
            align = max(align, layout.align)
    size = (offset + align - 1) // align * align
    return members, Layout(size, align, tuple(pointers), tuple(scalars), tuple(sorted(set(boundaries)))), False


def union_layout(members: list[Member]) -> Layout:
    if not members:
        raise Unknown('empty union')
    size = max(m.layout.size for m in members)
    align = max(m.layout.align for m in members)
    pointers = tuple(sorted({p for m in members for p in m.layout.pointers}))
    scalars = tuple(sorted({s for m in members for s in m.layout.scalars}))
    size = (size + align - 1) // align * align
    boundaries = {b for m in members for b in m.layout.boundaries}
    if pointers:
        boundaries.update((0, size))
    return Layout(size, align, pointers, scalars, tuple(sorted(boundaries)))


@dataclass
class StructDefinition:
    name: str
    start: int        # first character of the definition (struct/typedef keyword)
    end: int          # just after the closing `;`
    body_start: int
    body_end: int
    body: str
    typedef: bool
    base: str = ''    # base classes, `public Proc` for `struct X : public Proc`


STRUCT = re.compile(r'\b(typedef\s+)?(struct|class)\s+(\w*)\s*(:[^{;]*)?\{')


def struct_definitions(text: str, spans: list[tuple[int, int]]) -> list[StructDefinition]:
    found: list[StructDefinition] = []
    for match in STRUCT.finditer(text):
        if not active(spans, match.start()):
            continue
        open_brace = match.end() - 1
        try:
            close = matching(text, open_brace)
        except ValueError:
            continue
        tail = re.match(r'\s*(\w*)\s*;', text[close:])
        if not tail:
            continue
        name = match[3] or tail[1]
        if match[1] and tail[1]:
            name = tail[1]
        if not name:
            continue
        found.append(StructDefinition(name, match.start(), close + tail.end(), open_brace + 1, close - 1,
                                      text[open_brace + 1:close - 1], bool(match[1]),
                                      (match[4] or ':')[1:].strip()))
    return found


# ---------------------------------------------------------------------------------------------------
# Native header: the console offsets of rJ_800799AC/proc.h and the native ones.

@lru_cache(maxsize=None)
def header_map(tree: Path) -> dict[int, tuple[str, int, int, bool]]:
    """Console offset -> (field, native offset, size, pointer) for the fields of the Proc header."""
    text = strip_comments((tree / GAME / 'rJ_800799AC/proc.h').read_text(encoding='utf-8'))
    body = next(d for d in struct_definitions(text, []) if d.name == 'Proc').body
    result: dict[int, tuple[str, int, int, bool]] = {}
    wii: int = 0
    native: int = 0
    for _, _, statement in statements(body):
        decl = re.match(r'\s*(.*?)\b(\w+)\s*(\[[^\]]*\])?\s*$', statement, re.S)
        if decl[3]:
            break
        pointer = '*' in decl[1] or decl[1].strip() == 'ProcFunc'
        size = 4 if pointer else BASE_TYPES[decl[1].split()[-1]].size
        native_size = 8 if pointer else size
        wii = (wii + size - 1) // size * size
        native = (native + native_size - 1) // native_size * native_size
        result[wii] = (decl[2], native, size, pointer)
        wii += size
        native += native_size
    if wii > WII_HEADER:
        raise ValueError('proc.h: the header exceeds 0x30 bytes on the console')
    return result


# ---------------------------------------------------------------------------------------------------
# Views.

@dataclass
class View:
    """A structure through which callbacks read procedure data."""
    path: Path
    definition: StructDefinition
    state: str                 # 'wii', 'adapted', 'native', 'other'
    members: list[Member] = field(default_factory=list)
    layout: Layout | None = None
    problem: str = ''

    @property
    def key(self) -> tuple[Path, int]:
        return self.path, self.definition.start


@dataclass
class Access:
    offset: int
    size: int | None      # None: the address of the field is taken
    pointer: bool
    span: tuple[int, int]  # the offset literal, in the function text
    type_span: tuple[int, int] | None = None   # the accessed type (`s32 *`), when the access names one


@dataclass
class RawFunction:
    """A callback that reads its procedure through raw offsets."""
    path: Path
    name: str
    start: int
    end: int
    accesses: list[Access] = field(default_factory=list)
    problem: str = ''

    @property
    def key(self) -> tuple[Path, str]:
        return self.path, self.name


FUNCTION = re.compile(r'^(?P<head>[ \t]*(?:extern\s+"C"\s+)?[A-Za-z_][\w \t\*&:<>,]*?)[ \t\*&]'
                      r'(?P<name>fn_[0-9A-F]{8})\s*\((?P<params>[^;{}]*?)\)\s*(?:const\s*)?\{', re.M)
RETURNING = re.compile(r'\b(\w+)\s*\*\s*(fn_[0-9A-F]{8})\s*\([^;{}()]*\)\s*;')
SCRIPT_CALL = re.compile(r'(?:\(\s*(?:struct\s+)?(\w+)\s*\*\s*\)\s*)?\b(fn_[0-9A-F]{8})\s*\(\s*&?\s*(lbl_[0-9A-F]{8})\b')
ASSERTED_EQUAL = re.compile(r'__builtin_offsetof\(\s*(?:struct\s+)?(\w+)\s*,[^)]*\)\s*==\s*'
                            r'__builtin_offsetof\(\s*(?:struct\s+)?(\w+)\s*,')
KEYWORDS = frozenset({'if', 'while', 'for', 'switch', 'return', 'else', 'do', 'case', 'sizeof'})


def classify(index: TypeIndex, path: Path, definition: StructDefinition) -> View:
    statements_ = statements(definition.body)
    first = next((s[2].strip() for s in statements_ if s[2].strip()), '')
    if re.match(r'(?:struct\s+)?Proc\s+\w+$', first):
        return View(path, definition, 'native')
    if definition.base:
        bases = [b.split()[-1] for _, b in split_top(definition.base, ',')]
        if bases == ['Proc']:
            return View(path, definition, 'native')
        return View(path, definition, 'other', problem=f'inherits from {definition.base}')
    header = re.fullmatch(r'(?:unsigned\s+char|u8|s8|char)\s+\w+\s*\[\s*([^\]]+)\](?:\s*,.*)?', first, re.S)
    if re.search(r'\bFE10_\w+', definition.body) and not (header and PAYLOAD in header[1]):
        return View(path, definition, 'adapted')
    if not header:
        return View(path, definition, 'other', problem='first member: ' + first[:50])
    if PAYLOAD in header[1]:
        view = View(path, definition, 'adapted')
        adapted = re.fullmatch(r'\s*FE10_PROC_PAYLOAD_OFFSET\s*(?:\+\s*(0x[0-9A-Fa-f]+|\d+)\s*)?', header[1])
        if adapted:
            try:
                view.members, view.layout, _ = parse_members(
                    index, path, definition.body, header=WII_HEADER + int(adapted[1] or '0', 0))
            except Unknown as exc:
                view.problem = str(exc)
        return view
    if 'FE10_PROC_PARENT_OFFSET' in header[1]:
        return View(path, definition, 'adapted')
    try:
        size = evaluate(header[1])
    except Unknown:
        return View(path, definition, 'other', problem='header ' + header[1])
    view = View(path, definition, 'wii')
    try:
        view.members, view.layout, _ = parse_members(index, path, definition.body)
    except Unknown as exc:
        view.problem = str(exc)
        return view
    if size < WII_HEADER:
        hmap = header_map(index.tree)
        for member in view.members[1:]:
            if member.offset >= WII_HEADER:
                break
            if member.pad:
                continue
            field_ = hmap.get(member.offset)
            pointer = bool(member.layout.pointers)
            if not field_ or field_[3] != pointer or member.layout.size != field_[2]:
                view.problem = f'header_mismatch {member.name}@0x{member.offset:X}'
                break
    if view.layout.size > WII_CAPACITY and not view.problem:
        view.problem = f'size 0x{view.layout.size:X} beyond the procedure'
    return view


M2C_ACCESS = r'M2C_FIELD\(\s*{name}\s*,\s*([^,()]+(?:\([^()]*\))?[^,()]*)\s*,\s*(0x[0-9A-Fa-f]+|\d+)\s*\)'
CAST_ACCESS = r'\*\s*\(\s*([\w\s]+?\*+)\s*\)\s*\(\s*{subject}\s*\+\s*(0x[0-9A-Fa-f]+|\d+)\s*\)'
BYTE_CAST = r'\(\s*(?:u8|s8|char|unsigned\s+char)\s*\*\s*\)\s*'
ADDRESS_ACCESS = r'{subject}\s*\+\s*(0x[0-9A-Fa-f]+|\d+)\b'
INDEX_ACCESS = r'\b{name}\s*\[\s*(0x[0-9A-Fa-f]+|\d+)\s*\]'
VARIABLE_ACCESS = r'{subject}\s*(?:(?:\+|\[)(?!\s*(?:0x[0-9A-Fa-f]+|\d+)\b)|-(?!>))'


def raw_accesses(index: TypeIndex, path: Path, text: str, name: str, byte: bool) -> list[Access]:
    """Byte offsets a function applies to its parameter `name`: through M2C_FIELD for any parameter, through
    plain arithmetic when the parameter is a byte pointer, through `(u8*)name + N` otherwise."""
    accesses: dict[tuple[int, int], Access] = {}
    escaped = re.escape(name)
    subject = r'\b' + escaped if byte else BYTE_CAST + escaped + r'\b'
    if re.search(VARIABLE_ACCESS.format(subject=subject), text) or \
            re.search(r'\b' + escaped + r'\s*\[\s*(?:0x[0-9A-Fa-f]+|\d+)\s*[^\s\]]', text):
        raise Unknown('variable offset')
    if byte and re.search(r'\b' + escaped + r'\s*(?:\+\+|--|\+=|-=)|(?:\+\+|--)\s*' + escaped + r'\b', text):
        raise Unknown('parameter moved')
    for match in re.finditer(M2C_ACCESS.format(name=escaped), text):
        field_type = match[1].strip()
        if not field_type.endswith('*'):
            raise Unknown('M2C_FIELD without a pointer')
        layout = type_layout(index, path, field_type[:-1].strip())
        accesses[match.span(2)] = Access(int(match[2], 0), layout.size, bool(layout.pointers), match.span(2),
                                         match.span(1))
    for match in re.finditer(CAST_ACCESS.format(subject=subject), text):
        layout = type_layout(index, path, match[1].strip()[:-1].strip())
        accesses[match.span(2)] = Access(int(match[2], 0), layout.size, bool(layout.pointers), match.span(2),
                                         match.span(1))
    if byte:
        for match in re.finditer(INDEX_ACCESS.format(name=escaped), text):
            accesses.setdefault(match.span(1), Access(int(match[1], 0), 1, False, match.span(1)))
    for match in re.finditer(ADDRESS_ACCESS.format(subject=subject), text):
        accesses.setdefault(match.span(1), Access(int(match[1], 0), None, False, match.span(1)))
    return sorted(accesses.values(), key=lambda a: a.span)


# ---------------------------------------------------------------------------------------------------
# Plan.

@dataclass
class Group:
    scripts: set[str] = field(default_factory=set)
    views: list[View] = field(default_factory=list)
    raws: list[RawFunction] = field(default_factory=list)
    pointers: set[int] = field(default_factory=set)
    boundaries: set[int] = field(default_factory=set)   # console offsets natively aligned on a pointer
    problem: str = ''
    # Callbacks of the group's scripts without a readable definition (macros, fallback sources only).
    unread: list[str] = field(default_factory=list)
    # All the callbacks of the group's scripts, as DOL function names (where the evidence is read).
    callbacks: list[str] = field(default_factory=list)
    # Pointer offsets that some views read as a 32-bit number: the number becomes pointer sized, with the
    # DOL's verdict ('pointer', or 'no_evidence' when no use decides) and its first facts.
    widened: dict[int, str] = field(default_factory=dict)
    # Pointer/number conflicts left as they are, with the DOL's verdict.
    conflicts: list[str] = field(default_factory=list)

    def native(self, offset: int, aligned: bool = True) -> int:
        """Native offset, from the start of the procedure, of the console offset `offset`. With `aligned`
        false, the end of what precedes `offset`, before the padding that a pointer at `offset` needs."""
        if offset < WII_HEADER:
            hmap = header_map(TREE_FOR_PLAN[0])
            starts = sorted(hmap)
            start = max(s for s in starts if s <= offset)
            name, native, size, pointer = hmap[start]
            if offset - start >= size:
                last = starts[-1]
                return hmap[last][1] + hmap[last][2] + (offset - last - hmap[last][2])
            if pointer and offset != start:
                raise Unknown(f'middle of pointer {name}')
            return native + (offset - start)
        extra: int = 0
        base: int = NATIVE_PAYLOAD[0] - WII_HEADER
        for event in sorted(self.pointers | {b for b in self.boundaries if b >= WII_HEADER}):
            if event > offset:
                break
            native = base + event + extra
            padding = (-native) % 8
            if event == offset:
                return native + padding if aligned else native
            extra += padding
            if event in self.pointers:
                if event < offset < event + 4:
                    raise Unknown(f'middle of pointer 0x{event:X}')
                extra += 4
        return base + offset + extra

    def expression(self, offset: int) -> str:
        native = self.native(offset)
        if offset < WII_HEADER:
            return f'0x{native:X}'
        delta = native - NATIVE_PAYLOAD[0]
        return PAYLOAD if delta == 0 else f'{PAYLOAD} + 0x{delta:X}'


# The native payload offset the plan assumes (checked against proc_layout.h by the probe) and the tree.
NATIVE_PAYLOAD: list[int] = [10 * 8 + 8]
TREE_FOR_PLAN: list[Path] = [Path('.')]


@dataclass
class Plan:
    groups: list[Group] = field(default_factory=list)
    callbacks: int = 0
    located: int = 0
    unlocated: list[str] = field(default_factory=list)
    natives: list[View] = field(default_factory=list)
    others: list[tuple[str, str]] = field(default_factory=list)   # (callback, reason)
    edits: dict[Path, str] = field(default_factory=dict)
    converted_views: list[View] = field(default_factory=list)
    converted_raws: list[RawFunction] = field(default_factory=list)
    checked_views: list[View] = field(default_factory=list)


class Planner:
    def __init__(self, tree: Path, source: Callable[[Path], str]) -> None:
        self.tree = tree
        self.source = source
        self.index = TypeIndex(tree, source)
        self.texts: dict[Path, str] = {}
        self.clean: dict[Path, str] = {}
        self.spans: dict[Path, list[tuple[int, int]]] = {}
        self.structs: dict[Path, list[StructDefinition]] = {}
        self.views: dict[tuple[Path, int], View] = {}

    def file(self, path: Path) -> str:
        if path not in self.texts:
            self.texts[path] = self.source(path)
            clean = strip_comments(self.texts[path])
            self.spans[path] = inactive_spans(clean)
            for start, end in self.spans[path]:
                clean = clean[:start] + re.sub(r'[^\n]', ' ', clean[start:end]) + clean[end:]
            self.clean[path] = clean
            self.structs[path] = struct_definitions(self.clean[path], self.spans[path])
        return self.clean[path]

    def definitions(self) -> dict[str, list[tuple[Path, re.Match]]]:
        found: dict[str, list[tuple[Path, re.Match]]] = defaultdict(list)
        survey = json.loads((self.tree / 'build/tmp/buildtree/survey.json').read_text(encoding='utf-8'))
        compiled: set[str] = {record['file'] for record in survey if '/equiv/' not in record['file']}
        for source in sorted(compiled):
            relative = Path(source)
            if not source.startswith(GAME + '/') or not (self.tree / relative).exists():
                continue
            text = self.file(relative)
            for match in FUNCTION.finditer(text):
                head = match['head'].split()
                if head and head[-1] in KEYWORDS or not active(self.spans[relative], match.start()):
                    continue
                found[match['name']].append((relative, match))
        return found

    def view(self, path: Path, type_name: str) -> View | None:
        for current in self.index.closure(path):
            if not (self.tree / current).exists():
                continue
            self.file(current)
            for definition in self.structs[current]:
                if definition.name == type_name:
                    key = (current, definition.start)
                    if key not in self.views:
                        self.views[key] = classify(self.index, current, definition)
                    return self.views[key]
        for current in self.index.closure(path):
            if not (self.tree / current).exists():
                continue
            text = self.file(current)
            for match in re.finditer(r'\btypedef\s+([^;{}]+?)\s+' + re.escape(type_name) + r'\s*;', text):
                if not active(self.spans[current], match.start()):
                    continue
                target = re.fullmatch(r'(?:struct\s+)?(\w+)', match[1].strip())
                if target and target[1] != type_name:
                    return self.view(path, target[1])
                key = (current, match.start())
                if key not in self.views:
                    # A template or other construction of the port: the native layout is already chosen.
                    definition = StructDefinition(type_name, match.start(), match.end(), match.start(),
                                                  match.start(), '', True)
                    self.views[key] = View(current, definition, 'adapted')
                return self.views[key]
        return None


def leaves(view: View) -> tuple[set[int], list[tuple[int, int]]]:
    """Pointer offsets and scalar ranges of the payload a view declares."""
    pointers: set[int] = set()
    scalars: list[tuple[int, int]] = []
    for member in view.members:
        if member.pad:
            continue
        pointers.update(member.offset + p for p in member.layout.pointers if member.offset + p >= WII_HEADER)
        scalars.extend((member.offset + o, s) for o, s in member.layout.scalars if member.offset + o >= WII_HEADER)
    return pointers, scalars


def compatible(a: View, b: View) -> bool:
    """Whether two views can describe the same data: no pointer of one overlaps a scalar of the other."""
    if a.layout is None or b.layout is None:
        return True
    pointers_a, scalars_a = leaves(a)
    pointers_b, scalars_b = leaves(b)
    return not any(o < p + 4 and p < o + s for pointers, scalars in ((pointers_a, scalars_b), (pointers_b, scalars_a))
                   for p in pointers for o, s in scalars)


def plan_payloads(tree: Path, source: Callable[[Path], str], callbacks: dict[str, set]) -> Plan:
    TREE_FOR_PLAN[0] = tree
    planner = Planner(tree, source)
    plan = Plan(callbacks=len(callbacks))
    definitions = planner.definitions()
    parent: dict[object, object] = {}

    def find(item):
        parent.setdefault(item, item)
        while parent[item] != item:
            parent[item] = parent[parent[item]]
            item = parent[item]
        return item

    def union(a, b) -> None:
        parent[find(a)] = find(b)

    members: dict[object, object] = {}
    for function, uses in sorted(callbacks.items()):
        located = definitions.get(function)
        if not located:
            plan.unlocated.append(function)
            continue
        plan.located += 1
        path, match = located[0]
        text = planner.clean[path]
        body_start = match.end() - 1
        body_end = matching(text, body_start)
        params = [p for _, p in split_top(match['params'], ',')]
        first = params[0].strip() if params else ''
        # Only the callbacks that read the data tie their scripts together.
        anchors = [('script', use.script) for use in uses if (use.group, use.opcode) != (0, 23)]
        anchors = anchors or [('callback', function)]
        touched: list[tuple] = []
        param = re.fullmatch(r'(?:const\s+)?(?:struct\s+)?(\w+)\s*\*\s*(\w+)', first)
        body = text[body_start:body_end]
        types: list[str] = []
        name = ''
        if param:
            name = param[2]
            if param[1] not in NOT_VIEWS:
                types.append(param[1])
            for cast in re.finditer(r'(?:\(\s*(?:struct\s+)?(\w+)\s*\*\s*\)|_cast\s*<\s*(?:struct\s+)?(\w+)\s*\*\s*>\s*\()'
                                    r'\s*\(?\s*' + re.escape(name) + r'\b(?!\s*(?:[+\-\[]|->))', body):
                cast_type = cast[1] or cast[2]
                if cast_type not in NOT_VIEWS and cast_type not in types:
                    types.append(cast_type)
        for type_name in types:
            view = planner.view(path, type_name)
            if view is None or view.state == 'other':
                reason = f'type {type_name} not found' if view is None else f'{type_name}: {view.problem}'
                plan.others.append((function, reason))
                # Its scripts keep a view the mechanism cannot read: their group stays as it is.
                touched.append(('other', function, reason))
                members[touched[-1]] = reason
                continue
            if view.state == 'native':
                if view not in plan.natives:
                    plan.natives.append(view)
                continue
            touched.append(('view', view.key))
            members[('view', view.key)] = view
        if param and name:
            raw = RawFunction(path, function, match.start(), body_end)
            try:
                raw.accesses = raw_accesses(planner.index, path, body, name, param[1] in ('u8', 's8', 'char', 'void'))
            except Unknown as exc:
                raw.problem = str(exc)
            for access in raw.accesses:
                access.span = (access.span[0] + body_start, access.span[1] + body_start)
                if access.type_span is not None:
                    access.type_span = (access.type_span[0] + body_start, access.type_span[1] + body_start)
            if raw.accesses or raw.problem:
                touched.append(('raw', raw.key))
                members[('raw', raw.key)] = raw
        for item in touched:
            for anchor in anchors:
                union(item, anchor)

    # The split copies of a view: a structure of the same name in the same directory is the same data, also
    # where only functions outside the scripts (CapCreate for MovProc) use it. Joining unrelated structures
    # only adds padding; leaving a copy out would split the accessors of one procedure.
    def join_copies() -> None:
        by_name: dict[tuple[str, Path], list[tuple]] = defaultdict(list)
        for key, member in list(members.items()):
            if key[0] == 'view' and not member.path.is_absolute():
                by_name[(member.definition.name, member.path.parent)].append(key)
        for path, definitions_ in list(planner.structs.items()):
            if path.is_absolute():
                continue
            for definition in definitions_:
                keys = by_name.get((definition.name, path.parent))
                if not keys or (path, definition.start) in [k[1] for k in keys]:
                    continue
                copy_key = (path, definition.start)
                if copy_key not in planner.views:
                    planner.views[copy_key] = classify(planner.index, path, definition)
                copy = planner.views[copy_key]
                if copy.state == 'native':
                    continue
                if copy.state == 'other':
                    item = ('other', definition.name, f'copy not read: {copy.problem}')
                    members[item] = item[2]
                    union(keys[0], item)
                    continue
                if not all(compatible(copy, members[key]) for key in keys):
                    # Another structure that happens to share the name (PS, Tw, WD in large directories).
                    continue
                members[('view', copy_key)] = copy
                union(keys[0], ('view', copy_key))

    join_copies()

    # The view through which a creator fills a procedure it starts from a script (`Ph* q = fn_80081050(
    # lbl_803829A0, 6)`, or a start function declared to return the view) belongs to that script's group.
    scripts = {use.script for uses in callbacks.values() for use in uses}
    for path in list(planner.structs):
        if path.is_absolute():
            continue
        text = planner.clean[path]
        returns = {m[2]: m[1] for m in RETURNING.finditer(text)}
        for call in SCRIPT_CALL.finditer(text):
            if call[3] not in scripts:
                continue
            assigned = re.search(r'\b(\w+)\s*\*\s*\w+\s*=\s*$', text[max(0, call.start() - 80):call.start()])
            type_name = call[1] or returns.get(call[2]) or (assigned[1] if assigned else None)
            if not type_name or type_name in NOT_VIEWS:
                continue
            view = planner.view(path, type_name)
            if view is None or view.state == 'native':
                continue
            if view.state == 'other':
                item = ('other', type_name, f'creator view not read: {view.problem}')
                members[item] = item[2]
                union(('script', call[3]), item)
                continue
            members[('view', view.key)] = view
            union(('view', view.key), ('script', call[3]))
    join_copies()

    # A view that the port already declares equal to another type (offsetof(A, m) == offsetof(B, m)) shares
    # that type's layout: both belong to one group.
    for key, member in list(members.items()):
        if key[0] != 'view':
            continue
        text = planner.file(member.path)
        for match in ASSERTED_EQUAL.finditer(text):
            if member.definition.name not in (match[1], match[2]) or match[1] == match[2]:
                continue
            other_name = match[2] if match[1] == member.definition.name else match[1]
            other = planner.view(member.path, other_name)
            if other is None or other.state == 'other':
                item = ('other', other_name, 'equal type not read' if other is None else other.problem)
                members[item] = item[2]
                union(key, item)
            elif other.state != 'native':
                members[('view', other.key)] = other
                union(key, ('view', other.key))

    groups: dict[object, Group] = {}
    for item in list(parent):
        root = find(item)
        group = groups.setdefault(root, Group())
        if item[0] == 'script':
            group.scripts.add(item[1])
        elif item[0] == 'other':
            group.problem = group.problem or f'view not read ({item[1]}: {item[2]})'
        elif item in members:
            member = members[item]
            (group.views if isinstance(member, View) else group.raws).append(member)
    plan.groups = [group for group in groups.values() if group.views or group.raws or group.problem]
    for function in plan.unlocated:
        scripts = {use.script for use in callbacks[function]}
        for group in plan.groups:
            if group.scripts & scripts:
                group.unread.append(function)
    for group in plan.groups:
        group.callbacks = sorted(f for f, uses in callbacks.items() if any(u.script in group.scripts for u in uses))
        settle(group)
    apply_plan(plan, planner)
    return plan


def settle(group: Group) -> None:
    """Collect the facts of a group and decide whether it can be converted."""
    # (offset, size, owner, widenable): widenable when the scalar is a 32-bit leaf of a member or an access
    # whose declaration can be rewritten pointer sized.
    scalars: list[tuple[int, int, str, bool]] = []
    widenable: list[tuple[View, Member]] = []
    for view in group.views:
        if view.problem:
            group.problem = group.problem or f'{view.definition.name}: {view.problem}'
            continue
        if view.layout is None:
            continue
        group.pointers.update(p for p in view.layout.pointers if p >= WII_HEADER)
        group.boundaries.update(view.layout.boundaries)
        for member in view.members:
            if member.pad:
                continue
            whole = widenable_member(view, member)
            if whole:
                widenable.append((view, member))
            scalars.extend((member.offset + o, s, view.definition.name, whole) for o, s in member.layout.scalars
                           if member.offset + o >= WII_HEADER)
    for raw in group.raws:
        if raw.problem:
            group.problem = group.problem or f'{raw.name}: {raw.problem}'
            continue
        for access in raw.accesses:
            if access.offset >= WII_HEADER:
                if access.pointer:
                    group.pointers.add(access.offset)
                elif access.size:
                    scalars.append((access.offset, access.size, raw.name,
                                    access.size == 4 and access.type_span is not None))
            else:
                hmap = header_map(TREE_FOR_PLAN[0])
                field_ = hmap.get(access.offset)
                if access.size is not None and (not field_ or field_[3] != access.pointer
                                                or field_[2] != access.size):
                    group.problem = group.problem or f'{raw.name}: header_mismatch 0x{access.offset:X}'
    clashes: dict[int, list[tuple[int, int, str, bool]]] = defaultdict(list)
    for scalar in scalars:
        offset, size = scalar[0], scalar[1]
        for pointer in group.pointers:
            if offset < pointer + 4 and pointer < offset + size:
                clashes[pointer].append(scalar)
    for pointer, found in sorted(clashes.items()):
        owners = ', '.join(sorted({owner for _, _, owner, _ in found}))
        uses = [f for function in group.callbacks
                for f in proc_evidence.facts(TREE_FOR_PLAN[0], function, pointer)]
        verdict = proc_evidence.verdict(uses)
        shown = '; '.join(str(f) for f in uses[:3])
        whole = all(offset == pointer and widenable for offset, _, _, widenable in found)
        if whole and verdict in ('pointer', 'no_evidence'):
            group.widened[pointer] = f'{verdict} ({owners}){": " + shown if shown else ""}'
            continue
        why = verdict if whole else f'{verdict}, number not widenable'
        group.conflicts.append(f'0x{pointer:X} ({owners}) {why}{": " + shown if shown else ""}')
        group.problem = group.problem or f'pointer_conflict 0x{pointer:X} ({found[0][2]}) {why}'
    # An array is widened whole or not at all.
    for view, member in widenable:
        leaves_ = [member.offset + o for o, _ in member.layout.scalars]
        if any(o in group.widened for o in leaves_) and not all(o in group.widened for o in leaves_):
            text = f'0x{member.offset:X} ({view.definition.name}.{member.name}) array partly a pointer'
            group.conflicts.append(text)
            group.problem = group.problem or f'pointer_conflict {text}'
    # An aggregate that ends or starts inside a member another view reads as one piece: the views disagree
    # on where the native padding goes.
    for view in group.views:
        if view.layout is None:
            continue
        for member in view.members:
            if member.pad:
                continue
            own = {member.offset + b for b in member.layout.boundaries}
            for boundary in group.boundaries:
                if member.offset < boundary < member.offset + member.layout.size and boundary not in own:
                    group.problem = group.problem or \
                        f'alignment_conflict 0x{boundary:X} ({view.definition.name}.{member.name})'
    if group.problem:
        return
    try:
        for pointer in group.pointers:
            group.native(pointer)
        for view in group.views:
            for member in view.members:
                group.native(member.offset)
                group.native(member.offset + member.layout.size)
        for raw in group.raws:
            for access in raw.accesses:
                group.native(access.offset)
    except Unknown as exc:
        group.problem = str(exc)
    # Native padding before a member is only written by resizing the pad before it, or by the compiler for a
    # pointer sized member.
    for view in group.views:
        if view.state != 'wii' or group.problem:
            continue
        for position, member in enumerate(view.members):
            if member.pad or member.offset < WII_HEADER or position == 0 or view.members[position - 1].pad:
                continue
            padding = group.native(member.offset) - group.native(member.offset, aligned=False)
            pointer_sized = bool(member.layout.pointers) or widened_member(group, member) or member.layout.align >= 8
            if padding and not pointer_sized:
                group.problem = f'alignment_conflict 0x{member.offset:X} ({view.definition.name}.{member.name} ' \
                                f'without padding before)'
                break
    if any(view.state == 'adapted' for view in group.views) and any(view.state == 'wii' for view in group.views):
        for view in group.views:
            if view.state == 'adapted' and view.layout is None:
                group.problem = group.problem or f'mixed_group {view.definition.name}'


def target_pc(original: str, port: str) -> str:
    return f'#if TARGET_PC\n{port}#else\n{original}#endif\n'


WIDE_NUMBER = '__INTPTR_TYPE__'


def widened_member(group: Group, member: Member) -> bool:
    return not member.pad and not member.layout.pointers and bool(member.layout.scalars) and \
        all(member.offset + o in group.widened for o, _ in member.layout.scalars)


def widenable_member(view: View, member: Member) -> bool:
    """A member made of 32-bit numbers only, whose statement can be rewritten by widened_statement."""
    return view.state == 'wii' and not member.pad and not member.layout.pointers and \
        bool(member.layout.scalars) and all(s == 4 for _, s in member.layout.scalars) and \
        widened_statement(view.definition.body[member.span[0]:member.span[1]], {member.name}) is not None


def widened_statement(statement: str, names: set[str]) -> str | None:
    """The member statement `int a, b[2], c` with the declarators `names` declared pointer sized (signed, so
    that the comparisons with zero keep their meaning) and the others keeping their type, as one statement
    per declarator; None when the statement is not made of plain declarators."""
    match = re.fullmatch(r'((?:(?:public|private|protected)\s*:\s*)?)'
                         r'((?:(?:const|volatile|unsigned|signed|long|short|struct|enum)\s+)*\w+(?:::\w+)*)'
                         r'\s+(.+)', statement.strip(), re.S)
    if not match:
        return None
    declarators: list[tuple[str, str]] = []
    for _, declarator in split_top(match[3], ','):
        decl = re.fullmatch(r'\s*(\w+)\s*((?:\[[^\]]*\])*)\s*', declarator)
        if not decl:
            return None
        declarators.append((decl[1], decl[2]))
    if not names <= {name for name, _ in declarators}:
        return None
    return match[1] + '; '.join(f'{WIDE_NUMBER if name in names else match[2]} {name}{dims}'
                                for name, dims in declarators)


def view_port(group: Group, view: View, planner: Planner) -> tuple[str, str]:
    """The original text of a structure and its native text with checks."""
    text = planner.texts[view.path]
    definition = view.definition
    original = text[definition.start:definition.end]
    body = text[definition.body_start:definition.body_end]
    replacements: list[tuple[int, int, str]] = []
    widened: dict[tuple[int, int], set[str]] = defaultdict(set)
    for member in view.members:
        if widened_member(group, member):
            widened[member.span].add(member.name)
    for span, names in widened.items():
        statement = definition.body[span[0]:span[1]]
        lead = len(statement) - len(statement.lstrip())
        replacements.append((span[0] + lead, span[0] + len(statement.rstrip()), widened_statement(statement, names)))
    for position, member in enumerate(view.members):
        end = member.offset + member.layout.size
        if member.span in widened:
            continue
        if member.pad:
            native_size = group.native(end) - group.native(member.offset, aligned=False)
            if position == 0:
                size = group.expression(end) if end >= WII_HEADER else f'0x{group.native(end):X}'
            elif native_size != member.layout.size:
                size = f'0x{native_size:X}'
            else:
                continue
            declaration = body[member.span[0]:member.span[1]]
            dims = re.search(r'\[[^\]]*\]', declaration)
            replacements.append((member.span[0] + dims.start(), member.span[0] + dims.end(), f'[{size}]'))
    port_body = body
    for start, end, replacement in sorted(replacements, reverse=True):
        port_body = port_body[:start] + replacement + port_body[end:]
    port = original.replace(body, port_body, 1)
    return original, port + '\n' + layout_check(group, view)


CHECK_PREFIX = 'fe10_proc_payload_'


def layout_check(group: Group, view: View) -> str:
    """A declaration that compiles only when the native offsets of the named members of `view` are the
    ones of the group's mapping and the view fits the native payload."""
    definition = view.definition
    checks = [(member.name, group.expression(member.offset)) for position, member in enumerate(view.members)
              if not member.pad and not (position == 0 and view.state == 'adapted')]
    type_name = definition.name if definition.typedef else f'struct {definition.name}'
    condition = ' &&\n    '.join(f'__builtin_offsetof({type_name}, {name}) == {expr}' for name, expr in checks)
    capacity = f'sizeof({type_name}) <= {PAYLOAD} + 0x{WII_CAPACITY - WII_HEADER:X} / 4 * sizeof(void *)'
    condition = f'{condition} &&\n    {capacity}' if condition else capacity
    tag = re.sub(r'\W', '_', f'{view.path.stem}_{definition.name}_{definition.start}')
    return f'typedef char {CHECK_PREFIX}{tag}[({condition}) ? 1 : -1];\n'


def raw_port(group: Group, raw: RawFunction, planner: Planner) -> tuple[str, str]:
    text = planner.texts[raw.path]
    original = text[raw.start:raw.end]
    replacements: list[tuple[int, int, str]] = []
    for access in raw.accesses:
        replacements.append((access.span[0], access.span[1], group.expression(access.offset)))
        if access.offset in group.widened and access.size == 4 and not access.pointer:
            replacements.append((access.type_span[0], access.type_span[1], f'{WIDE_NUMBER} *'))
    port = original
    for start, end, replacement in sorted(replacements, reverse=True):
        port = port[:start - raw.start] + replacement + port[end - raw.start:]
    return original, port


def line_span(text: str, start: int, end: int) -> tuple[int, int]:
    """`start`..`end` widened to whole lines, so that the `#if TARGET_PC` around it stands on its own lines."""
    line_start = text.rfind('\n', 0, start) + 1
    if text[line_start:start].strip():
        raise Unknown('definition sharing its line')
    line_end = text.find('\n', end)
    return line_start, len(text) if line_end < 0 else line_end + 1


def header_host(planner: Planner, header: Path) -> Path | None:
    """The first source of the tree, among those read, that includes `header` outside inactive code."""
    include = re.compile(r'^[ \t]*#[ \t]*include[ \t]*"(?:[^"]*/)?' + re.escape(header.name) + '"', re.M)
    for path in sorted(p for p in planner.texts if not p.is_absolute()):
        if path.suffix in ('.c', '.cpp') and any(active(planner.spans[path], m.start())
                                                for m in include.finditer(planner.texts[path])):
            return path
    return None


def apply_plan(plan: Plan, planner: Planner) -> None:
    pending: dict[Path, dict[tuple[int, int], tuple[str, Group, object]]] = defaultdict(dict)
    for group in plan.groups:
        if group.problem:
            continue
        items: list[tuple[Path, int, int, str, object]] = []
        try:
            for view in group.views:
                if view.state == 'wii' and view.path.is_absolute():
                    raise Unknown(f'console view outside the tree: {view.path.name}')
                if view.state == 'wii':
                    start, end = line_span(planner.texts[view.path], view.definition.start, view.definition.end)
                    items.append((view.path, start, end, 'view', view))
                elif view.state == 'adapted' and view.layout is not None and not view.path.is_absolute():
                    # Already native: only checked against the mapping of its group.
                    _, end = line_span(planner.texts[view.path], view.definition.start, view.definition.end)
                    items.append((view.path, end, end, 'check', view))
                elif view.state == 'adapted' and view.layout is not None:
                    # A header of the port: checked at the end of a source of the tree that includes it.
                    host = header_host(planner, view.path)
                    if host is None:
                        raise Unknown(f'port header included by no source read: {view.path.name}')
                    end = len(planner.texts[host])
                    items.append((host, end, end, 'check', view))
            for raw in group.raws:
                start, end = line_span(planner.texts[raw.path], raw.start, raw.end)
                items.append((raw.path, start, end, 'raw', raw))
        except Unknown as exc:
            group.problem = str(exc)
            continue
        for path, start, end, kind, item in items:
            pending[path][(start, end)] = (kind, group, item)
    for path, spans in pending.items():
        text = planner.texts[path]
        ordered = sorted(spans)
        for (start, end), (next_start, _) in zip(ordered, ordered[1:]):
            if next_start < end:
                raise SystemExit(f'{path.as_posix()}: overlapping proc payload conversions at {start} and {next_start}')
        for (start, end) in reversed(ordered):
            kind, group, item = spans[(start, end)]
            if kind == 'check':
                text = text[:start] + f'#if TARGET_PC\n{layout_check(group, item)}#endif\n' + text[start:]
                plan.checked_views.append(item)
                continue
            if kind == 'view':
                original_item, port_item = view_port(group, item, planner)
                plan.converted_views.append(item)
            else:
                original_item, port_item = raw_port(group, item, planner)
                plan.converted_raws.append(item)
            item_start = item.definition.start if kind == 'view' else item.start
            item_end = item.definition.end if kind == 'view' else item.end
            original = text[start:end]
            port = text[start:item_start] + port_item + text[item_end:end]
            if text[item_start:item_end] != original_item:
                raise SystemExit(f'{path.as_posix()}: proc payload span mismatch at {item_start}')
            text = text[:start] + target_pc(original if original.endswith('\n') else original + '\n',
                                            port if port.endswith('\n') else port + '\n') + text[end:]
        plan.edits[path] = target_pc('', '#include "proc_layout.h"\n') + text


LAST_PLAN: list[Plan] = []


@lru_cache(maxsize=None)
def tree_callbacks(tree: Path) -> dict[str, frozenset]:
    from native_dol_label_inventory import read_dol, read_symbols, split_evidence
    from native_dol_proc_scripts import script_callbacks
    dol = (tree / 'orig/RFEE01/sys/main.dol').read_bytes()
    segments, _ = read_dol(dol)
    symbols = read_symbols(tree / 'config/RFEE01/symbols.txt')
    covered, relocations, _ = split_evidence(tree, dol, segments, symbols)
    return {name: frozenset(uses) for name, uses in script_callbacks(dol, segments, symbols, covered,
                                                                       relocations).items()}


def proc_payload_edits(tree: Path, edits: dict[Path, str]) -> None:
    def source(path: Path) -> str:
        return edits.get(path) or (tree / path).read_text(encoding='utf-8')
    plan = plan_payloads(tree, source, tree_callbacks(tree))
    edits.update(plan.edits)
    LAST_PLAN[:] = [plan]
