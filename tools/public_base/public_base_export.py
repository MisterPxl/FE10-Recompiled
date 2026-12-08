"""Export functions matched in our reconstructed project as per-function files for the public base.

Our project keeps a function inside a large unit file, among thousands of declarations, at the addresses of
revision 0. The public project wants one small file per function under src/game/, named by the addresses of
revision 1 and checked by its tools/check_func.py. For each function this script:

  1. takes our unit file up to the end of the function, our own headers pasted in place;
  2. keeps only what the function needs: the declarations that name something it uses, followed back through
     what they use in turn; other functions of the game become prototypes;
  3. checks the result with the public project's checker in the tree of revision 0, and repairs it from the
     compiler's own messages when a declaration was missed;
  4. removes the pragmas the checker does not miss: our unit files leave the settings of earlier
     functions open;
  5. rewrites it at the addresses of revision 1 and checks it again in the tree of that revision;
  6. writes it to public-base/overlay/src/game/<region>/<function>.c, from where both trees take it.

A file is written only when the checker reports the function identical to main.dol in both revisions, with
the public project's compiler and flags. A function that matches revision 0 alone is one whose code differs
between the revisions: it belongs to public-base/rev0/patches, not here. Nothing is written in our project
or in the trees, except scratch files under their build/tmp/.
"""

import argparse
from collections.abc import Callable
from dataclasses import dataclass
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import _paths  # noqa: E402,F401
import cpp_zone_trial as trial
from public_retarget_revision import AUTO_NAME, Revision

ROOT: Path = Path(__file__).resolve().parents[2]
PROJECT: Path = ROOT / '.local/reconstruction'
DATABASE: Path = ROOT / '.local/decompdecomp/.decomp/decomp.db'
OVERLAY: Path = ROOT / 'public-base/overlay'
IDENTIFIER: re.Pattern[str] = re.compile(r'\b[A-Za-z_]\w*\b')
INCLUDE: re.Pattern[str] = re.compile(r'^\s*#\s*include\s*"([^"]+)"')
DIRECTIVE: re.Pattern[str] = re.compile(r'^\s*#\s*(\w+)\s*(\w*)')
CONDITIONALS: frozenset[str] = frozenset({'if', 'ifdef', 'ifndef', 'else', 'elif', 'endif'})
NOT_A_NAME: frozenset[str] = frozenset({
    'void', 'char', 'short', 'int', 'long', 'float', 'double', 'signed', 'unsigned', 'const', 'volatile',
    'static', 'extern', 'inline', 'register', 'struct', 'union', 'enum', 'typedef', 'asm', '__declspec',
    '__attribute__', 'section', 'aligned', 'weak'})
UNDEFINED: re.Pattern[str] = re.compile(r"undefined identifier '(\w+)'|'(\w+)' is not a (?:struct|type)|"
                                        r"incomplete struct/union/class '(?:struct |union )?(\w+)'")
MAX_REPAIRS: int = 40


@dataclass
class Item:
    """A top-level declaration or a preprocessor line of our unit file."""
    lines: list[str]
    kind: str  # 'declaration', 'function', 'define', 'pragma', 'conditional', 'other'
    names: frozenset[str]  # what it declares
    uses: frozenset[str]  # every identifier in it
    keep: bool = False


def code_of(lines: list[str]) -> str:
    in_comment: bool = False
    parts: list[str] = []
    for line in lines:
        code, in_comment = trial.code_of(line, in_comment)
        parts.append(code)
    return ' '.join(parts)


def without_braces(code: str) -> str:
    out: list[str] = []
    depth: int = 0
    for character in code:
        if character == '{':
            depth += 1
        elif character == '}':
            depth -= 1
        elif depth == 0:
            out.append(character)
    return ''.join(out)


