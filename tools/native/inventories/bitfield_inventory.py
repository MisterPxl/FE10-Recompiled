"""Inventory the bit-field structures that the Windows x64 port compiles, with their accesses, from clang itself.

Why: CodeWarrior allocates bit-fields from the most significant bit of each storage unit, clang on x86-64 from the
least significant one, and the port's target (x86_64-w64-windows-gnu) also uses the Microsoft layout by default,
which changes the size of some structures (tools/native/checks/check_native_bitfields.py). Any bit-field read by name from bytes
that come from outside (disc, DOL, save, hardware) or that are also accessed as words sees different bits.

What is compiled, with the flags of the real build:
  - every unit of a native compilation (native_compile_public.py --native-port --emit-objects): game sources with
    the overlays and the prelude (the compilation's own native-overlay.json is reused), the audio SDK, nw4r and the
    SoundArchivePlayer approximation;
  - native-port/*.c|cpp as native_link_public.py compiles them, native-port/ax_mixer, and the Aurora bridge sources
    native-port/aurora/*.c with the flags of .local/aurora-bridge-win64/build.ninja;
  - the precompiled fallback batch named in tools/native/scripts/run_native_cycle.ps1 (its compile_commands.json).

How: each file is passed through `clang -fsyntax-only -Xclang -ast-dump=json`; the JSON gives the records, their
FieldDecl nodes (isBitfield), every MemberExpr that names a bit-field (function, line, read or write, root of the
base expression), the pointer casts to or from those records, the file-scope variables of those types and the
unions that also hold a non-bit-field member. Then one file per record is passed through
`-Xclang -fdump-record-layouts-complete`, once with the port's flags and once with -mno-ms-bitfields, to get the
size and to tell whether the Microsoft layout differs from the packed layout (the one CodeWarrior uses).

Finally each record is attached to a family (FAMILIES: one memory object, where its bytes come from, the proof of
numeric accesses) and the compiled sources are scanned for the lines that touch the same object as a number.

Outputs (under --out): records.tsv, accesses.tsv, casts.tsv, globals.tsv, union-accesses.tsv, failures.tsv,
families.tsv, numeric-lines.txt, layouts.txt, details.txt, summary.json. Nothing outside --out is written; no source
is modified.
"""

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import csv
from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import time
from typing import Any, Iterable

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import _paths  # noqa: E402,F401
from _paths import remap_moved_tool_paths  # noqa: E402

ROOT: Path = Path(__file__).resolve().parents[3]
CLANG: Path = ROOT / '.tools/llvm-mingw/llvm-mingw-20261117-ucrt-x86_64/bin/clang.exe'
TARGET: str = 'x86_64-w64-windows-gnu'
RECORD_KINDS: frozenset[str] = frozenset({'RecordDecl', 'CXXRecordDecl', 'ClassTemplateSpecializationDecl',
                                          'ClassTemplatePartialSpecializationDecl'})
FUNCTION_KINDS: frozenset[str] = frozenset({'FunctionDecl', 'CXXMethodDecl', 'CXXConstructorDecl',
                                            'CXXDestructorDecl', 'CXXConversionDecl'})
EXPLICIT_CASTS: frozenset[str] = frozenset({'CStyleCastExpr', 'CXXReinterpretCastExpr', 'CXXStaticCastExpr',
                                            'CXXFunctionalCastExpr', 'CXXConstCastExpr'})
KEPT_IMPLICIT_CASTS: frozenset[str] = frozenset({'BitCast', 'IntegralToPointer', 'PointerToIntegral'})
TRANSPARENT: frozenset[str] = frozenset({'ImplicitCastExpr', 'ParenExpr', 'MaterializeTemporaryExpr',
                                         'ExprWithCleanups', 'CXXBindTemporaryExpr', 'ConstantExpr'})
ANONYMOUS_AT: re.Pattern[str] = re.compile(r'\((?:unnamed|anonymous)(?: struct| union| class)? at (.+?):(\d+):(\d+)\)')
INTEGER_POINTEE: re.Pattern[str] = re.compile(
    r'^(?:const |volatile )*(?:unsigned |signed )?(?:char|short|int|long|long long|u8|s8|u16|s16|u32|s32|u64|s64|'
    r'vu8|vu16|vu32|uint8_t|uint16_t|uint32_t|int8_t|int16_t|int32_t|BOOL|bool|f32|f64|float|double)(?: const| volatile)*\s*\*')
LBL: re.Pattern[str] = re.compile(r'lbl_[0-9A-Fa-f]{8}')


# ---------------------------------------------------------------- jobs

@dataclass
class Task:
    label: str  # file as reported (tree-relative, native-port/..., fallback:...)
    group: str  # 'compilation', 'native-port', 'aurora-bridge', 'fallback'
    cwd: str
    command: list[str]  # complete clang command without the action flags (no -c/-o)


def compilation_tasks(compilation: Path) -> tuple[list[Task], dict[str, Any]]:
    """The units of a native compilation, rebuilt the way native_compile_public.py builds them."""
    from native_compile_public import source_job, source_jobs, unit_jobs, Job
    from native_audio_sdk_overlay import AUDIO_SDK_UNITS
    from native_nw4r_overlay import is_nw4r_unit, nw4r_include_flags
    from native_nw4r_sap_approximation import SAP_FLAGS_FROM, SAP_SOURCE

    summary: dict[str, Any] = json.loads((compilation / 'summary.json').read_text(encoding='utf-8'))
    run: dict[str, Any] = summary['runs'][0]
    if run['target'] != TARGET or not summary['native_port']:
        raise SystemExit(f'{compilation}: not a native x64 compilation')
    tree: Path = Path(summary['tree'])
    extra: list[str] = list(summary['extra_flags'])
    entries = json.loads((tree / 'compile_commands.json').read_text(encoding='utf-8'))
    jobs: list[Job] = source_jobs(tree, entries, TARGET, summary['all_sources'])
    library = {job.source: job for job in unit_jobs(tree, entries, TARGET)}
    jobs += [library[unit] for unit in AUDIO_SDK_UNITS if unit in library]
    nw4r_flags: list[str] = nw4r_include_flags(tree)
    jobs += [Job(job.source, job.language, [*job.flags, *nw4r_flags])
             for source, job in sorted(library.items()) if is_nw4r_unit(source)]
    jobs.append(source_job(SAP_SOURCE, [*library[SAP_FLAGS_FROM].flags, *nw4r_flags], 'c++'))
    cpp: set[str] = set(run.get('native_cpp_sources', []))
    jobs = [source_job(job.source, job.flags, 'c++') if job.source in cpp else job for job in jobs]

    compiled: set[str] = set()
    with (compilation / 'units.tsv').open(encoding='utf-8') as stream:
        for row in csv.DictReader(stream, delimiter='\t'):
            compiled.add(row['unit'])
    rebuilt: set[str] = {job.source for job in jobs}
    info: dict[str, Any] = {'compilation': str(compilation), 'tree': str(tree), 'extra_flags': extra,
                            'units_in_compilation': len(compiled), 'units_rebuilt': len(rebuilt),
                            'missing_from_rebuild': sorted(compiled - rebuilt),
                            'not_in_compilation': sorted(rebuilt - compiled),
                            'overlaid_sources': summary.get('overlaid_sources', [])}
    tasks: list[Task] = [Task(job.source, 'compilation', str(tree), [str(CLANG), *job.flags, *extra, job.source])
                         for job in jobs if job.source in compiled]
    return tasks, info


