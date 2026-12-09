"""Give each game source its own copy of the types it defines, as the console build did.

docs/porting-notes.md, section 7.3.

On the Wii each source was compiled and linked as the console build did. The native port links all the
per-function sources into one program, in one global namespace: two sources that each define a `struct Slot` with
an inline `Slot::init`, an implicit `Slot::operator=` or a template instance on `Slot` emit COMDAT sections of the
same name, and the linker keeps one of them for every caller (tools/native/inventories/native_odr_inventory.py finds them).

Under TARGET_PC, every class, struct, union and class template that a C++ game source defines at file scope is put
in an anonymous namespace, unless something outside the file can name it:

- a function with C++ linkage, not inline, declares it in its signature (its mangled name names the type);
- a variable with C++ linkage declares it in its type; at file scope of the source itself, the declaration is put
  in `extern "C" { }` instead, which keeps the variable's name (global variables are not mangled) and lets the type
  be local;
- one of its members is defined out of the class without `inline`, or is declared, used and not defined in the
  file, or it has static data members (their symbols are shared);
- another declaration of the name lies in a header or cannot be wrapped (a definition that also defines a
  variable, an elaborated type in a declaration);
- a type that stays shared holds it as a field or a base.

The decision is read from Clang's AST of the source with every other native edit applied, so nothing is listed by
hand; the original text stays in the `#else` (the inserted lines are the only change). C sources are untouched: C
has no COMDAT. The same transformation applies to the C++ sources of a fallback lot (`odr_fallback_source`, and the
`derive` command, which rebuilds a lot's objects).
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from typing import Any, Iterable

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import _paths  # noqa: E402,F401
from _paths import remap_moved_tool_paths  # noqa: E402

ROOT: Path = Path(__file__).resolve().parents[3]
CLANG: Path = ROOT / '.tools/llvm-mingw/llvm-mingw-20261117-ucrt-x86_64/bin/clang.exe'
CACHE: Path = ROOT / '.local/cache/odr-ast'
TARGET: str = 'x86_64-w64-windows-gnu'
GAME: Path = Path('src/game')
FALLBACKS_DIR: Path = ROOT / 'public-base/fallbacks'
OPEN_LOCAL: str = '\n#if TARGET_PC\nnamespace { /* native: file-local type (native_odr_overlay.py) */\n#endif\n'
CLOSE_LOCAL: str = '\n#if TARGET_PC\n} /* namespace */\n#endif\n'
OPEN_C: str = '\n#if TARGET_PC\nextern "C" { /* native: keeps the name, lets the type be file-local (native_odr_overlay.py) */\n#endif\n'
CLOSE_C: str = '\n#if TARGET_PC\n} /* extern "C" */\n#endif\n'
RECORD_KINDS: frozenset[str] = frozenset({'CXXRecordDecl', 'RecordDecl', 'ClassTemplateDecl',
                                          'ClassTemplateSpecializationDecl',
                                          'ClassTemplatePartialSpecializationDecl'})
METHOD_KINDS: frozenset[str] = frozenset({'CXXMethodDecl', 'CXXConstructorDecl', 'CXXDestructorDecl',
                                          'CXXConversionDecl'})
WORD = re.compile(r'[A-Za-z_]\w*')
FALLBACK_RECORD_HEAD: re.Pattern[str] = re.compile(r'\b(?:struct|class)\s+([A-Za-z_]\w*)\s*(?::[^{};]*)?\{')
FALLBACK_METHOD_DECL: re.Pattern[str] = re.compile(r'([~A-Za-z_]\w*)\s*\([^()]*\)\s*(?:const)?\s*(?:=\s*0)?$')


def detect_clang() -> Path:
    env_bin: str | None = os.environ.get('FE10_LLVM_MINGW_BIN')
    if env_bin:
        candidate: Path = Path(env_bin) / 'clang.exe'
        if candidate.is_file():
            return candidate
    if CLANG.is_file():
        return CLANG
    tool_root: Path = ROOT / '.tools/llvm-mingw'
    if tool_root.is_dir():
        found: list[Path] = sorted(tool_root.glob('*/bin/clang.exe'))
        if found:
            return found[-1]
    return CLANG


# ---------------------------------------------------------------------------------------------------------------
# Reading Clang's JSON AST

@dataclass
class Place:
    file: str
    offset: int
    length: int
    macro: bool


@dataclass
class Decl:
    """A declaration at file scope (also inside extern "C"/"C++" blocks and named namespaces)."""
    node: dict[str, Any]
    kind: str
    name: str
    begin: Place
    end: Place
    extern_c: bool
    namespace: tuple[str, ...]  # named namespaces; '' for an anonymous one
    wrappable_scope: bool  # directly at file scope or in a linkage block, so a namespace can be opened around it


class Cursor:
    """Clang writes a location's file only when it changes: follow every location in document order."""

    def __init__(self) -> None:
        self.file: str = ''

    def bare(self, loc: dict[str, Any]) -> Place:
        if 'file' in loc:
            self.file = loc['file']
        return Place(self.file, int(loc.get('offset', -1)), int(loc.get('tokLen', 0)), False)

    def place(self, loc: dict[str, Any]) -> Place:
        if not loc:
            return Place(self.file, -1, 0, True)
        if 'spellingLoc' in loc or 'expansionLoc' in loc:
            result = Place(self.file, -1, 0, True)
            for key in ('spellingLoc', 'expansionLoc'):
                if key in loc:
                    result = self.bare(loc[key])
            result.macro = True
            return result
        return self.bare(loc)

    def follow(self, value: Any) -> None:
        if isinstance(value, dict):
            for key, item in value.items():
                if key == 'includedFrom':
                    continue
                if key in ('loc', 'begin', 'end', 'spellingLoc', 'expansionLoc') and isinstance(item, dict):
                    self.place(item)
                elif key == 'file' and isinstance(item, str):
                    self.file = item
                else:
                    self.follow(item)
        elif isinstance(value, list):
            for item in value:
                self.follow(item)