def declared_names(code: str) -> frozenset[str]:
    """The names a declaration introduces: tags, enumerators, and the declared name of each declarator."""
    names: set[str] = set()
    for body in re.findall(r'\benum\b[^{;]*\{([^}]*)\}', code):
        names |= {entry.split('=')[0].strip() for entry in body.split(',') if entry.strip()}
    flat: str = re.sub(r'__(?:declspec|attribute__)\s*\(\(?[^)]*\)\)?', ' ', without_braces(code)).rstrip('; ')
    names |= set(re.findall(r'\b(?:struct|union|enum|class)\s+(\w+)', flat))
    depth: int = 0
    start: int = 0
    declarators: list[str] = []
    for position, character in enumerate(flat):
        if character in '([':
            depth += 1
        elif character in ')]':
            depth -= 1
        elif character == ',' and depth == 0:
            declarators.append(flat[start:position])
            start = position + 1
    declarators.append(flat[start:])
    for declarator in declarators:
        head: str = declarator.split('=')[0]
        cut: int = head.find('(')
        before: list[str] = [word for word in IDENTIFIER.findall(re.sub(r'\[[^\]]*\]', '', head[:cut] if cut >= 0 else head))
                             if word not in NOT_A_NAME]
        inside: list[str] = [word for word in IDENTIFIER.findall(head[cut:]) if word not in NOT_A_NAME] if cut >= 0 else []
        if cut >= 0 and re.match(r'\(\s*\*', head[cut:]) and inside:
            names.add(inside[0])  # `void (*callback)(int)`
        elif before:
            names.add(before[-1])
    return frozenset(names)


def expanded(path: Path, seen: set[Path]) -> list[str]:
    """The lines of one of our files with our own headers pasted in place, once each."""
    out: list[str] = []
    for line in path.read_text(encoding='utf-8').split('\n'):
        include: re.Match[str] | None = INCLUDE.match(line)
        if include is None:
            out.append(line)
            continue
        for folder in (path.parent, PROJECT / 'include', PROJECT, PROJECT / 'src'):
            candidate: Path = (folder / include.group(1)).resolve()
            if candidate.is_file():
                if candidate not in seen:
                    seen.add(candidate)
                    out += expanded(candidate, seen)
                break
        else:
            out.append(line)
    return out


def prototype(text: list[str]) -> list[str] | None:
    """A function definition reduced to its declaration, comments dropped. None when the header cannot be cut
    safely: a K&R definition, or a string in it (`__declspec(section "…")`), which `code_of` empties."""
    linkage: re.Match[str] | None = re.match(r'\s*extern\s*"C"\s*', text[0]) if text else None
    if linkage:  # `extern "C" void f(…) {`: the linkage is the one string a header may hold
        rest: list[str] | None = prototype([text[0][linkage.end():], *text[1:]])
        return None if rest is None else ['extern "C" ' + rest[0]]
    header: str = code_of(text).split('{')[0].strip()
    if ';' in header and '"' not in header and '=' not in header.split('(')[0]:
        return [header.split('(')[0].strip() + '();']  # K&R `int f(a, b) int a; … {`: a C declaration without parameters
    return None if ';' in header or '=' in header or '"' in header else [header + ';']


LINKAGE: re.Pattern[str] = re.compile(r'^(\s*extern\s*"C"\s*)')


def declarations_of_block(text: list[str]) -> list[str]:
    """A `namespace rd_… { }` block with its function definitions cut to prototypes, inline ones aside.

    Kept for its types, the block must not bring code of its own: its functions may not be exact, and a file of
    the public project links every function it defines."""
    inner: list[str] = text[1:-1]
    out: list[str] = [text[0]]
    position: int = 0
    for chunk in trial.split_chunks(inner):
        out += inner[position:chunk.first]
        body: list[str] = inner[chunk.first:chunk.last + 1]
        position = chunk.last + 1
        header: str = code_of(body).split('{')[0]
        # only the game's own functions: a chunk named otherwise may be a macro call glued to what follows
        # (`FOREACH(fn_…, lbl_…)` then `typedef struct KB {…} KB;`), and its types are needed
        if not re.fullmatch(r'fn_[0-9A-F]{8}', chunk.function) or 'inline' in header or '{' not in code_of(body):
            out += body
            continue
        if '::' in header.split('(')[0]:
            continue  # a member defined outside its class: the class already declares it
        if any(DIRECTIVE.match(line) for line in body[:next(i for i, line in enumerate(body) if '{' in line)]):
            # `void` / `#if TARGET_PC` / `*` / `#endif` / `fn_…(…)`: the header's own lines, then `;`
            opening: int = next(i for i, line in enumerate(body) if '{' in line)
            out += [*body[:opening], body[opening].split('{')[0].rstrip() + ';']
            continue
        linkage: re.Match[str] | None = LINKAGE.match(body[0])
        reduced: list[str] | None = prototype([body[0][linkage.end():], *body[1:]] if linkage else body)
        out += ([(linkage.group(1) if linkage else '') + reduced[0]] if reduced else body)
    return [*out, *inner[position:], text[-1]]