def native_port_tasks(compilation: Path) -> list[Task]:
    """native-port as native_link_public.py and native_ax_mixer.py compile it."""
    from native_ax_mixer import AX_MIXER, AX_MIXER_FLAGS
    from native_link_public import nw4r_native_flags
    summary: dict[str, Any] = json.loads((compilation / 'summary.json').read_text(encoding='utf-8'))
    tree: Path = Path(summary['tree'])
    tasks: list[Task] = []
    for source in sorted((ROOT / 'native-port').glob('*.c*')):
        if source.suffix not in ('.c', '.cpp'):
            continue
        label: str = f'native-port/{source.name}'
        if source.name == 'nw4r_sound_objects.cpp':
            tasks.append(Task(label, 'native-port', str(tree),
                              [str(CLANG), *nw4r_native_flags(compilation, tree), str(source)]))
            continue
        flags: list[str] = ['-DFE10_AURORA_GAME_ENTRY'] if source.name == 'windows_aurora.c' else []
        tasks.append(Task(label, 'native-port', str(ROOT), [str(CLANG), f'--target={TARGET}', *flags, str(source)]))
    for source in sorted(AX_MIXER.rglob('*.cpp')):
        tasks.append(Task(source.relative_to(ROOT).as_posix(), 'native-port', str(ROOT),
                          [str(CLANG), f'--target={TARGET}', *AX_MIXER_FLAGS, str(source)]))
    return tasks


def aurora_bridge_tasks(ninja: Path) -> list[Task]:
    """native-port/aurora/*.c with the DEFINES, FLAGS and INCLUDES of their build.ninja edges."""
    if not ninja.is_file():
        return []
    text: str = ninja.read_text(encoding='utf-8', errors='replace')
    tasks: list[Task] = []
    edge: re.Pattern[str] = re.compile(r'^build [^\n]*?: C_COMPILER__fe10_aurora\S* (\S*native-port/aurora/[^\s|]+\.c)'
                                       r'[^\n]*\n((?:  [^\n]*\n)+)', re.MULTILINE)
    for match in edge.finditer(text):
        source: str = match.group(1).replace('$:', ':')
        variables: dict[str, str] = {}
        for line in match.group(2).splitlines():
            name, _, value = line.strip().partition(' = ')
            variables[name] = value
        flags: list[str] = []
        for name in ('DEFINES', 'FLAGS', 'INCLUDES'):
            flags += shlex.split(variables.get(name, '').replace('\\"', '"'), posix=True)
        flags = [f for f in flags if not f.startswith('-O')]
        tasks.append(Task('native-port/aurora/' + Path(source).name, 'aurora-bridge', str(ninja.parent),
                          [str(CLANG), f'--target={TARGET}', *flags, source]))
    return tasks


def fallback_tasks(batch: Path) -> list[Task]:
    entries = json.loads((batch / 'compile_commands.json').read_text(encoding='utf-8'))
    tasks: list[Task] = []
    for entry in entries:
        arguments: list[str] = remap_moved_tool_paths(list(entry['arguments']))
        kept: list[str] = []
        skip: bool = False
        for argument in arguments:
            if skip:
                skip = False
                continue
            if argument == '-o':
                skip = True
                continue
            if argument == '-c':
                continue
            kept.append(argument)
        source: str = str(entry['file'])
        tasks.append(Task('fallback:' + label_for_fallback(source, batch), 'fallback', str(entry['directory']), kept))
    return tasks


def label_for_fallback(source: str, batch: Path) -> str:
    path: str = source.replace('\\', '/')
    marker: str = '/src/public/'
    if marker in path:
        return path.split(marker, 1)[1]
    marker = '/src/'
    return path.split(marker, 1)[1] if marker in path else Path(path).name


def fallback_batch_from_cycle(cycle: Path) -> Path:
    match = re.search(r'--fallbacks\s+(\S+)', cycle.read_text(encoding='utf-8'))
    if match is None:
        raise SystemExit(f'no --fallbacks in {cycle}')
    return (ROOT / match.group(1)).resolve()


# ---------------------------------------------------------------- AST pass (worker)

class Paths:
    def __init__(self, cwd: str, tree: str) -> None:
        self.cwd: str = cwd
        self.tree: str = os.path.normcase(os.path.normpath(tree))
        self.root: str = os.path.normcase(str(ROOT))
        self.cache: dict[str, str] = {}

    def norm(self, path: str) -> str:
        if path in self.cache:
            return self.cache[path]
        result: str = path
        if path and not path.startswith('<'):
            full: str = os.path.normpath(os.path.join(self.cwd, path))
            low: str = os.path.normcase(full)
            if low.startswith(self.tree + os.sep):
                result = full[len(self.tree) + 1:].replace('\\', '/')
            elif low.startswith(self.root + os.sep):
                result = full[len(self.root) + 1:].replace('\\', '/')
                if '/native-fallbacks/' in '/' + result and '/src/public/' in result:
                    result = 'fallback:' + result.split('/src/public/', 1)[1]
            else:
                result = full.replace('\\', '/')
        self.cache[path] = result
        return result


class Locator:
    """Follows the incremental locations of clang's JSON dump (file and line are only written when they change)."""

    def __init__(self) -> None:
        self.file: str = ''
        self.line: int = 0
        self.col: int = 0

    def bare(self, loc: dict[str, Any]) -> None:
        if 'file' in loc:
            self.file = loc['file']
        if 'line' in loc:
            self.line = loc['line']
        if 'col' in loc:
            self.col = loc['col']

    def location(self, loc: dict[str, Any]) -> tuple[str, int, int]:
        if not loc:
            return self.file, self.line, self.col
        if 'spellingLoc' in loc or 'expansionLoc' in loc:
            for key in loc:
                if key in ('spellingLoc', 'expansionLoc'):
                    self.bare(loc[key])
        else:
            self.bare(loc)
        return self.file, self.line, self.col


def qual_type(node: dict[str, Any]) -> str:
    t: dict[str, Any] = node.get('type') or {}
    return t.get('qualType', '')


def desugared_type(node: dict[str, Any]) -> str:
    t: dict[str, Any] = node.get('type') or {}
    return t.get('desugaredQualType', t.get('qualType', ''))


def find_record_reference(node: dict[str, Any]) -> str | None:
    stack: list[Any] = [node]
    while stack:
        item = stack.pop()
        if isinstance(item, dict):
            decl = item.get('decl')
            if isinstance(decl, dict) and decl.get('kind') in RECORD_KINDS:
                return decl.get('id')
            stack.extend(item.get('inner', []))
    return None


def callee_name(node: dict[str, Any]) -> str:
    stack: list[dict[str, Any]] = [node]
    while stack:
        item = stack.pop(0)
        if item.get('kind') in ('DeclRefExpr', 'MemberExpr'):
            ref = item.get('referencedDecl') or {}
            return ref.get('name') or item.get('name') or '?'
        stack.extend(item.get('inner', [])[:1])
    return '?'