def collect(tu: dict[str, Any]) -> list[Decl]:
    cursor = Cursor()
    found: list[Decl] = []

    def visit(node: dict[str, Any], extern_c: bool, namespace: tuple[str, ...], wrappable: bool) -> None:
        begin: Place = Place('', -1, 0, True)
        end: Place = Place('', -1, 0, True)
        cursor.place(node.get('loc', {}))
        if 'range' in node:
            begin = cursor.place(node['range'].get('begin', {}))
            end = cursor.place(node['range'].get('end', {}))
        kind: str = node.get('kind', '')
        for key, value in node.items():
            if key not in ('loc', 'range', 'inner'):
                cursor.follow(value)
        if node.get('isImplicit') and kind != 'LinkageSpecDecl':
            cursor.follow(node.get('inner', []))
            return
        if kind == 'LinkageSpecDecl':
            for child in node.get('inner', []):
                visit(child, node.get('language') == 'C', namespace, wrappable)
            return
        if kind == 'NamespaceDecl':
            for child in node.get('inner', []):
                visit(child, extern_c, (*namespace, node.get('name', '')), False)
            return
        found.append(Decl(node, kind, node.get('name', ''), begin, end, extern_c, namespace, wrappable))
        cursor.follow(node.get('inner', []))

    for child in tu.get('inner', []):
        visit(child, False, (), True)
    return found


def type_text(node: dict[str, Any]) -> str:
    kind: dict[str, Any] = node.get('type', {})
    return f"{kind.get('qualType', '')} {kind.get('desugaredQualType', '')}"


def has_body(node: dict[str, Any]) -> bool:
    if node.get('explicitlyDefaulted') or node.get('explicitlyDeleted') or node.get('pure'):
        return True
    return any(child.get('kind') in ('CompoundStmt', 'CXXTryStmt') for child in node.get('inner', []))


def walk(node: dict[str, Any]) -> Iterable[dict[str, Any]]:
    yield node
    for child in node.get('inner', []):
        yield from walk(child)


# ---------------------------------------------------------------------------------------------------------------
# Deciding what can be local

@dataclass
class Plan:
    wraps: list[tuple[int, int]] = field(default_factory=list)  # byte ranges put in an anonymous namespace
    externs: list[tuple[int, int]] = field(default_factory=list)  # byte ranges put in extern "C"
    local: list[str] = field(default_factory=list)
    kept: dict[str, str] = field(default_factory=dict)  # name -> reason
    defined_members: dict[str, list[str]] = field(default_factory=dict)  # candidate -> inline methods defined here
    needed_members: dict[str, list[str]] = field(default_factory=dict)  # record -> methods used/virtual & undefined
    contents: dict[str, list[str]] = field(default_factory=dict)  # candidate -> other candidates held/inherited
    signatures: dict[str, list[str]] = field(default_factory=dict)  # candidate -> candidates in undefined method sigs
    decl_wraps: list[tuple[int, int, list[str]]] = field(default_factory=list)  # (begin, end, names)
    decl_externs: list[tuple[int, int, list[str]]] = field(default_factory=list)  # (begin, end, referenced names)

    def to_json(self) -> dict[str, Any]:
        return {
            'wraps': self.wraps,
            'externs': self.externs,
            'local': self.local,
            'kept': self.kept,
            'defined_members': self.defined_members,
            'needed_members': self.needed_members,
            'contents': self.contents,
            'signatures': self.signatures,
            'decl_wraps': [[b, e, names] for b, e, names in self.decl_wraps],
            'decl_externs': [[b, e, names] for b, e, names in self.decl_externs],
        }

    @staticmethod
    def from_json(data: dict[str, Any]) -> 'Plan':
        return Plan(
            [tuple(w) for w in data['wraps']],  # type: ignore[misc]
            [tuple(e) for e in data['externs']],  # type: ignore[misc]
            list(data['local']),
            dict(data['kept']),
            {k: list(v) for k, v in data.get('defined_members', {}).items()},
            {k: list(v) for k, v in data.get('needed_members', {}).items()},
            {k: list(v) for k, v in data.get('contents', {}).items()},
            {k: list(v) for k, v in data.get('signatures', {}).items()},
            [(int(b), int(e), list(names)) for b, e, names in data.get('decl_wraps', [])],
            [(int(b), int(e), list(names)) for b, e, names in data.get('decl_externs', [])],
        )


def statement_end(text: bytes, offset: int) -> int | None:
    """The offset just after the `;` that ends a declaration whose last token ends at `offset`."""
    depth: int = 0
    index: int = offset
    while index < len(text):
        char: int = text[index]
        if text.startswith(b'//', index):
            index = text.find(b'\n', index)
            if index < 0:
                return None
            continue
        if text.startswith(b'/*', index):
            index = text.find(b'*/', index)
            if index < 0:
                return None
            index += 2
            continue
        if char == ord('('):
            depth += 1
        elif char == ord(')'):
            depth -= 1
        elif char == ord(';') and depth == 0:
            return index + 1
        elif char in b'{}#':
            return None
        index += 1
    return None


def is_main(place: Place, main: str) -> bool:
    return not place.macro and place.offset >= 0 and place.file.replace('\\', '/').endswith(main)