def directive_item(text: list[str]) -> Item:
    found: re.Match[str] | None = DIRECTIVE.match(text[0])
    word, name = (found.group(1), found.group(2)) if found else ('', '')
    kind: str = ('conditional' if word in CONDITIONALS else 'define' if word in ('define', 'undef') else
                 'pragma' if word == 'pragma' else 'other')
    return Item(text, kind, frozenset({name}) if kind == 'define' else frozenset(),
                frozenset(IDENTIFIER.findall(code_of(text))))


def closed_prototypes(lines: list[str]) -> list[str]:
    """Our import left some drafts as a signature with its `;` alone on the next line, which reads as the
    start of a K&R definition: the `;` is put back at the end of the signature."""
    out: list[str] = list(lines)
    for index, line in enumerate(out):
        if line.strip() == ';':
            previous: int = next((other for other in range(index - 1, -1, -1) if out[other].strip()), -1)
            if previous >= 0 and out[previous].rstrip().endswith(')'):
                out[previous] = out[previous].rstrip() + ';'
                out[index] = ''
    return out


def items_up_to(lines: list[str], function: str, game_functions: frozenset[str]) -> tuple[list[Item], Item]:
    """Our unit file as items, cut after the definition of `function`."""
    lines = closed_prototypes(lines)
    chunks: list[trial.Chunk] = trial.split_chunks(lines)
    target: trial.Chunk | None = next((chunk for chunk in chunks if chunk.function == function), None)
    if target is None:
        raise ValueError('its definition was not found in our unit file')
    first_of: dict[int, trial.Chunk] = {chunk.first: chunk for chunk in chunks}
    items: list[Item] = []
    index: int = 0
    while index <= target.last:
        chunk: trial.Chunk | None = first_of.get(index)
        if chunk is None:
            if DIRECTIVE.match(lines[index]) is None:
                index += 1  # blank lines and comments between declarations
                continue
            end: int = index
            while lines[end].rstrip().endswith('\\'):
                end += 1
            items.append(directive_item(lines[index:end + 1]))
            index = end + 1
            continue
        index = chunk.last + 1
        text: list[str] = lines[chunk.first:chunk.last + 1]
        if chunk is target:
            items.append(Item(text, 'function', frozenset({function}), frozenset(IDENTIFIER.findall(code_of(text)))))
            break
        opened: re.Match[str] | None = NAMESPACE.match(text[0])
        if opened is not None:  # a public source imported whole: kept when its name is used (`rd_…::T`)
            text = declarations_of_block(text)
            items.append(Item(text, 'declaration', frozenset({opened.group(1)}),
                              frozenset(IDENTIFIER.findall(code_of(text)))))
            continue
        # a `#pragma` inside a body still holds for what follows: it outlives the declaration it sits in
        inside: list[str] = [line for line in text if DIRECTIVE.match(line)]
        reduced: list[str] | None = prototype(text) if chunk.function in game_functions else None
        if reduced is not None:
            if chunk.was_cpp:  # declared in an `extern "C" { }` block, in a C++ zone: the C name stays
                reduced = ['extern "C" ' + reduced[0], *reduced[1:]]
            items.append(Item(reduced, 'declaration', frozenset({chunk.function}),
                              frozenset(IDENTIFIER.findall(reduced[0]))))
            items += [directive_item([line]) for line in inside]
            continue
        # directives that open or close the chunk are items of their own, so that the declaration between
        # them is kept only when needed; one inside the code keeps the whole chunk ('other')
        lead: int = 0
        while lead < len(text) and (DIRECTIVE.match(text[lead]) or not text[lead].strip()):
            lead += 1
        tail: int = len(text)
        while tail > lead and (DIRECTIVE.match(text[tail - 1]) or not text[tail - 1].strip()):
            tail -= 1
        middle: list[str] = text[lead:tail]
        items += [directive_item([line]) for line in text[:lead] if DIRECTIVE.match(line)]
        if middle:
            code: str = code_of(middle)
            names: frozenset[str] = frozenset({chunk.function}) if chunk.function else declared_names(code)
            within: bool = any(DIRECTIVE.match(line) for line in middle)
            kind: str = 'other' if within else 'function' if chunk.function else 'declaration'
            items.append(Item(middle, kind, names, frozenset(IDENTIFIER.findall(code))))
        items += [directive_item([line]) for line in text[tail:] if DIRECTIVE.match(line)]
    return items[:-1], items[-1]