class Analyser:
    def __init__(self, paths: Paths) -> None:
        self.paths: Paths = paths
        self.locator: Locator = Locator()
        self.records: dict[str, dict[str, Any]] = {}
        self.field_owner: dict[str, str] = {}
        self.fields: dict[str, dict[str, Any]] = {}
        self.bitfield_ids: set[str] = set()
        self.union_field_ids: set[str] = set()
        self.typedef_names: dict[str, str] = {}
        self.global_vars: set[str] = set()
        self.accesses: list[dict[str, Any]] = []
        self.union_accesses: list[dict[str, Any]] = []
        self.casts: list[dict[str, Any]] = []
        self.variables: list[dict[str, Any]] = []

    # Base of a member access: where the object comes from.
    def base_root(self, expr: dict[str, Any]) -> str:
        path: list[str] = []
        node: dict[str, Any] = expr
        for _ in range(200):
            kind: str = node.get('kind', '')
            inner: list[dict[str, Any]] = node.get('inner', [])
            if kind in TRANSPARENT and inner:
                node = inner[0]
            elif kind in EXPLICIT_CASTS and inner:
                return f'cast[{qual_type(inner[-1])}]<-' + self.base_root(inner[-1])
            elif kind == 'MemberExpr' and inner:
                path.append(node.get('name', ''))
                node = inner[0]
            elif kind == 'ArraySubscriptExpr' and inner:
                node = inner[0]
            elif kind == 'UnaryOperator' and node.get('opcode') in ('*', '&') and inner:
                node = inner[0]
            elif kind == 'BinaryOperator' and node.get('opcode') in ('+', '-') and inner:
                node = inner[0]
            elif kind == 'DeclRefExpr':
                ref: dict[str, Any] = node.get('referencedDecl') or {}
                name: str = ref.get('name', '?')
                if ref.get('kind') == 'ParmVarDecl':
                    root = f'param:{name}'
                elif ref.get('id') in self.global_vars:
                    root = f'global:{name}'
                else:
                    root = f'local:{name}'
                return root + ''.join('.' + p for p in reversed(path) if p)
            elif kind == 'CXXThisExpr':
                return 'this' + ''.join('.' + p for p in reversed(path) if p)
            elif kind in ('CallExpr', 'CXXMemberCallExpr', 'CXXOperatorCallExpr'):
                return f'call:{callee_name(inner[0]) if inner else "?"}'
            else:
                return f'expr:{kind}'
        return 'expr:deep'

    def run(self, top: dict[str, Any]) -> None:
        # Explicit stack: (node, function, record id, scope, mode). Children are pushed in reverse so that the nodes
        # are visited in the dump's order, which the incremental locations require.
        stack: list[tuple[dict[str, Any], str | None, str | None, tuple[str, ...], str]] = [(top, None, None, (), 'read')]
        while stack:
            node, function, record, scope, mode = stack.pop()
            kind: str = node.get('kind', '')
            file, line, col = self.locator.file, self.locator.line, self.locator.col
            if 'loc' in node:
                file, line, col = self.locator.location(node['loc'])
            if 'range' in node:
                rng: dict[str, Any] = node['range']
                begin = self.locator.location(rng.get('begin', {}))
                if 'loc' not in node:
                    file, line, col = begin
                self.locator.location(rng.get('end', {}))
            children: list[dict[str, Any]] = []
            for key, value in node.items():
                if key in ('inner', 'array_filler') and isinstance(value, list):
                    children.extend(v for v in value if isinstance(v, dict))
            child_function, child_record, child_scope = function, record, scope
            child_modes: list[str] | None = None

            if kind in RECORD_KINDS and not node.get('isImplicit'):
                rid: str = node['id']
                name: str = node.get('name', '')
                self.records[rid] = {
                    'id': rid, 'kind': kind, 'tag': node.get('tagUsed', 'struct'), 'name': name,
                    'complete': bool(node.get('completeDefinition')), 'file': self.paths.norm(file), 'line': line,
                    'col': col, 'scope': scope, 'parent': record, 'fields': [], 'nested': []}
                if record is not None and record in self.records:
                    self.records[record]['nested'].append(rid)
                child_record = rid
                child_scope = scope + (name or f'(unnamed {node.get("tagUsed", "struct")})',)
            elif kind == 'NamespaceDecl':
                child_scope = scope + (node.get('name', '(anonymous namespace)'),)
            elif kind == 'FieldDecl' and record is not None and record in self.records:
                fid: str = node['id']
                width: int | None = None
                if node.get('isBitfield'):
                    for child in node.get('inner', []):
                        if 'value' in child:
                            try:
                                width = int(child['value'])
                            except ValueError:
                                width = None
                            break
                    self.bitfield_ids.add(fid)
                info: dict[str, Any] = {'id': fid, 'name': node.get('name', ''), 'type': qual_type(node),
                                        'desugared': desugared_type(node), 'bitfield': bool(node.get('isBitfield')),
                                        'width': width, 'implicit': bool(node.get('isImplicit'))}
                self.records[record]['fields'].append(info)
                self.fields[fid] = info
                self.field_owner[fid] = record
                if self.records[record]['tag'] == 'union':
                    self.union_field_ids.add(fid)
                children = []  # the width expression and default initialisers are not code
            elif kind == 'TypedefDecl' or kind == 'TypeAliasDecl':
                target: str | None = find_record_reference(node)
                if target is not None:
                    self.typedef_names.setdefault(target, node.get('name', ''))
                children = []
            elif kind in FUNCTION_KINDS:
                if node.get('isImplicit'):
                    children = []
                elif any(c.get('kind') == 'CompoundStmt' for c in children):
                    child_function = node.get('mangledName') or node.get('name', '?')
            elif kind == 'VarDecl':
                is_global: bool = function is None or node.get('storageClass') in ('static', 'extern')
                if is_global:
                    self.global_vars.add(node['id'])
                    if function is None and record is None:
                        self.variables.append({'name': node.get('name', ''), 'type': qual_type(node),
                                               'desugared': desugared_type(node),
                                               'storage': node.get('storageClass', ''), 'init': 'init' in node,
                                               'file': self.paths.norm(file), 'line': line})
            elif kind == 'MemberExpr':
                ref: str | None = node.get('referencedMemberDecl')
                if ref in self.bitfield_ids or ref in self.union_field_ids:
                    entry: dict[str, Any] = {'field': ref, 'function': function, 'file': self.paths.norm(file),
                                             'line': line, 'col': col, 'mode': mode,
                                             'base': self.base_root(children[0]) if children else '?'}
                    (self.accesses if ref in self.bitfield_ids else self.union_accesses).append(entry)
                child_modes = ['base'] * len(children)
            elif kind == 'BinaryOperator':
                opcode: str = node.get('opcode', '')
                if opcode == '=':
                    child_modes = ['write', 'read']
            elif kind == 'CompoundAssignOperator':
                child_modes = ['readwrite', 'read']
            elif kind == 'UnaryOperator':
                if node.get('opcode') in ('++', '--'):
                    child_modes = ['readwrite']
                elif node.get('opcode') == '&':
                    child_modes = ['address']
            if kind in EXPLICIT_CASTS or (kind == 'ImplicitCastExpr' and node.get('castKind') in KEPT_IMPLICIT_CASTS):
                if children:
                    to_type: str = qual_type(node)
                    from_type: str = qual_type(children[-1])
                    if '*' in to_type or '*' in from_type:
                        self.casts.append({'kind': kind, 'castKind': node.get('castKind', ''), 'to': to_type,
                                           'to_desugared': desugared_type(node), 'from': from_type,
                                           'from_desugared': desugared_type(children[-1]),
                                           'function': function, 'file': self.paths.norm(file), 'line': line,
                                           'col': col})
            if kind in ('ParenExpr',) or (kind == 'ImplicitCastExpr' and node.get('castKind') == 'NoOp'):
                child_modes = [mode] * len(children)
            elif kind == 'ImplicitCastExpr' and node.get('castKind') == 'LValueToRValue':
                child_modes = ['read'] * len(children)
            modes: list[str] = child_modes or ['read'] * len(children)
            for child, child_mode in reversed(list(zip(children, modes))):
                stack.append((child, child_function, child_record, child_scope, child_mode))

    # ---- end of translation unit: names, closures and filtering

    def finish(self) -> dict[str, Any]:
        complete: dict[str, dict[str, Any]] = {rid: r for rid, r in self.records.items() if r['complete']}
        by_name: dict[str, list[str]] = defaultdict(list)
        by_location: dict[tuple[int, int, str], str] = {}
        for rid, record in complete.items():
            if record['name']:
                by_name[record['name']].append(rid)
            by_location[(record['line'], record['col'], os.path.basename(record['file']))] = rid
            alias: str | None = self.typedef_names.get(rid)
            if alias:
                by_name[alias].append(rid)
        # typedefs to an incomplete declaration of a record that is defined later
        for rid, alias in self.typedef_names.items():
            if rid not in complete and rid in self.records:
                name = self.records[rid]['name']
                if name and name in by_name:
                    by_name[alias].extend(r for r in by_name[name] if r not in by_name[alias])

        def targets(type_text: str) -> list[str]:
            if not type_text:
                return []
            anonymous = ANONYMOUS_AT.search(type_text)
            if anonymous is not None:
                key = (int(anonymous.group(2)), int(anonymous.group(3)), os.path.basename(anonymous.group(1)))
                return [by_location[key]] if key in by_location else []
            text: str = re.sub(r'\[[^\]]*\]', ' ', type_text)
            text = re.sub(r'\b(const|volatile|struct|union|class|enum)\b', ' ', text)
            text = text.replace('*', ' ').replace('&', ' ').strip()
            if not text or ' ' in text.strip() or '(' in text:
                return []
            last: str = text.split('::')[-1].strip()
            return list(by_name.get(last, []))

        def record_targets(field: dict[str, Any]) -> list[str]:
            return targets(field['type']) or targets(field['desugared'])

        own: set[str] = {rid for rid, r in complete.items() if any(f['bitfield'] for f in r['fields'])}
        contains: dict[str, set[str]] = {rid: set() for rid in complete}
        for rid, record in complete.items():
            for field in record['fields']:
                # Only members held by value (or arrays of them): a pointer member does not hold the bits.
                if not field['bitfield'] and '*' not in field['desugared'] and '*' not in field['type']:
                    contains[rid].update(t for t in record_targets(field) if t != rid)
        holding: set[str] = set(own)
        changed: bool = True
        while changed:
            changed = False
            for rid, inner in contains.items():
                if rid not in holding and inner & holding:
                    holding.add(rid)
                    changed = True

        def display(rid: str) -> str:
            record = self.records[rid]
            if record['name']:
                return '::'.join(p for p in (*record['scope'], record['name']))
            alias = self.typedef_names.get(rid)
            if alias:
                return alias
            parent = record['parent']
            return f"(anonymous in {display(parent)})" if parent in self.records else '(anonymous)'

        def key(rid: str) -> str:
            record = self.records[rid]
            return f"{display(rid)}@{record['file']}:{record['line']}:{record['col']}"

        out_records: list[dict[str, Any]] = []
        union_alias: dict[str, list[str]] = {}
        for rid in sorted(holding):
            record = complete[rid]
            raw_members: list[str] = []
            alias_members: list[str] = []
            if record['tag'] == 'union':
                for field in record['fields']:
                    inner = [t for t in record_targets(field) if t in holding]
                    if field['bitfield'] or inner:
                        alias_members.append(field['name'] or '(anonymous)')
                    else:
                        raw_members.append(field['name'])
                if alias_members and raw_members:
                    union_alias[rid] = raw_members
            out_records.append({
                'key': key(rid), 'display': display(rid), 'tag': record['tag'], 'file': record['file'],
                'line': record['line'], 'col': record['col'], 'name': record['name'],
                'scope': list(record['scope']), 'own_bitfields': rid in own,
                'fields': [[f['name'], f['type'], f['width'] if f['bitfield'] else None] for f in record['fields']],
                'contains': sorted(key(t) for t in contains[rid] if t in holding),
                'parent': key(record['parent']) if record['parent'] in complete else None,
                'union_raw_members': raw_members if rid in union_alias else [],
            })

        def field_key(fid: str) -> tuple[str, str] | None:
            owner = self.field_owner.get(fid)
            if owner is None or owner not in complete:
                return None
            return key(owner), self.fields[fid]['name']

        accesses: list[dict[str, Any]] = []
        for access in self.accesses:
            resolved = field_key(access['field'])
            if resolved is not None:
                accesses.append({**access, 'record': resolved[0], 'field': resolved[1]})
        union_accesses: list[dict[str, Any]] = []
        for access in self.union_accesses:
            owner = self.field_owner.get(access['field'])
            if owner in union_alias and self.fields[access['field']]['name'] in union_alias[owner]:
                union_accesses.append({**access, 'record': key(owner), 'field': self.fields[access['field']]['name']})
        casts: list[dict[str, Any]] = []
        for cast in self.casts:
            to_records = [t for t in (targets(cast['to']) or targets(cast['to_desugared'])) if t in holding]
            from_records = [t for t in (targets(cast['from']) or targets(cast['from_desugared'])) if t in holding]
            if set(to_records) == set(from_records):
                continue
            for rid in to_records:
                casts.append({**cast, 'record': key(rid), 'direction': 'to'})
            for rid in from_records:
                casts.append({**cast, 'record': key(rid), 'direction': 'from'})
        variables: list[dict[str, Any]] = []
        for variable in self.variables:
            if '*' in variable['desugared'] or '*' in variable['type']:
                continue
            found = [t for t in (targets(variable['type']) or targets(variable['desugared'])) if t in holding]
            for rid in found:
                variables.append({**variable, 'record': key(rid)})
        return {'records': out_records, 'accesses': accesses, 'union_accesses': union_accesses, 'casts': casts,
                'globals': variables}