def plan_source(tu: dict[str, Any], main: str, text: bytes) -> Plan:
    """Which file-scope types of `main` can be local, and the byte ranges to wrap."""
    decls: list[Decl] = collect(tu)
    plan = Plan()

    # Statements of the main file at file scope: a record and the typedef or variables declared with it.
    groups: list[list[Decl]] = []
    for decl in decls:
        if not (decl.wrappable_scope and is_main(decl.begin, main) and is_main(decl.end, main)):
            continue
        if groups and groups[-1][0].wrappable_scope and decl.begin.offset <= max(
                d.end.offset + d.end.length for d in groups[-1]) and decl.extern_c == groups[-1][0].extern_c:
            groups[-1].append(decl)
        else:
            groups.append([decl])
    group_of: dict[int, list[Decl]] = {id(d): g for g in groups for d in g}

    aliases: dict[str, set[str]] = {}
    for decl in decls:
        for node in walk(decl.node):
            if node.get('kind') in ('TypedefDecl', 'TypeAliasDecl') and node.get('name'):
                aliases.setdefault(node['name'], set()).update(WORD.findall(type_text(node)))

    def names_in(text_: str) -> set[str]:
        seen: set[str] = set()
        pending: list[str] = WORD.findall(text_)
        while pending:
            word = pending.pop()
            if word not in seen:
                seen.add(word)
                pending.extend(aliases.get(word, ()))
        return seen

    # Candidates: records and class templates defined by the main file at file scope.
    candidates: dict[str, list[Decl]] = {}
    for decl in decls:
        if decl.kind in RECORD_KINDS and decl.name and not decl.namespace and decl.wrappable_scope \
                and is_main(decl.begin, main):
            node = decl.node
            if decl.kind == 'ClassTemplateDecl' or node.get('completeDefinition'):
                candidates.setdefault(decl.name, []).append(decl)
    for decl in decls:  # anonymous records named by a typedef in the same statement
        if decl.kind == 'TypedefDecl' and id(decl) in group_of:
            group = group_of[id(decl)]
            if any(d.kind in RECORD_KINDS and not d.name and d.node.get('completeDefinition') for d in group):
                candidates.setdefault(decl.name, []).append(decl)
    if not candidates:
        return plan

    kept: dict[str, str] = {}

    def keep(name: str, reason: str) -> None:
        if name in candidates and name not in kept:
            kept[name] = reason

    # Every declaration of a candidate name must be a wrappable statement of the main file.
    for decl in decls:
        names: set[str] = set()
        if decl.kind in RECORD_KINDS and decl.name in candidates:
            names.add(decl.name)
        if decl.kind in ('TypedefDecl', 'TypeAliasDecl') and decl.name in candidates:
            names.add(decl.name)
        if decl.namespace:
            continue  # another entity: a name in a namespace does not meet the global one
        for name in names:
            if not decl.wrappable_scope or not is_main(decl.begin, main):
                keep(name, 'declared outside the file or outside its file scope')
            elif any(d.kind not in RECORD_KINDS and d.kind not in ('TypedefDecl', 'TypeAliasDecl')
                     and not (d.kind == 'VarDecl' and d.node.get('storageClass') == 'static')
                     for d in group_of.get(id(decl), [decl])):
                keep(name, 'declared together with a variable or a function')

    owners: dict[str, str] = {}  # id of a record (or of a record nested in it) -> file-scope name
    for decl in decls:
        if decl.kind in RECORD_KINDS and not decl.namespace:
            for node in walk(decl.node):
                if node.get('kind') in RECORD_KINDS and 'id' in node:
                    owners[node['id']] = decl.name

    defined_inline_funcs: set[str] = {
        decl.name for decl in decls
        if decl.kind == 'FunctionDecl' and not decl.namespace and decl.node.get('inline') and has_body(decl.node)
    }
    defined_members_map: dict[str, set[str]] = {}
    needed_members_map: dict[str, set[str]] = {}

    externs: list[list[Decl]] = []
    for decl in decls:
        node = decl.node
        anonymous: bool = '' in decl.namespace
        if decl.kind == 'FunctionDecl' or decl.kind == 'FunctionTemplateDecl':
            if decl.kind == 'FunctionTemplateDecl' or decl.extern_c or anonymous \
                    or node.get('storageClass') == 'static':
                continue
            if node.get('inline') and (has_body(node) or decl.name in defined_inline_funcs):
                continue
            for name in names_in(type_text(node)) & candidates.keys():
                keep(name, f'C++ signature of {decl.name}')
        elif decl.kind == 'VarDecl':
            if decl.extern_c or anonymous or node.get('storageClass') == 'static':
                continue
            named: set[str] = names_in(type_text(node)) & candidates.keys()
            if not named:
                continue
            group = group_of.get(id(decl))
            same: list[Decl] = [d for d in decls if d.kind == 'VarDecl' and group
                                and any(d.name == member.name for member in group)]
            if group and all(d.kind == 'VarDecl' and not d.extern_c for d in group) \
                    and all(id(d) in group_of and not d.namespace for d in same) and not decl.namespace:
                if group not in externs:
                    externs.append(group)
            else:
                for name in named:
                    keep(name, f'C++ variable {decl.name}')
        elif decl.kind in METHOD_KINDS:  # out-of-line member definitions
            owner = owners.get(node.get('parentDeclContextId', ''))
            if owner in candidates and has_body(node):
                if node.get('inline'):
                    if decl.name:
                        defined_members_map.setdefault(owner, set()).add(decl.name)
                else:
                    keep(owner, f'member defined outside the class without inline ({decl.name})')

    # Members of the candidates: declared, used and not defined here; static data members.
    defined_out_of_line: set[str] = {d.node.get('previousDecl', '') for d in decls
                                     if d.kind in METHOD_KINDS and has_body(d.node)}
    contents: dict[str, set[str]] = {}
    signatures: dict[str, set[str]] = {}  # candidates named by the signature of a method defined elsewhere
    for name, definitions in candidates.items():
        held: set[str] = set()
        named: set[str] = set()
        for decl in definitions:
            for node in walk(decl.node):
                kind = node.get('kind', '')
                if kind in METHOD_KINDS and not node.get('isImplicit'):
                    mname: str = node.get('name', '')
                    if has_body(node):
                        if mname:
                            defined_members_map.setdefault(name, set()).add(mname)
                    elif node.get('id') not in defined_out_of_line:
                        named |= names_in(type_text(node))
                        if node.get('isUsed') or node.get('isReferenced'):
                            keep(name, f'member used and defined elsewhere ({mname})')
                            if mname:
                                needed_members_map.setdefault(name, set()).add(mname)
                        elif node.get('virtual'):
                            # A virtual call does not mark the method used in the AST, but Clang requires its definition
                            # once the class has no linkage.
                            keep(name, f'virtual method defined elsewhere ({mname})')
                            if mname:
                                needed_members_map.setdefault(name, set()).add(mname)
                elif kind == 'VarDecl' and node.get('storageClass') == 'static' and node is not decl.node:
                    keep(name, f'static member {node.get("name", "")}')
                elif kind == 'FieldDecl':
                    held |= names_in(type_text(node))
            for base in decl.node.get('bases', []):
                held |= names_in(base.get('type', {}).get('qualType', ''))
        contents[name] = held & candidates.keys()
        signatures[name] = named & candidates.keys() - {name}

    # Methods of shared classes whose signatures name a candidate and that are defined elsewhere,
    # and undefined used/virtual methods of non-candidate file-scope records (for cross-TU sharing).
    for decl in decls:
        if decl.kind not in RECORD_KINDS or decl.name in candidates or decl.namespace:
            continue
        for node in walk(decl.node):
            if node.get('kind') in METHOD_KINDS and not node.get('isImplicit') and not has_body(node) \
                    and node.get('id') not in defined_out_of_line:
                for name in names_in(type_text(node)) & candidates.keys():
                    keep(name, f'shared method {decl.name}::{node.get("name", "")}')
                if decl.name and (node.get('isUsed') or node.get('isReferenced') or node.get('virtual')):
                    mname = node.get('name', '')
                    if mname:
                        needed_members_map.setdefault(decl.name, set()).add(mname)

    # What a shared type holds, or names in a method defined elsewhere, stays shared.
    changed: bool = True
    while changed:
        changed = False
        for name in list(kept):
            for held_name in contents.get(name, ()):
                if held_name not in kept:
                    kept[held_name] = f'contained in {name}, shared'
                    changed = True
            for named_name in signatures.get(name, ()):
                if named_name not in kept:
                    kept[named_name] = f'shared method {name}::...'
                    changed = True

    plan.kept = dict(sorted(kept.items()))
    plan.local = sorted(candidates.keys() - kept.keys())
    plan.defined_members = {k: sorted(v) for k, v in sorted(defined_members_map.items()) if v}
    plan.needed_members = {k: sorted(v) for k, v in sorted(needed_members_map.items()) if v}
    plan.contents = {k: sorted(v) for k, v in sorted(contents.items()) if v}
    plan.signatures = {k: sorted(v) for k, v in sorted(signatures.items()) if v}

    local: set[str] = set(plan.local)
    for group in groups:
        names = {d.name for d in group if d.kind in RECORD_KINDS and d.name} | {
            d.name for d in group if d.kind in ('TypedefDecl', 'TypeAliasDecl') and d.name in candidates}
        if not names & local:
            continue
        if names - local:
            continue  # the statement also declares a shared name
        last: Decl = max(group, key=lambda d: d.end.offset + d.end.length)
        end = statement_end(text, last.end.offset + last.end.length)
        if end is None:
            plan.local = [n for n in plan.local if n not in names]
            plan.kept.update({n: 'end of declaration not found' for n in names if n})
            continue
        begin: int = min(d.begin.offset for d in group)
        plan.wraps.append((begin, end))
        plan.decl_wraps.append((begin, end, sorted(names)))
    for group in externs:
        ref_names: set[str] = names_in(' '.join(type_text(d.node) for d in group)) & set(plan.local)
        if not ref_names:
            continue
        last = max(group, key=lambda d: d.end.offset + d.end.length)
        end = statement_end(text, last.end.offset + last.end.length)
        if end is not None:
            begin = min(d.begin.offset for d in group)
            plan.externs.append((begin, end))
            plan.decl_externs.append((begin, end, sorted(ref_names)))
    return plan