def close_over(items: list[Item], needed: set[str]) -> None:
    """Keep what declares a needed name, and what those declarations need, until nothing is added."""
    changed: bool = True
    while changed:
        changed = False
        for item in reversed(items):
            if item.kind in ('pragma', 'conditional', 'other'):
                item.keep = True
            elif not item.keep and item.names & needed:
                item.keep = True
                changed = True
            # an include guard is no reason to keep what it guards
            if item.keep and item.kind != 'conditional' and not item.uses <= needed:
                needed |= item.uses
                changed = True


def drop_empty_conditionals(lines: list[str]) -> list[str]:
    """`#if … #endif` with nothing left inside, innermost first."""
    while True:
        for index in range(len(lines) - 1):
            opening: re.Match[str] | None = DIRECTIVE.match(lines[index])
            if opening is None or opening.group(1) not in ('if', 'ifdef', 'ifndef'):
                continue
            end: int = index + 1
            while end < len(lines) and (not lines[end].strip() or (
                    (found := DIRECTIVE.match(lines[end])) and found.group(1) in ('else', 'elif'))):
                end += 1
            closing: re.Match[str] | None = DIRECTIVE.match(lines[end]) if end < len(lines) else None
            if closing is not None and closing.group(1) == 'endif' and not lines[index].rstrip().endswith('\\'):
                del lines[index:end + 1]
                break
        else:
            return lines


class Checker:
    """The public project's tools/check_func.py, run in the retargeted tree."""

    def __init__(self, tree: Path) -> None:
        self.tree: Path = tree
        self.scratch: Path = tree / 'build/tmp/export'
        self.scratch.mkdir(parents=True, exist_ok=True)
        self.environment: dict[str, str] = dict(os.environ)
        self.environment.pop('PYTHONPATH', None)
        if os.name == 'nt':
            self.environment.update(PYTHONUTF8='1', PYTHONPATH=str(tree / 'tools/winshim'))
        self.runs: int = 0

    def run(self, name: str, text: str, suffix: str = '.c') -> tuple[bool, str]:
        """Whether `name` is identical to main.dol and nothing else in the file differs; the checker's output.
        The compiler takes the language from the suffix: `.cpp` for C++."""
        self.runs += 1
        source: Path = self.scratch / f'{name}{suffix}'
        source.write_text(text, encoding='utf-8', newline='\n')
        done: subprocess.CompletedProcess[str] = subprocess.run(
            [sys.executable, 'tools/check_func.py', source.relative_to(self.tree).as_posix()], cwd=self.tree,
            capture_output=True, text=True, encoding='utf-8', errors='replace', env=self.environment)
        exact: bool = done.returncode == 0 and re.search(rf'^  OK   {name} ', done.stdout, re.M) is not None
        return exact, done.stdout


# Helpers the C++ compiler calls by itself, linked from the runtime's sources in the public build. The checker
# cannot match them by name (their symbols are `fn_…` there); the public project keeps such files and notes it
# (src/game/rH_80112B48/NOTES.md: `__ptmf_scall` in fn_80121E3C.cpp).
RUNTIME_HELPERS: frozenset[str] = frozenset({'__ptmf_scall', '__ptmf_test'})


def unchecked(output: str) -> list[str]:
    """The references the checker could not verify, the runtime's own helpers aside."""
    found: re.Match[str] | None = re.search(r'were not checked: (.*)', output)
    names: list[str] = [name.strip() for name in found.group(1).split(',')] if found else []
    return [name for name in names if name and name not in RUNTIME_HELPERS]


def verified(result: tuple[bool, str]) -> bool:
    """Exact, with every reference checked: a pragma whose removal gives a C++ name to a C function (`f__Fii`)
    leaves the code identical but the reference unchecked."""
    return result[0] and not unchecked(result[1])