def analyse_task(task: Task, tree: str) -> dict[str, Any]:
    started: float = time.perf_counter()
    command: list[str] = [*task.command[:-1], '-fsyntax-only', '-Wno-everything', '-Xclang', '-ast-dump=json',
                          task.command[-1]]
    process = subprocess.run(command, cwd=task.cwd, capture_output=True)
    result: dict[str, Any] = {'label': task.label, 'group': task.group, 'exit': process.returncode,
                              'error': '', 'stderr': process.stderr.decode('utf-8', 'replace')[-2000:]}
    try:
        top = json.loads(process.stdout.decode('utf-8', 'replace'))
        analyser = Analyser(Paths(task.cwd, tree))
        analyser.run(top)
        result.update(analyser.finish())
    except Exception as error:  # noqa: BLE001 - reported per file
        result['error'] = f'{type(error).__name__}: {error}'
    result['seconds'] = round(time.perf_counter() - started, 2)
    result['ast_bytes'] = len(process.stdout)
    return result


# ---------------------------------------------------------------- layout pass (worker)

def layout_blocks(command: list[str], cwd: str, extra: list[str]) -> list[tuple[str, int | None, str]]:
    full: list[str] = [*command[:-1], *extra, '-fsyntax-only', '-Wno-everything', '-Xclang',
                       '-fdump-record-layouts-complete', command[-1]]
    output: str = subprocess.run(full, cwd=cwd, capture_output=True).stdout.decode('utf-8', 'replace')
    blocks: list[tuple[str, int | None, str]] = []
    for chunk in output.split('*** Dumping AST Record Layout')[1:]:
        lines: list[str] = [line for line in chunk.strip('\n').splitlines() if line.strip()]
        if not lines:
            continue
        header: str = lines[0].split('|', 1)[1].strip() if '|' in lines[0] else lines[0].strip()
        size_match = re.search(r'\[sizeof=(\d+)', chunk)
        blocks.append((header, int(size_match.group(1)) if size_match else None, '\n'.join(lines)))
    return blocks


def match_block(record: dict[str, Any], blocks: list[tuple[str, int | None, str]]) -> tuple[str, int | None, str] | None:
    if not record['name']:
        for block in blocks:
            found = ANONYMOUS_AT.search(block[0].split('::')[-1])
            if found and int(found.group(2)) == record['line'] and int(found.group(3)) == record['col'] \
                    and os.path.basename(found.group(1)) == os.path.basename(record['file']):
                return block
        return None
    qualified: str = '::'.join([*record['scope'], record['name']])
    candidates = [b for b in blocks if b[0].split(' ', 1)[-1].split('::')[-1] == record['name']]
    for block in candidates:
        if block[0].split(' ', 1)[-1] == qualified:
            return block
    return candidates[0] if candidates else None