def finalize_plan(plan: Plan, external_needed: dict[str, set[str]]) -> Plan:
    """Keep any local candidate shared when another TU or fallback needs one of its inline members."""
    if not external_needed or not plan.local:
        return plan
    kept: dict[str, str] = dict(plan.kept)
    forced: bool = False
    for name in plan.local:
        overlap: set[str] = set(plan.defined_members.get(name, ())) & external_needed.get(name, set())
        if overlap:
            kept[name] = f'member {", ".join(sorted(overlap))} needed by another translation unit'
            forced = True
    if not forced:
        return plan
    changed: bool = True
    while changed:
        changed = False
        for name in list(kept):
            for held_name in plan.contents.get(name, ()):
                if held_name not in kept:
                    kept[held_name] = f'contained in {name}, shared'
                    changed = True
            for named_name in plan.signatures.get(name, ()):
                if named_name not in kept:
                    kept[named_name] = f'shared method {name}::...'
                    changed = True
    all_candidates: set[str] = set(plan.local) | set(plan.kept.keys())
    local: list[str] = sorted(all_candidates - kept.keys())
    local_set: set[str] = set(local)
    decl_wraps: list[tuple[int, int, list[str]]] = [
        (b, e, names) for b, e, names in plan.decl_wraps
        if (set(names) & local_set) and not (set(names) - local_set)
    ]
    decl_externs: list[tuple[int, int, list[str]]] = [
        (b, e, names) for b, e, names in plan.decl_externs
        if set(names) & local_set
    ]
    return Plan(
        wraps=[(b, e) for b, e, _ in decl_wraps],
        externs=[(b, e) for b, e, _ in decl_externs],
        local=local,
        kept=dict(sorted(kept.items())),
        defined_members=plan.defined_members,
        needed_members=plan.needed_members,
        contents=plan.contents,
        signatures=plan.signatures,
        decl_wraps=decl_wraps,
        decl_externs=decl_externs,
    )