def minimize(parts: list[Item], kinds: frozenset[str], test: Callable[[list[Item]], bool]) -> list[Item]:
    """Remove the parts of the given kinds that `test` does not miss, by runs of halving length.

    Only pragmas are given: our unit files leave the settings of earlier functions open, and which of them
    still matter here cannot be read from the text. Declarations stay even when the code compiles the same
    without them: a call through an implicit declaration is not source worth keeping."""
    removable: list[int] = [index for index, item in enumerate(parts) if item.kind in kinds]
    dropped: set[int] = set()
    size: int = max(1, len(removable) // 2)
    while size >= 1:
        position: int = 0
        while position < len(removable):
            run: set[int] = set(removable[position:position + size]) - dropped
            if run and test([item for index, item in enumerate(parts) if index not in dropped | run]):
                dropped |= run
            position += size
        size //= 2
    return [item for index, item in enumerate(parts) if index not in dropped]


def needed_back(items: list[Item], test: Callable[[list[Item]], bool]) -> set[int]:
    """Items left out by the closure that the function still needs to be exact, found by binary search over
    the prefixes of what was left out. mwcc's choices can depend on declarations the function never names:
    on 01/12/2026, fn_80222540 swapped two instructions without an unrelated function, a float and a
    prototype. Declarations come before their uses, so a prefix holds what its last item needs."""
    kept: set[int] = {index for index, item in enumerate(items) if item.keep}
    left: list[int] = [index for index in range(len(items)) if index not in kept]
    needed: set[int] = set()

    def exact_with(extra: set[int]) -> bool:
        return test([item for index, item in enumerate(items) if index in kept | needed | extra])

    while left and not exact_with(set()):
        low, high = 0, len(left)  # left[:high] is enough, left[:low] is not
        while high - low > 1:
            middle: int = (low + high) // 2
            if exact_with(set(left[:middle])):
                high = middle
            else:
                low = middle
        needed.add(left[high - 1])
        left = left[:high - 1]
    return needed


def render(items: list[Item], target: Item, header: list[str]) -> str:
    body: list[str] = []
    for item in items:
        body += item.lines
    return '\n'.join([*header, *drop_empty_conditionals(body), '', *target.lines]) + '\n'


def region_of(tree: Path, address: int) -> str:
    """The folder of src/game whose address is the nearest below, as the public tools name regions."""
    best: tuple[int, str] | None = None
    for folder in (tree / 'src/game').iterdir():
        found: re.Match[str] | None = re.fullmatch(r'r\w+_([0-9A-F]{8})', folder.name)
        if found and int(found.group(1), 16) <= address and (best is None or int(found.group(1), 16) > best[0]):
            best = (int(found.group(1), 16), folder.name)
    if best is None:
        raise ValueError('no region folder below this address')
    return best[1]


SYMBOL: re.Pattern[str] = re.compile(r'^(\S+) = (\S+):0x([0-9A-F]{8});', re.M)
NAME_OR_STRING: re.Pattern[str] = re.compile(r'"(?:\\.|[^"\\])*"|\b[A-Za-z_]\w*\b')


def tree_names(tree: Path) -> dict[str, str]:
    """Our name of a symbol -> the name the tree's sources use for the same address. Our project gave the
    SDK functions their public names (`strcmp`); the public sources call everything by address (`fn_…`) and
    get the real names through an alias header."""
    theirs: dict[tuple[str, str], str] = {}
    known: set[str] = set()
    for name, section, address in SYMBOL.findall((tree / 'config/RFEE01/symbols.base.txt').read_text(encoding='utf-8')):
        theirs.setdefault((section, address), name)
        known.add(name)
    names: dict[str, str] = {}
    for name, section, address in SYMBOL.findall((PROJECT / 'config/RFEE01/symbols.txt').read_text(encoding='utf-8')):
        other: str | None = theirs.get((section, address))
        if other is not None and other != name and name not in known:
            names[name] = other
    return names


NAMESPACE: re.Pattern[str] = re.compile(r'^namespace\s+(\w+)\s*\{\s*$')


GAME_SYMBOL: re.Pattern[str] = re.compile(r'^(?:fn|lbl)_[0-9A-F]{8}$')


def c_linkage(item: Item) -> Item:
    """A declaration or definition of the game's own symbols (`fn_…`, `lbl_…`) inside a block, given C linkage.

    Inside `namespace rd_…` they get C++ names (`fn_80079110__14rd_fn_80226410FUi`): objdiff matches the code
    by address, but nothing of that name exists in the game, and the public project's checker refuses them."""
    if item.kind not in ('declaration', 'function') or not any(GAME_SYMBOL.match(name) for name in item.names):
        return item
    first: str = item.lines[0]
    if 'extern "C"' in first or first.lstrip().startswith(('static', 'typedef', '#')):
        return item
    first = re.sub(r'^(\s*)(?:extern\s+)?', lambda found: found.group(1) + 'extern "C" ', first, count=1)
    return Item([first, *item.lines[1:]], item.kind, item.names, item.uses, item.keep)


def block(lines: list[str], function: str) -> tuple[int, int] | None:
    """The lines of the `namespace rd_… {` and of its `}` around the definition of `function`, or None.

    Public sources imported into our units are each wrapped in such a block, under `#pragma cplusplus on`; a
    helper that matches one of their functions edits it there. Each block declares its own types (its `u32`
    is not the unit's), so the function is exported inside its block, as C++."""
    definition: re.Pattern[str] = re.compile(r'^\S[^;{}]*?\b' + re.escape(function) + r'\s*\(')
    at: int | None = next((index for index, line in enumerate(lines)
                           if definition.search(line) and not line.rstrip().endswith(';')
                           and any('{' in later for later in lines[index:index + 6])), None)
    if at is None:
        return None
    for start in range(at, -1, -1):
        if not NAMESPACE.match(lines[start]):
            continue
        depth, in_comment = 0, False
        for end in range(start, len(lines)):
            text, in_comment = trial.code_of(lines[end], in_comment)
            depth += text.count('{') - text.count('}')
            if depth == 0:
                break
        if end > at and depth == 0 and trial.code_of(lines[end], False)[0] == '}':
            return start, end
    return None


def export(function: str, unit: str, tree: Path, game_functions: frozenset[str], names: dict[str, str],
           checker: Checker) -> tuple[str, str]:
    """The text of the per-function file and its suffix. Raises ValueError with the reason when it cannot be
    made exact."""
    source: Path = PROJECT / 'src/auto' / f'{unit}.c'
    lines: list[str] = [NAME_OR_STRING.sub(lambda found: names.get(found.group(0), found.group(0)), line)
                        for line in expanded(source, set())]
    suffix: str = '.c'
    span: tuple[int, int] | None = block(lines, function)
    if span is None:
        items, target = items_up_to(lines, function, game_functions)
    else:  # the unit up to its block (other blocks whole), then its own block cut down like a unit file
        start, end = span
        before, _ = items_up_to([*lines[:start], 'void export_end_(void) {}'], 'export_end_', game_functions)
        inner, target = items_up_to(lines[start + 1:end], function, game_functions)
        inner = [c_linkage(item) for item in inner]
        items = [*before, Item([lines[start]], 'other', frozenset(), frozenset()), *inner]
        target = c_linkage(target)
        target = Item([*target.lines, '}'], target.kind, target.names, target.uses)
    header: list[str] = [
        f'/* {function}: matched in our reconstruction of revision 0 (unit {unit}), absent from the public',
        ' * project. Extracted by tools/public_base/public_base_export.py with the declarations it needs; checked with',
        ' * tools/check_func.py against both revisions. */']
    needed: set[str] = set(target.uses)
    exact: bool = False
    output: str = ''
    for _ in range(MAX_REPAIRS):
        close_over(items, needed)
        exact, output = checker.run(function, render([item for item in items if item.keep], target, header), suffix)
        if exact or 'COMPILE FAILED' not in output:
            break
        missed: set[str] = {name for groups in UNDEFINED.findall(output) for name in groups if name} - needed
        if not missed:
            break
        needed |= missed
    if not exact:
        exact, output = checker.run(function, render(items, target, header), suffix)
        if not exact:
            raise ValueError('not exact with the public compiler and flags: ' + ' | '.join(
                line.strip() for line in output.splitlines() if 'DIFF' in line or 'Error' in line)[:300])
        for index in needed_back(items, lambda parts: checker.run(function, render(parts, target, header),
                                                                  suffix)[0]):
            items[index].keep = True
    kept: list[Item] = minimize([item for item in items if item.keep], frozenset({'pragma'}),
                                lambda parts: verified(checker.run(function, render(parts, target, header), suffix)))
    written: set[str] = set()
    unique: list[Item] = []
    for item in kept:  # our unit files repeat the same declaration before each function that uses it
        key: str = '\n'.join(item.lines)
        if item.kind != 'declaration' or key not in written:
            unique.append(item)
        written.add(key)
    text: str = render(unique, target, header)
    exact, output = checker.run(function, text, suffix)
    if not exact:
        raise ValueError('the shrunk file is no longer exact')
    if unchecked(output):
        raise ValueError(f'references the checker cannot verify: {", ".join(unchecked(output))[:200]}')
    return text, suffix


def for_revision_1(text: str, back: Revision) -> str:
    """The file at the addresses of revision 1. Raises ValueError when a name has no address there."""
    unmapped: list[str] = []

    def rename(found: re.Match[str]) -> str:
        name: str | None = back.rename(found.group(0))
        if name is None:
            unmapped.append(found.group(0))
        return name or found.group(0)
    renamed: str = AUTO_NAME.sub(rename, text)
    if unmapped:
        raise ValueError(f'no address in revision 1 for {", ".join(sorted(set(unmapped)))}')
    return renamed


def main() -> None:
    parser: argparse.ArgumentParser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('functions', nargs='+', help='names in our project, as in symbols.txt (revision 0)')
    parser.add_argument('--tree', type=Path, default=ROOT / '.local/retarget/rd-rev0',
                        help='tree of revision 0, where our sources are checked first')
    parser.add_argument('--published-tree', type=Path, default=ROOT / '.local/retarget/rd-rev1',
                        help='tree of revision 1, where the file to write is checked')
    parser.add_argument('--out', type=Path, default=OVERLAY)
    args: argparse.Namespace = parser.parse_args()
    tree: Path = args.tree.resolve()
    published: Path = args.published_tree.resolve()
    out: Path = args.out.resolve()
    game_functions: frozenset[str] = frozenset(
        re.findall(r'^(\S+) = \.text:0x[0-9A-F]{8}; // type:function',
                   (tree / 'config/RFEE01/symbols.base.txt').read_text(encoding='utf-8'), re.M))
    connection: sqlite3.Connection = sqlite3.connect(f'file:{DATABASE}?mode=ro', uri=True)
    checker: Checker = Checker(tree)
    published_checker: Checker = Checker(published)
    back: Revision = Revision.load().inverse()
    names: dict[str, str] = tree_names(tree)
    failed: int = 0
    for function in args.functions:
        row: tuple[str, str, int] | None = connection.execute(
            "select unit, status, vram from functions where name = ? or json_extract(meta, '$.symbol') = ?",
            (function, function)).fetchone()
        if row is None or row[1] != 'matched':
            print(f'{function}: not a matched function of our project')
            failed += 1
            continue
        before: int = checker.runs
        try:
            made, suffix = export(function, row[0].rsplit('/', 1)[-1], tree, game_functions, names, checker)
            text: str = for_revision_1(made, back)
            theirs: str = for_revision_1(function, back)
            exact, output = published_checker.run(theirs, text, suffix)
            if not exact or unchecked(output):
                raise ValueError('exact for revision 0 but not for revision 1: ' + ' | '.join(
                    line.strip() for line in output.splitlines() if re.search(r'DIFF|Error|not checked', line))[:300])
            target: Path = out / 'src/game' / region_of(published, int(theirs[3:], 16)) / f'{theirs}{suffix}'
            if (published / target.relative_to(out)).exists() and not target.exists():
                raise ValueError(f'{target.relative_to(out).as_posix()} exists in the public project')
        except ValueError as reason:
            print(f'{function}: {reason}')
            failed += 1
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding='utf-8', newline='\n')
        print(f'{function}: exact in both revisions, {text.count(chr(10))} lines, {checker.runs - before} checks -> '
              f'{target.relative_to(out).as_posix()}', flush=True)
    raise SystemExit(1 if failed else 0)


if __name__ == '__main__':
    main()