def layout_task(task: Task, records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    default = layout_blocks(task.command, task.cwd, [])
    packed = layout_blocks(task.command, task.cwd, ['-mno-ms-bitfields'])
    results: list[dict[str, Any]] = []
    for record in records:
        a = match_block(record, default)
        b = match_block(record, packed)
        results.append({'key': record['key'], 'found': a is not None and b is not None,
                        'size_port': a[1] if a else None, 'size_packed': b[1] if b else None,
                        'ms_differs': (a[2] != b[2]) if a and b else None,
                        'layout_port': a[2] if a else '', 'layout_packed': b[2] if b else ''})
    return results


# ---------------------------------------------------------------- aggregation and classification

def zone(path: str) -> str:
    if path.startswith('fallback:') or '/native-fallbacks/' in path:
        return 'fallback batch'
    if path.startswith('src/game/'):
        return 'game (src/game)'
    if path.startswith(('src/', 'include/')):
        return 'game (headers)'
    if '/nw4r/' in path:
        return 'nw4r'
    if '/revolution/' in path or '/RVL_SDK/' in path or '/dolphin/' in path:
        return 'SDK Revolution'
    if path.startswith('lib/'):
        return 'other library'
    if path.startswith('native-port/aurora') or 'references/aurora' in path or 'aurora-win64' in path:
        return 'Aurora bridge and Aurora'
    if path.startswith('native-port/'):
        return 'native-port'
    if path.startswith('tools/'):
        return 'preamble and tools'
    if path.startswith('.tools/') or 'llvm-mingw' in path:
        return 'system headers'
    return 'other'


HARDWARE_PATH: re.Pattern[str] = re.compile(r'/revolution/(GX|VI|PI|EXI|SI|DSP|AI|OS/OSHardware|IPC)/|/gx/|GXRegs|'
                                            r'hw_regs|/dolphin/(gx|vi)/', re.IGNORECASE)


@dataclass(frozen=True)
class Family:
    """One memory object seen through several bit-field declarations, with where its bytes come from.

    A record joins the family when `records` matches 'display@file' or when one of its field accesses has a base
    matching `base`; the other records with the same name and fields follow. `numeric` counts the source lines that
    touch the same bytes as numbers: `anchor` names the object, `operation` is a mask or a shift.
    """
    name: str
    origin: str
    evidence: str
    remedy: str
    records: str = ''
    base: str = ''
    anchor: str = ''
    operation: str = r'>>\s*\d+|&\s*~?\(?\s*0x[0-9A-Fa-f]+|\|=?\s*0x[0-9A-Fa-f]+|&\s*[1-9]\b'
    files: str = ''


FAMILIES: tuple[Family, ...] = (
    Family('options', 'native memory; saved by fn_8010940C as two numeric u32 values',
           'fn_80043078.cpp:194 lit fn_80060728(t)[1] >> 28 & 3 ; fn_80042C84.cpp:51 lit *fn_80060728() >> 14 & 1',
           'B (u32, no swap); the numeric conversion of the save is then correct',
           records=r'^(COpt|SaveHdr|GameCfg|Mode2?)@|^Opt@src/game/rP_80105B04/|^LFlags@',
           base=r'fn_80060728', anchor=r'fn_80060728\('),
    Family('items-and-skills', 'native memory (unit array, .bss); saved as a numeric u16 '
           '(fn_80111D68, fn_801116B8, masque 0x20)',
           'fn_80111D68.c:29 saves the u16 at +4 (uses, flags) as a number and the save layer '
           'tests "forged" with the 0x20 mask, while fn_801116B8.cpp:124 reads the field f20; '
           'fields named after the console masks (f80...f01)',
           'B (u8, reversal only: also exact for external bytes)',
           records=r'^(Inv|Item|ItemSlot|Slot|CS|CSlot|FSlot|NSlot|UnitItem|SlotEnt|It|IF|UnitH|UU|Bf|SkillEntry|'
                   r'SkillSlot|FE10Obj80112324|rd_fn_80042C84::Slot)@|^SF@(fallback:)?src/game/rH_80112B48/',
           anchor=r'M2C_FIELD\([^;]*u8 \*,\s*(5|0xD)\)|M2C_FIELD\(\w+,\s*u16 \*,\s*4\)\)',
           operation=r'[&|]|\)\);'),
    Family('unit-halfwords', 'native memory (units); saved by the u16 primitives '
           '(fn_801093EC/FC, s2D4 by fn_80111210/20)',
           'fn_8002FA8C.c:127 reads (q->x110 >> 1) & 7; fn_8002F220.cpp:112 reads u->x110 & 1',
           'B (u16, no swap); the existing numeric conversion is correct after B',
           records=r'^\(anonymous in \(anonymous in Unit\)\)@|^(Hp|rd_fn_80042C84::Hp|Bf110|BitUnit|UB2|UBits|UFl|'
                   r'UStat|SkB|Hist)@',
           anchor=r'(->|\.)\s*(x110|x112|status110|skills110|s2D4\w*)\b'),
    Family('map-unit-flags', 'native memory (MapUnit)', 'fn_800F3360.c:819 tests m->flags & 0x22U; '
           'fn_800F3360.c:677 does m->flags |= 0x3C0', 'B (u16, no swap)',
           records=r'^MUFlagBits@', anchor=r'\bm\w*\s*->\s*flags\b', files=r'rE_800E5DE4|auto/80(0F|10)'),
    Family('sso-strings', 'native memory (short-buffer strings)',
           'fn_801D5914.cpp:85 (WIDS) tests bit 31 of the word at 0x40 and reads the short buffer at +1',
           'B (u32/u8); -mno-ms-bitfields or gcc_struct for WStr',
           records=r'^(\(anonymous in \(anonymous in (MslString|Str)\)\)|SsoStr|SsoString|SsoSmall|WStr|NmS)@',
           anchor=r'(u32\s*,\s*0x[0-9A-Fa-f]+\)|\(\s*u32\s*\*\s*\)\s*\w+\)?)\s*>>\s*31'),
    Family('model-nodes', 'native memory (scene nodes); origin of the 0xEC word to be checked',
           'fn_801CD478.cpp:93 reads nd2->xEC >> 20 (field idx:12 elsewhere)', 'B (u32, no swap)',
           records=r'^(GNode|GNd|NNode|FE10Node3B7EC)@', anchor=r'(->|\.)\s*xEC\b'),
    Family('global-state', 'native memory (.bss/.sbss)',
           'fn_8002FA8C.c:95 tests lbl_804CB700 & 0x10000 (RunBits elsewhere)', 'B (u32, no swap)',
           records=r'^(RunBits|BattleState|SysFlags|ModeFlags|Blk|BfA|BfB|GSF)@', anchor=r'lbl_804CB700'),
    Family('save-in-place', 'save file bytes built in place (fn_80106190)',
           'fn_80106190.cpp:95 writes pad67 = 1 in the header at 0x6000 (magic 0x4645384A)',
           'B is enough (u8 unit); also check magic/ver written as native u32',
           records=r'^SFile@'),
    Family('origin-to-check', 'pointer received from elsewhere (model, sheet, archive): disk possible',
           'ModelHdr = MapUnit->model (fn_800F3360.c:1040); B8 = ChK->m7c; FB comes from a volatile u32*',
           'to settle by provenance; C if the bytes come from the disk in big-endian',
           records=r'^(ModelHdr|B8|FB|SB|BF2?)@'),
    Family('options-procs', 'native memory (procs of the rK options menu)',
           'thirteen flHi/flLo views, no per-field read: only the fl word is used', 'nothing',
           records=r'^\(anonymous in \(anonymous in OptProc\)\)@'),
    Family('sdk-heap', 'native memory (SDK MEM heap)', 'MEM headers: attribute per field',
           'B possible, no external bytes', records=r'^\(anonymous in \(anonymous in MEMi'),
)


def assign_families(rows: list[dict[str, Any]], access_by_record: dict[str, list[dict[str, Any]]]) -> dict[str, str]:
    """Family name of each own-bit-field record ('' when no rule applies); the first matching family wins."""
    assigned: dict[str, str] = {}
    by_shape: dict[tuple[str, str], str] = {}
    for family in FAMILIES:
        for row in rows:
            if row['key'] in assigned or row['category'] in ('container', 'host-system'):
                continue
            named: bool = bool(family.records) and re.search(family.records, row['key']) is not None
            reached: bool = bool(family.base) and any(re.search(family.base, a['base'])
                                                         for a in access_by_record.get(row['key'], []))
            if named or reached:
                assigned[row['key']] = family.name
                by_shape.setdefault((row['display'], row['shape']), family.name)
    for row in rows:
        if row['key'] not in assigned and (row['display'], row['shape']) in by_shape:
            assigned[row['key']] = by_shape[(row['display'], row['shape'])]
    return assigned


def numeric_lines(tasks: list['Task']) -> dict[str, list[str]]:
    """Per family, the source lines of the compiled files that touch its object as a number."""
    found: dict[str, list[str]] = defaultdict(list)
    seen: set[Path] = set()
    for task in tasks:
        source: Path = Path(task.cwd) / task.command[-1]
        if source in seen or not source.is_file():
            continue
        seen.add(source)
        text: str = source.read_text(encoding='utf-8', errors='replace')
        label: str = task.label
        for family in FAMILIES:
            if not family.anchor or (family.files and not re.search(family.files, label)):
                continue
            anchor: re.Pattern[str] = re.compile(family.anchor)
            operation: re.Pattern[str] = re.compile(family.operation)
            for number, line in enumerate(text.splitlines(), 1):
                if anchor.search(line) and operation.search(line):
                    found[family.name].append(f'{label}:{number}: {line.strip()[:160]}')
    return found


class Coverage:
    """Whether a record's declaration was rewritten by tools/native/overlays/native_bitfield_overlay.py.

    The rewritten text of a record holds the guard `#if TARGET_PC` (the original stays in the `#else`), and the
    locations clang reports for it are lines of the text it compiled: the overlay copy of a tree file
    (`<compilation>/native-overlay/<path>`) or the source of the fallback lot.  A record is covered when its body
    holds the guard; a record of a file that the overlay did not touch (a header of the workshop, a fallback compiled
    without the overlay, a record the overlay refused) is not."""

    GUARD: str = '#if TARGET_PC'

    def __init__(self, compilation: Path, lot: Path) -> None:
        self.overlay: Path = compilation / 'native-overlay'
        self.lot_sources: dict[str, list[Path]] = defaultdict(list)
        for path in (lot / 'src').rglob('*'):
            if path.is_file():
                self.lot_sources[path.name].append(path)
        self.texts: dict[Path, str] = {}

    def text(self, path: Path) -> str:
        if path not in self.texts:
            self.texts[path] = path.read_text(encoding='utf-8', errors='replace')
        return self.texts[path]

    def candidates(self, label: str) -> list[Path]:
        if label.startswith('fallback:'):
            name: str = label.split(':', 1)[1]
            found: list[Path] = self.lot_sources.get(Path(name).name, [])
            # a native copy of a fallback source wins over the one it was made from
            return sorted(found, key=lambda p: 'native' not in p.parts)[:1]
        path: Path = self.overlay / label
        if path.is_file():
            return [path]
        # a file of a fallback lot (label relative to the repository)
        lot_file: Path = ROOT / label
        return [lot_file] if lot_file.is_file() else []

    def covered(self, label: str, line: int, column: int = 1) -> tuple[bool, str]:
        paths: list[Path] = self.candidates(label)
        if not paths:
            return False, 'file not rewritten (outside the overlay)'
        text: str = self.text(paths[0])
        lines: list[str] = text.splitlines(keepends=True)
        if not 1 <= line <= len(lines):
            return False, 'line outside the text'
        if re.search(r'\b(struct|union|class)\b', lines[line - 1]) is None:
            return False, 'record read from the raw text (unit compiled without the overlay)'
        start: int = sum(len(l) for l in lines[:line - 1]) + max(0, column - 1)
        opening: int = text.find('{', start)
        if opening < 0:
            return False, 'body not found'
        depth: int = 0
        for index in range(opening, len(text)):
            if text[index] == '{':
                depth += 1
            elif text[index] == '}':
                depth -= 1
                if depth == 0:
                    body: str = text[opening:index]
                    return (self.GUARD in body), ('' if self.GUARD in body else 'declaration not rewritten (refused or outside the tool\'s scope)')
        return False, 'unclosed body'


def write_tsv(path: Path, header: list[str], rows: Iterable[Iterable[Any]]) -> None:
    with path.open('w', encoding='utf-8', newline='') as stream:
        writer = csv.writer(stream, delimiter='\t', lineterminator='\n')
        writer.writerow(header)
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--compilation', type=Path,
                        default=ROOT / '.local/diagnostics/native-public-20261206-x64-gfx-24',
                        help='native compilation directory (summary.json, units.tsv, native-overlay.json)')
    parser.add_argument('--fallbacks', type=Path, help='fallback batch (default: the one of run_native_cycle.ps1)')
    parser.add_argument('--aurora-ninja', type=Path, default=ROOT / '.local/aurora-bridge-win64/build.ninja')
    parser.add_argument('--dol-labels', type=Path,
                        default=ROOT / '.local/diagnostics/native-link-20261205-x64-single-owner/labels-dol.tsv',
                        help='DOL label inventory (section of each lbl_): .bss/.sbss labels are native storage')
    parser.add_argument('--out', type=Path, default=ROOT / '.local/diagnostics/bitfields-20261206/inventory')
    parser.add_argument('--jobs', type=int, default=max(1, (os.cpu_count() or 4) - 2))
    parser.add_argument('--limit', type=int, default=0, help='analyse only the first N files (for testing)')
    args = parser.parse_args()

    compilation: Path = args.compilation.resolve()
    sections: dict[str, str] = {}
    if args.dol_labels.is_file():
        with args.dol_labels.open(encoding='utf-8') as stream:
            for row in csv.DictReader(stream, delimiter='\t'):
                sections[row['label']] = row['section']
    fallbacks: Path = (args.fallbacks or fallback_batch_from_cycle(ROOT / 'tools/native/scripts/run_native_cycle.ps1')).resolve()
    out: Path = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    tasks, info = compilation_tasks(compilation)
    tasks += native_port_tasks(compilation)
    tasks += aurora_bridge_tasks(args.aurora_ninja.resolve())
    tasks += fallback_tasks(fallbacks)
    if args.limit:
        tasks = tasks[:args.limit]
    tree: str = info['tree']
    print(f'{len(tasks)} files ({Counter(t.group for t in tasks)}), fallbacks {fallbacks.name}', flush=True)

    started: float = time.perf_counter()
    results: list[dict[str, Any]] = []
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        for index, result in enumerate(pool.map(analyse_task, tasks, [tree] * len(tasks), chunksize=4)):
            results.append(result)
            if (index + 1) % 250 == 0:
                print(f'  {index + 1}/{len(tasks)} ({time.perf_counter() - started:.0f} s)', flush=True)
    task_by_label: dict[str, Task] = {t.label + '|' + t.group: t for t in tasks}

    # Records, deduplicated by key; a record is kept from the first file that defines it.
    records: dict[str, dict[str, Any]] = {}
    seen_in: dict[str, set[str]] = defaultdict(set)
    first_task: dict[str, str] = {}
    sites: dict[tuple[str, str, int, int, str], dict[str, Any]] = {}
    union_sites: dict[tuple[str, str, int, int, str], dict[str, Any]] = {}
    cast_sites: dict[tuple[str, str, int, int, str], dict[str, Any]] = {}
    globals_seen: dict[tuple[str, str], dict[str, Any]] = {}
    failures: list[dict[str, Any]] = []
    for result in results:
        if result['error'] or 'records' not in result:
            failures.append(result)
            continue
        if result['exit'] != 0:
            failures.append({**result, 'error': 'clang exit code ' + str(result['exit']) + ' (AST still analysed)'})
        for record in result['records']:
            records.setdefault(record['key'], record)
            seen_in[record['key']].add(result['label'])
            first_task.setdefault(record['key'], result['label'] + '|' + result['group'])
        for access in result['accesses']:
            k = (access['record'], access['file'], access['line'], access['col'], access['field'])
            sites.setdefault(k, {**access, 'unit': result['label']})
        for access in result['union_accesses']:
            k = (access['record'], access['file'], access['line'], access['col'], access['field'])
            union_sites.setdefault(k, {**access, 'unit': result['label']})
        for cast in result['casts']:
            k = (cast['record'], cast['file'], cast['line'], cast['col'], cast['direction'])
            cast_sites.setdefault(k, {**cast, 'unit': result['label']})
        for variable in result['globals']:
            globals_seen.setdefault((variable['record'], variable['name']), {**variable, 'unit': result['label']})
    print(f'AST pass: {len(results)} files, {len(failures)} with errors, {len(records)} records, '
          f'{len(sites)} access sites ({time.perf_counter() - started:.0f} s)', flush=True)

    # Layout pass: one file per record.
    per_task: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for key_, label in first_task.items():
        per_task[label].append(records[key_])
    layouts: dict[str, dict[str, Any]] = {}
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        labels: list[str] = sorted(per_task)
        for chunk in pool.map(layout_task, [task_by_label[l] for l in labels], [per_task[l] for l in labels]):
            for entry in chunk:
                layouts[entry['key']] = entry
    print(f'layout pass: {len(per_task)} files ({time.perf_counter() - started:.0f} s)', flush=True)

    # Per-record figures and automatic signals.
    access_by_record: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for site in sites.values():
        access_by_record[site['record']].append(site)
    union_by_record: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for site in union_sites.values():
        union_by_record[site['record']].append(site)
    casts_by_record: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for site in cast_sites.values():
        casts_by_record[site['record']].append(site)
    globals_by_record: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for variable in globals_seen.values():
        globals_by_record[variable['record']].append(variable)
    # A container's external signals also concern the bit-field records it holds.
    contained_by: dict[str, set[str]] = defaultdict(set)
    for key_, record in records.items():
        for inner in record['contains']:
            contained_by[inner].add(key_)

    def ancestors(key_: str) -> set[str]:
        found: set[str] = set()
        todo: list[str] = [key_]
        while todo:
            current = todo.pop()
            for parent in contained_by.get(current, ()):
                if parent not in found:
                    found.add(parent)
                    todo.append(parent)
            parent = records.get(current, {}).get('parent')
            if parent and parent in records and parent not in found:
                found.add(parent)
                todo.append(parent)
        return found

    rows: list[dict[str, Any]] = []
    for key_, record in sorted(records.items()):
        family: set[str] = {key_} | ancestors(key_)
        accesses = access_by_record.get(key_, [])
        family_casts = [c for k in family for c in casts_by_record.get(k, [])]
        family_globals = [g for k in family for g in globals_by_record.get(k, [])]
        family_union = [u for k in family for u in union_by_record.get(k, [])]
        raw_cast_to = [c for c in family_casts if c['direction'] == 'to']
        word_casts = [c for c in family_casts if c['direction'] == 'from' and INTEGER_POINTEE.match(c['to'] or '')]
        labels = {g['name'] for g in family_globals if LBL.fullmatch(g['name'])}
        labels |= {m.group(0) for a in accesses for m in LBL.finditer(a['base'])}
        initialised = {'.data', '.rodata', '.sdata', '.sdata2'}
        dol_data = sorted(l for l in labels if sections.get(l) in initialised)
        dol_bss = sorted(l for l in labels if sections.get(l) not in initialised)
        dol_globals = [f'{l}({sections.get(l, "?")})' for l in sorted(labels)]
        dol_bases = sorted({a['base'] for a in accesses if LBL.search(a['base'])})
        cast_bases = [a for a in accesses if a['base'].startswith('cast[')]
        functions_read = {(a['function'], a['unit']) for a in accesses if a['mode'] in ('read', 'readwrite', 'base')}
        functions_write = {(a['function'], a['unit']) for a in accesses if a['mode'] in ('write', 'readwrite')}
        functions = {a['function'] for a in accesses}
        layout = layouts.get(key_, {})
        signals: list[str] = []
        if HARDWARE_PATH.search(record['file']):
            signals.append('hardware')
        if dol_data:
            signals.append('dol-data')
        if dol_bss:
            signals.append('dol-bss')
        if family_union:
            signals.append('union-word')
        if word_casts:
            signals.append('cast-to-integer')
        if raw_cast_to or cast_bases:
            signals.append('cast-to-struct')
        if not record['own_bitfields']:
            category = 'container'
        elif zone(record['file']) == 'system headers':
            category = 'host-system'
        elif 'hardware' in signals:
            category = 'hardware'
        elif 'dol-data' in signals:
            category = 'dol'
        elif 'union-word' in signals or 'cast-to-integer' in signals:
            category = 'word-and-field'
        elif 'cast-to-struct' in signals:
            category = 'possible-external-bytes'
        elif not accesses:
            category = 'never-accessed-by-field'
        else:
            category = 'presumed-internal'
        bitfields = [f for f in record['fields'] if f[2] is not None]
        rows.append({
            'key': key_, 'display': record['display'], 'tag': record['tag'], 'zone': zone(record['file']),
            'file': record['file'], 'line': record['line'], 'category': category, 'signals': ','.join(signals),
            'bitfields': len(bitfields), 'fields': len(record['fields']),
            'bitfield_types': ','.join(sorted({f[1] for f in bitfields})),
            'size_port': layout.get('size_port'), 'size_packed': layout.get('size_packed'),
            'ms_differs': layout.get('ms_differs'), 'units': len(seen_in[key_]),
            'access_sites': len(accesses), 'read_sites': sum(a['mode'] in ('read', 'base') for a in accesses),
            'write_sites': sum(a['mode'] in ('write', 'readwrite') for a in accesses),
            'functions': len(functions), 'functions_read': len(functions_read),
            'functions_write': len(functions_write), 'access_files': len({a['file'] for a in accesses}),
            'cast_to_sites': len(raw_cast_to), 'cast_base_sites': len(cast_bases), 'word_cast_sites': len(word_casts),
            'union_word_sites': len(family_union), 'dol_globals': ' '.join(dol_globals[:20]),
            'dol_bases': ' '.join(dol_bases[:10]), 'containers': ' | '.join(sorted(family - {key_})[:8]),
            'shape': ';'.join(f'{f[0]}:{f[1]}:{f[2]}' for f in record['fields']),
        })

    coverage: Coverage = Coverage(compilation, fallbacks)
    for row in rows:
        row['covered'], row['not_covered_why'] = ((True, '') if row['category'] in ('container', 'host-system')
                                                  else coverage.covered(row['file'], row['line'],
                                                                        int(str(row['key']).rsplit(':', 1)[-1])
                                                                        if str(row['key']).rsplit(':', 1)[-1].isdigit() else 1))
    assigned: dict[str, str] = assign_families(rows, access_by_record)
    for row in rows:
        row['family'] = assigned.get(row['key'], '')
    numeric: dict[str, list[str]] = numeric_lines(tasks)
    family_rows: list[dict[str, Any]] = []
    for family in [*FAMILIES, Family('(no family)', 'automatic category only', '', '')]:
        members = [r for r in rows if r['category'] not in ('container', 'host-system')
                   and r['family'] == (family.name if family.name != '(no family)' else '')]
        member_keys: set[str] = {r['key'] for r in members}
        member_sites = [s for s in sites.values() if s['record'] in member_keys]
        family_rows.append({
            'family': family.name, 'records': len(members), 'shapes': len({(r['display'], r['shape']) for r in members}),
            'defining_files': len({r['file'] for r in members}),
            'records_with_accesses': sum(r['access_sites'] > 0 for r in members),
            'access_sites': len(member_sites),
            'write_sites': sum(s['mode'] in ('write', 'readwrite') for s in member_sites),
            'access_files': len({s['file'] for s in member_sites}),
            'functions': len({(s['function'], s['unit']) for s in member_sites}),
            'numeric_lines': len(numeric.get(family.name, [])),
            'numeric_files': len({l.split(':', 1)[0] for l in numeric.get(family.name, [])}),
            'ms_differs': sum(bool(r['ms_differs']) for r in members),
            'categories': ','.join(f'{k}={v}' for k, v in sorted(Counter(r['category'] for r in members).items())),
            'origin': family.origin, 'evidence': family.evidence, 'remedy': family.remedy,
        })
    write_tsv(out / 'families.tsv', list(family_rows[0].keys()), ([r[c] for c in r] for r in family_rows))
    with (out / 'numeric-lines.txt').open('w', encoding='utf-8') as stream:
        for name, lines in numeric.items():
            stream.write(f'=== {name} ({len(lines)} lines)\n' + ''.join(f'  {l}\n' for l in lines) + '\n')

    columns: list[str] = list(rows[0].keys()) if rows else []
    write_tsv(out / 'records.tsv', columns, ([r[c] for c in columns] for r in rows))
    write_tsv(out / 'uncovered.tsv', ['key', 'zone', 'file', 'line', 'category', 'units', 'why'],
              ([r['key'], r['zone'], r['file'], r['line'], r['category'], r['units'], r['not_covered_why']]
               for r in rows if not r['covered']))
    write_tsv(out / 'accesses.tsv', ['record', 'field', 'mode', 'function', 'file', 'line', 'col', 'base', 'unit'],
              ([s['record'], s['field'], s['mode'], s['function'], s['file'], s['line'], s['col'], s['base'], s['unit']]
               for s in sorted(sites.values(), key=lambda s: (s['record'], s['file'], s['line']))))
    write_tsv(out / 'union-accesses.tsv', ['record', 'member', 'mode', 'function', 'file', 'line', 'base', 'unit'],
              ([s['record'], s['field'], s['mode'], s['function'], s['file'], s['line'], s['base'], s['unit']]
               for s in sorted(union_sites.values(), key=lambda s: (s['record'], s['file'], s['line']))))
    write_tsv(out / 'casts.tsv', ['record', 'direction', 'kind', 'castKind', 'from', 'to', 'function', 'file', 'line',
                                  'unit'],
              ([c['record'], c['direction'], c['kind'], c['castKind'], c['from'], c['to'], c['function'], c['file'],
                c['line'], c['unit']] for c in sorted(cast_sites.values(), key=lambda c: (c['record'], c['file'], c['line']))))
    write_tsv(out / 'globals.tsv', ['record', 'name', 'type', 'storage', 'init', 'file', 'line', 'unit'],
              ([g['record'], g['name'], g['type'], g['storage'], g['init'], g['file'], g['line'], g['unit']]
               for g in sorted(globals_seen.values(), key=lambda g: (g['record'], g['name']))))
    write_tsv(out / 'failures.tsv', ['file', 'group', 'exit', 'error', 'stderr_tail'],
              ([f['label'], f['group'], f['exit'], f['error'], f.get('stderr', '').replace('\n', ' | ')[-400:]]
               for f in failures))
    with (out / 'layouts.txt').open('w', encoding='utf-8') as stream:
        for key_ in sorted(layouts):
            entry = layouts[key_]
            if entry.get('ms_differs'):
                stream.write(f'=== {key_}\n--- port (default)\n{entry["layout_port"]}\n--- -mno-ms-bitfields\n'
                             f'{entry["layout_packed"]}\n\n')

    # One readable block per bit-field record of the game and libraries: fields, bases, casts, globals.
    with (out / 'details.txt').open('w', encoding='utf-8') as stream:
        for row in rows:
            if row['category'] in ('container', 'host-system'):
                continue
            key_ = row['key']
            stream.write(f"=== {key_}\n  category {row['category']}  signals {row['signals']}  size {row['size_port']}"
                         f"/{row['size_packed']}  units {row['units']}\n  fields {row['shape']}\n")
            if row['containers']:
                stream.write(f"  contained in {row['containers']}\n")
            bases = Counter(re.sub(r'\.\w+$', '', a['base']) for a in access_by_record.get(key_, []))
            for base, count in bases.most_common(6):
                stream.write(f'  base {count:>3} x {base}\n')
            for site in sorted(access_by_record.get(key_, []), key=lambda s: (s['file'], s['line']))[:12]:
                stream.write(f"  access {site['mode']:<9} {site['field']:<14} {site['function']}  {site['file']}:{site['line']}\n")
            family = {key_} | ancestors(key_)
            seen_casts: set[tuple[str, str, str, str]] = set()
            for k in sorted(family):
                for cast in casts_by_record.get(k, []):
                    signature = (cast['direction'], cast['from'], cast['to'], cast['function'] or '')
                    if signature in seen_casts or len(seen_casts) >= 10:
                        continue
                    seen_casts.add(signature)
                    stream.write(f"  cast {cast['direction']:<6} {cast['from']} -> {cast['to']}  {cast['function']}  "
                                 f"{cast['file']}:{cast['line']}\n")
            for k in sorted(family):
                for site in union_by_record.get(k, [])[:6]:
                    stream.write(f"  mot  {site['mode']:<9} {site['field']:<10} {site['function']}  {site['file']}:{site['line']}\n")
            if row['dol_globals']:
                stream.write(f"  globales {row['dol_globals']}\n")
            stream.write('\n')

    own_rows = [r for r in rows if r['category'] != 'container']
    summary: dict[str, Any] = {
        'inputs': {**{k: v for k, v in info.items() if k != 'overlaid_sources'}, 'fallbacks': str(fallbacks),
                   'files': dict(Counter(t.group for t in tasks)), 'clang': str(CLANG)},
        'failures': len(failures),
        'records_with_bitfields': len(own_rows), 'containers': len(rows) - len(own_rows),
        'by_category': dict(Counter(r['category'] for r in own_rows)),
        'by_zone': dict(Counter(r['zone'] for r in own_rows)),
        'by_zone_category': {z: dict(Counter(r['category'] for r in own_rows if r['zone'] == z))
                             for z in sorted({r['zone'] for r in own_rows})},
        'ms_layout_differs': sum(bool(r['ms_differs']) for r in own_rows),
        'ms_layout_differs_containers': sum(bool(r['ms_differs']) for r in rows if r['category'] == 'container'),
        'layout_not_found': sum(r['size_port'] is None for r in rows),
        'access_sites': len(sites), 'access_sites_by_category': dict(Counter(
            next(r['category'] for r in rows if r['key'] == s['record']) for s in sites.values())),
        'functions_accessing': len({(s['function'], s['unit']) for s in sites.values()}),
        'distinct_function_names': len({s['function'] for s in sites.values()}),
        'shapes': len({r['shape'] for r in own_rows}),
        'covered_by_overlay': sum(bool(r['covered']) for r in own_rows),
        'not_covered_by_overlay': sum(not r['covered'] for r in own_rows),
        'not_covered_by_zone': dict(Counter(r['zone'] for r in own_rows if not r['covered'])),
        'not_covered_by_reason': dict(Counter(r['not_covered_why'] for r in own_rows if not r['covered'])),
        'families': {r['family']: {k: r[k] for k in ('records', 'shapes', 'access_sites', 'functions',
                                                     'numeric_lines', 'access_files', 'numeric_files')}
                     for r in family_rows},
        'seconds': round(time.perf_counter() - started),
    }
    (out / 'summary.json').write_text(json.dumps(summary, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    print(json.dumps(summary, indent=1, ensure_ascii=False))


if __name__ == '__main__':
    main()