def scan_source_needed_members(text: str) -> dict[str, set[str]]:
    """Lightweight scan of a C++ source for file-scope record methods declared without a body and referenced."""
    from native_bitfield_overlay import collapse_braces, mask_source, matching_brace  # noqa: PLC0415
    masked, _ = mask_source(text)
    needed: dict[str, set[str]] = {}
    for match in FALLBACK_RECORD_HEAD.finditer(masked):
        name: str = match.group(1)
        open_idx: int = match.end() - 1
        close_idx: int = matching_brace(masked, open_idx)
        if close_idx < 0:
            continue
        flat: str = collapse_braces(masked[open_idx + 1:close_idx])
        for stmt in flat.split(';'):
            stmt = stmt.strip()
            if not stmt or '{' in stmt or '(*' in stmt or stmt.startswith(('typedef', 'friend', 'using')):
                continue
            method = FALLBACK_METHOD_DECL.search(stmt)
            if method is None:
                continue
            mname: str = method.group(1)
            if mname == name or mname == f'~{name}':
                continue
            if re.search(rf'\b{re.escape(name)}\s*::\s*{re.escape(mname)}\s*\(', masked):
                continue
            # Require at least one reference outside the declaration itself (or virtual method).
            is_virtual: bool = bool(re.search(r'\bvirtual\b', stmt))
            if is_virtual or len(re.findall(rf'\b{re.escape(mname)}\b', masked)) >= 2:
                needed.setdefault(name, set()).add(mname)
    return needed


def scan_fallback_needed_members(tree: Path | None) -> dict[str, set[str]]:
    """Collect undefined record members referenced by C++ fallbacks in public-base/fallbacks/selection.json."""
    selection_path: Path = FALLBACKS_DIR / 'selection.json'
    if not selection_path.is_file():
        return {}
    needed: dict[str, set[str]] = {}
    try:
        rows: list[dict[str, str]] = json.loads(selection_path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}
    for row in rows:
        rel_path: str = row.get('path', '')
        if not rel_path.endswith(('.cpp', '.cp')):
            continue
        origin: str = row.get('origin', '')
        source_path: Path | None = None
        if origin == 'local':
            source_path = FALLBACKS_DIR / 'sources' / rel_path
        elif origin.startswith('public:') and tree is not None:
            source_path = tree / rel_path
        if source_path is None or not source_path.is_file():
            continue
        text: str = source_path.read_text(encoding='utf-8', errors='replace')
        for record_name, members in scan_source_needed_members(text).items():
            needed.setdefault(record_name, set()).update(members)
    return needed


def apply_plan(text: bytes, plan: Plan) -> bytes:
    inserts: list[tuple[int, int, str]] = []
    for begin, end in plan.wraps:
        inserts += [(begin, 1, OPEN_LOCAL), (end, 0, CLOSE_LOCAL)]
    for begin, end in plan.externs:
        inserts += [(begin, 1, OPEN_C), (end, 0, CLOSE_C)]
    result: bytes = text
    for offset, _, insertion in sorted(inserts, key=lambda item: (item[0], item[1]), reverse=True):
        result = result[:offset] + insertion.encode('utf-8') + result[offset:]
    return result


# ---------------------------------------------------------------------------------------------------------------
# Running Clang, with a cache keyed on the file and every file it includes

def digest_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def parse_deps(text: str) -> list[str]:
    body: str = text.split(':', 1)[1] if ':' in text.split('\n', 1)[0][2:] or ': ' in text else text
    body = body.replace('\\\n', ' ')
    return [item.replace('\\ ', ' ') for item in re.split(r'(?<!\\)\s+', body) if item]


class ContentSource:
    """Current bytes of the files Clang reads: the native edits first, the disk otherwise."""

    def __init__(self, tree: Path, edits: dict[Path, str]) -> None:
        self.tree = tree
        self.edited: dict[str, bytes] = {(tree / p).resolve().as_posix().lower(): s.encode('utf-8')
                                         for p, s in edits.items()}
        self.memo: dict[str, str] = {}

    def digest(self, path: str) -> str:
        absolute: str = (self.tree / path).resolve().as_posix().lower()
        if absolute not in self.memo:
            data = self.edited.get(absolute)
            if data is None:
                try:
                    data = Path(absolute).read_bytes()
                except OSError:
                    data = b'<missing>'
            self.memo[absolute] = digest_bytes(data)
        return self.memo[absolute]


def clang_plan(clang: str, cwd: str, flags: list[str], source: str, main_text: bytes,
               deps_file: str | None) -> tuple[dict[str, Any] | None, list[str], str]:
    """Run Clang on one source and plan it (in a worker process: the JSON is large)."""
    command: list[str] = [clang, *flags, '-fsyntax-only', '-Wno-everything']
    if deps_file:
        command += ['-MD', '-MF', deps_file]
    command += ['-Xclang', '-ast-dump=json', source]
    process = subprocess.run(command, cwd=cwd, capture_output=True)
    if process.returncode != 0:
        return None, [], process.stderr.decode('utf-8', 'replace')[-2000:]
    tu: dict[str, Any] = json.loads(process.stdout)
    main: str = Path(source).as_posix() if not Path(source).is_absolute() else Path(source).name
    plan: Plan = plan_source(tu, main.removeprefix('./'), main_text)
    deps: list[str] = []
    if deps_file:
        deps = parse_deps(Path(deps_file).read_text(encoding='utf-8', errors='replace'))
        Path(deps_file).unlink(missing_ok=True)
    return plan.to_json(), deps, ''


@dataclass
class Job:
    source: str
    flags: list[str]
    text: bytes
    key: str  # cache entry name


def cache_entry(key: str) -> Path:
    return CACHE / f'{hashlib.sha1(key.encode()).hexdigest()}.json'


def flags_digest(clang: Path, stable_flags: list[str]) -> str:
    """The compiler, the flags and this planner: a change to any of them makes the cached plans stale."""
    return digest_bytes('\0'.join([str(clang), *stable_flags, digest_bytes(Path(__file__).read_bytes())]).encode())


def cached_plan(job: Job, clang: Path, content: ContentSource, stable_flags: list[str]) -> Plan | None:
    entry: Path = cache_entry(job.key)
    if not entry.is_file():
        return None
    try:
        cached = json.loads(entry.read_text(encoding='utf-8'))
        if cached['flags'] == flags_digest(clang, stable_flags) \
                and cached['main'] == digest_bytes(job.text) \
                and all(content.digest(path) == value for path, value in cached['deps'].items()):
            return Plan.from_json(cached['plan'])
    except (OSError, ValueError, KeyError):
        return None
    return None


def run_jobs(jobs: list[Job], clang: Path, cwd: Path, content: ContentSource | None,
             stable_flags: dict[str, list[str]], workers: int) -> dict[str, tuple[Plan | None, str]]:
    """Plans for the jobs: from the cache when neither the source nor any file it includes changed."""
    from concurrent.futures import ProcessPoolExecutor  # noqa: PLC0415
    results: dict[str, tuple[Plan | None, str]] = {}
    pending: list[Job] = []
    for job in jobs:
        plan = cached_plan(job, clang, content, stable_flags[job.source]) if content is not None else None
        if plan is not None:
            results[job.source] = (plan, '')
        else:
            pending.append(job)
    if not pending:
        return results
    CACHE.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(max_workers=workers) as pool:
        futures = {job.source: pool.submit(clang_plan, str(clang), str(cwd), job.flags, job.source, job.text,
                                           str(CACHE / f'{cache_entry(job.key).stem}.d') if content else None)
                   for job in pending}
        for job in pending:
            plan_json, deps, error = futures[job.source].result()
            if plan_json is None:
                results[job.source] = (None, error)
                continue
            plan = Plan.from_json(plan_json)
            results[job.source] = (plan, '')
            if content is not None:
                record = {'flags': flags_digest(clang, stable_flags[job.source]),
                          'main': digest_bytes(job.text),
                          'deps': {path: content.digest(path) for path in deps if path != job.source},
                          'plan': plan_json}
                cache_entry(job.key).write_text(json.dumps(record) + '\n', encoding='utf-8')
    return results


# ---------------------------------------------------------------------------------------------------------------
# The native source overlay

def materialise(tree: Path, edits: dict[Path, str], folder: Path) -> Path:
    """A VFS overlay of the current edits, for Clang to read the sources as the native compile will."""
    if folder.exists():
        shutil.rmtree(folder)
    roots: list[dict[str, str]] = []
    for relative, source in edits.items():
        patched: Path = folder / 'files' / relative
        patched.parent.mkdir(parents=True, exist_ok=True)
        patched.write_text(source, encoding='utf-8', newline='\n')
        roots.append({'type': 'file', 'name': (tree / relative).as_posix(), 'external-contents': patched.as_posix()})
    overlay: Path = folder / 'overlay.json'
    overlay.write_text(json.dumps({'version': 0, 'use-external-names': False, 'roots': roots}) + '\n',
                       encoding='utf-8')
    return overlay


def native_cpp_jobs(tree: Path) -> list[tuple[str, list[str]]]:
    """The C++ game sources of the native compile and their flags (native_compile_public.py, --all-sources)."""
    from native_compile_public import NATIVE_CPP_SOURCES, source_job, source_jobs  # noqa: PLC0415
    entries = json.loads((tree / 'compile_commands.json').read_text(encoding='utf-8'))
    jobs: list[tuple[str, list[str]]] = []
    for job in source_jobs(tree, entries, TARGET, True):
        if job.source in NATIVE_CPP_SOURCES:
            job = source_job(job.source, job.flags, 'c++')
        if job.language == 'c++' and job.source.startswith(GAME.as_posix() + '/'):
            jobs.append((job.source, job.flags))
    return jobs


CANDIDATE_TEXT: re.Pattern[bytes] = re.compile(rb'\b(?:struct|class|union)\b[^;()]*?\{')
REPORT: dict[str, dict[str, Any]] = {}  # last run of odr_edits: the plan of each source


def native_extra_flags(overlay: Path) -> list[str]:
    """The flags native_compile_public.py adds to every source in native-port mode."""
    from native_compile_public import PRELUDE  # noqa: PLC0415
    from native_port_overlay import MEMORY_RANGES  # noqa: PLC0415
    return ['-DFE10_NONMATCHING', '-include', str(PRELUDE), '-DTARGET_PC=1', '-ivfsoverlay', str(overlay),
            '-include', str(MEMORY_RANGES), '-I', str(MEMORY_RANGES.parent), '-DFE10_NATIVE_POINTER_SLOTS']


def odr_edits(
    tree: Path,
    edits: dict[Path, str],
    clang: Path | None = None,
    workers: int | None = None,
) -> None:
    """Put the file-local types of every C++ game source in an anonymous namespace (see the module docstring)."""
    clang_path: Path = clang if clang is not None else detect_clang()
    worker_count: int = workers if workers is not None else (os.cpu_count() or 4)
    sources: list[tuple[str, list[str]]] = native_cpp_jobs(tree)
    overlay: Path = materialise(tree, edits, CACHE / 'vfs')
    extra: list[str] = native_extra_flags(overlay)
    stable_extra: list[str] = ['<overlay>' if flag == str(overlay) else flag for flag in extra]
    content = ContentSource(tree, edits)
    jobs: list[Job] = []
    stable: dict[str, list[str]] = {}
    texts: dict[str, bytes] = {}
    for source, flags in sources:
        relative = Path(source)
        text: bytes = edits[relative].encode('utf-8') if relative in edits else (tree / relative).read_bytes()
        texts[source] = text
        if not CANDIDATE_TEXT.search(text):
            continue
        stable[source] = [*flags, *stable_extra, source]
        jobs.append(Job(source, [*flags, *extra], text, 'native:' + source))
    results = run_jobs(jobs, clang_path, tree, content, stable, worker_count)
    failures: list[str] = [f'{source}: {error}' for source, (plan, error) in results.items() if plan is None]
    if failures:
        raise SystemExit('native_odr_overlay: the AST of these sources could not be read:\n' + '\n'.join(failures))
    # Collect undefined members needed by any game C++ TU or fallback C++ source so inline providers stay shared.
    fallback_needed: dict[str, set[str]] = scan_fallback_needed_members(tree)
    needed_by_tu: dict[str, dict[str, set[str]]] = {}
    for source, (plan, _) in results.items():
        assert plan is not None
        if plan.needed_members:
            needed_by_tu[source] = {k: set(v) for k, v in plan.needed_members.items()}
    REPORT.clear()
    for source, (plan, _) in sorted(results.items()):
        assert plan is not None
        external_needed: dict[str, set[str]] = {k: set(v) for k, v in fallback_needed.items()}
        for other_source, other_needed in needed_by_tu.items():
            if other_source != source:
                for record_name, members in other_needed.items():
                    external_needed.setdefault(record_name, set()).update(members)
        final_plan: Plan = finalize_plan(plan, external_needed)
        REPORT[source] = final_plan.to_json()
        if final_plan.wraps or final_plan.externs:
            edits[Path(source)] = apply_plan(texts[source], final_plan).decode('utf-8')


def write_report(out: Path) -> dict[str, Any]:
    """The decisions of the last odr_edits run, per source and in total."""
    kept_reasons: dict[str, int] = {}
    for plan in REPORT.values():
        for reason in plan['kept'].values():
            key = re.sub(r'^(C\+\+ signature of|C\+\+ variable|static member|shared method|contained in) .*',
                         r'\1', re.sub(r' \(.*\)$', '', reason))
            kept_reasons[key] = kept_reasons.get(key, 0) + 1
    summary: dict[str, Any] = {
        'sources_analysed': len(REPORT),
        'sources_changed': sum(1 for p in REPORT.values() if p['wraps'] or p['externs']),
        'types_local': sum(len(p['local']) for p in REPORT.values()),
        'types_kept': sum(len(p['kept']) for p in REPORT.values()),
        'statements_wrapped': sum(len(p['wraps']) for p in REPORT.values()),
        'variables_extern_c': sum(len(p['externs']) for p in REPORT.values()),
        'kept_reasons': dict(sorted(kept_reasons.items(), key=lambda item: -item[1])),
    }
    out.mkdir(parents=True, exist_ok=True)
    (out / 'odr-overlay.json').write_text(json.dumps({'summary': summary, 'sources': REPORT}, indent=1,
                                                     ensure_ascii=False) + '\n', encoding='utf-8')
    return summary


# ---------------------------------------------------------------------------------------------------------------
# Fallback lots

def fallback_flags(command: list[str], source: Path) -> list[str] | None:
    """The flags of a fallback's compile command without the output and the source, or None for C."""
    language: str = command[command.index('-x') + 1] if '-x' in command else (
        'c++' if source.suffix == '.cpp' else 'c')
    if language != 'c++':
        return None
    flags: list[str] = []
    skip: bool = False
    for argument in command[1:]:
        if skip:
            skip = False
        elif argument == '-o':
            skip = True
        elif argument != '-c' and Path(argument) != source:
            flags.append(argument)
    return flags


def odr_fallback_source(
    command: list[str],
    source: Path,
    cwd: Path,
    needed_members: dict[str, set[str]] | None = None,
) -> str | None:
    """The fallback source with its file-local types made local, or None when it is C or nothing changes."""
    flags = fallback_flags(command, source)
    text: bytes = source.read_bytes()
    if flags is None or not CANDIDATE_TEXT.search(text):
        return None
    plan_json, _, error = clang_plan(command[0], str(cwd), flags, str(source), text, None)
    if plan_json is None:
        raise RuntimeError(f'{source}: the AST could not be read: {error}')
    plan = Plan.from_json(plan_json)
    if needed_members:
        plan = finalize_plan(plan, needed_members)
    return apply_plan(text, plan).decode('utf-8') if plan.wraps or plan.externs else None


def derive(lot: Path, out: Path, workers: int) -> None:
    """Copy a fallback lot and rebuild the objects of the C++ sources whose types the overlay makes local."""
    if out.exists():
        raise SystemExit(f'{out} exists')
    shutil.copytree(lot, out)
    old, new = str(lot), str(out)

    def moved(value: Any) -> Any:
        if isinstance(value, str):
            return value.replace(old, new)
        if isinstance(value, list):
            return [moved(v) for v in value]
        if isinstance(value, dict):
            return {k: moved(v) for k, v in value.items()}
        return value

    manifest_path: Path = out / 'manifest.json'
    manifest: list[dict[str, Any]] = moved(json.loads(manifest_path.read_text(encoding='utf-8')))
    commands_path: Path = out / 'compile_commands.json'
    commands: list[dict[str, Any]] = moved(json.loads(commands_path.read_text(encoding='utf-8')))
    directory: dict[str, str] = {c['file']: c['directory'] for c in commands}
    by_source: dict[str, list[dict[str, Any]]] = {}
    for entry in manifest:
        if entry.get('status') == 'ok' and entry.get('command'):
            by_source.setdefault(entry['source'], []).append(entry)
    jobs: list[Job] = []
    for source_text, entries in sorted(by_source.items()):
        source = Path(source_text)
        flags = fallback_flags(remap_moved_tool_paths(entries[0]['command']), source)
        text = source.read_bytes()
        if flags is not None and CANDIDATE_TEXT.search(text):
            jobs.append(Job(source_text, flags, text, ''))
    cwd: Path = Path(next(iter(directory.values()))) if directory else ROOT / '.local/retarget/rd-rev1'
    if any(Path(d) != cwd for d in directory.values()):
        raise SystemExit('derive: the lot compiles from several directories')
    clang: Path = Path(remap_moved_tool_paths(by_source[jobs[0].source][0]['command'])[0]) if jobs else detect_clang()
    results = run_jobs(jobs, clang, cwd, None, {}, workers)
    failures = [f'{s}: {e}' for s, (p, e) in results.items() if p is None]
    if failures:
        raise SystemExit('derive: the AST of these fallback sources could not be read:\n' + '\n'.join(failures))
    needed_by_source: dict[str, dict[str, set[str]]] = {}
    for source_text, (plan, _) in results.items():
        assert plan is not None
        if plan.needed_members:
            needed_by_source[source_text] = {k: set(v) for k, v in plan.needed_members.items()}
    final_plans: dict[str, Plan] = {}
    for source_text, (plan, _) in results.items():
        assert plan is not None
        external_needed: dict[str, set[str]] = {}
        for other_source, other_needed in needed_by_source.items():
            if other_source != source_text:
                for record_name, members in other_needed.items():
                    external_needed.setdefault(record_name, set()).update(members)
        final_plans[source_text] = finalize_plan(plan, external_needed)
    report: dict[str, Any] = {}

    def rebuild(source_text: str) -> tuple[str, str]:
        plan = final_plans[source_text]
        entries = by_source[source_text]
        source = Path(source_text)
        native: Path = out / 'src/odr' / source.relative_to(out / 'src')
        native.parent.mkdir(parents=True, exist_ok=True)
        native.write_bytes(apply_plan(source.read_bytes(), plan))
        command: list[str] = [str(native) if Path(a) == source else a
                              for a in remap_moved_tool_paths(entries[0]['command'])]
        process = subprocess.run(command, cwd=cwd, capture_output=True, text=True, encoding='utf-8',
                                 errors='replace')
        if process.returncode != 0:
            return source_text, process.stderr[-3000:]
        for entry in entries:
            entry['source'], entry['command'] = str(native), command
        for c in commands:
            if c['file'] == source_text:
                c['file'], c['arguments'] = str(native), command
        return source_text, ''

    changed: list[str] = [s for s, p in final_plans.items() if p.wraps or p.externs]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        built = list(pool.map(rebuild, changed))
    errors = [f'{s}: {e}' for s, e in built if e]
    for source_text, plan in sorted(final_plans.items()):
        report[source_text] = plan.to_json()
    manifest_path.write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    commands_path.write_text(json.dumps(commands, indent=2) + '\n', encoding='utf-8')
    (out / 'odr.json').write_text(json.dumps({'from': str(lot), 'rebuilt': changed, 'errors': errors,
                                             'sources': report}, indent=1, ensure_ascii=False) + '\n',
                                  encoding='utf-8')
    print(f'{len(changed)} objects rebuilt out of {len(jobs)} C++ sources analysed, {len(errors)} failures -> {out}')
    if errors:
        raise SystemExit('\n'.join(errors))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest='command', required=True)
    report_parser = commands.add_parser('report', help='run the native overlay and write the decisions')
    report_parser.add_argument('--tree', type=Path, default=ROOT / '.local/retarget/rd-rev1')
    report_parser.add_argument('--out', type=Path, required=True)
    plan_parser = commands.add_parser('plan', help='print one source of the tree with the overlay applied')
    plan_parser.add_argument('source')
    plan_parser.add_argument('--tree', type=Path, default=ROOT / '.local/retarget/rd-rev1')
    derive_parser = commands.add_parser('derive', help='derive a fallback lot with the overlay applied')
    derive_parser.add_argument('--from', dest='lot', type=Path, required=True)
    derive_parser.add_argument('--out', type=Path, required=True)
    derive_parser.add_argument('--jobs', type=int, default=os.cpu_count() or 4)
    arguments = parser.parse_args()
    if arguments.command == 'derive':
        derive(arguments.lot.resolve(), arguments.out.resolve(), arguments.jobs)
        return
    from native_port_overlay import native_pointer_sources  # noqa: PLC0415
    tree: Path = arguments.tree.resolve()
    edits: dict[Path, str] = native_pointer_sources(tree)
    if not REPORT:
        odr_edits(tree, edits)
    if arguments.command == 'report':
        print(json.dumps(write_report(arguments.out), indent=1, ensure_ascii=False))
        return
    print(json.dumps(REPORT.get(arguments.source), indent=1, ensure_ascii=False))
    sys.stdout.write(edits.get(Path(arguments.source), '(unchanged)\n'))


if __name__ == '__main__':
    main()


