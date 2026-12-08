"""Check the native layout of the procedure data that native_proc_payload_overlay.py converts.

Three questions, each answered from evidence of its own:

1. The native procedure header. A C++ file compiled with the flags and overlay of a real compilation checks
   that the payload starts right after the header (`offsetof(Proc, pad2F) + 1 == FE10_PROC_PAYLOAD_OFFSET`),
   on a pointer boundary, that the header fields sit where the plan maps the console header fields, and
   that the payload holds the 0x80 console bytes with every word widened to a pointer.
2. The covered set. The plan is computed again from the tree and the other overlays. For each group that
   it converts, every fact (pointer or scalar, from a view or a raw access) gets a native interval: the
   intervals must start at or after the payload for console offsets past the header, fit in the payload,
   and not overlap when the console intervals do not.
3. The compilation. Every converted or checked view carries a declaration that only compiles when its
   native offsets are the plan's (layout_check); the probe counts these declarations in the overlay of the
   compilation and requires that no unit failed and that no diagnostic names them.

The report lists what is not covered with its reason. It does not run the game.
"""

import argparse
from collections import Counter
import json
from pathlib import Path
import re
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import _paths  # noqa: E402,F401
import native_port_overlay  # noqa: E402
import native_proc_payload_overlay as payload  # noqa: E402
from native_compile_public import PRELUDE, source_jobs  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
TREE = ROOT / '.local/retarget/rd-rev1'
TARGET = 'x86_64-w64-windows-gnu'


def header_check(clang: Path, tree: Path, sources: Path, report: Path) -> dict[str, object]:
    hmap = payload.header_map(tree)
    lines = ['#include "game/rJ_800799AC/proc.h"', '#include "proc_layout.h"']
    checks = {
        'payload_after_header': '__builtin_offsetof(Proc, pad2F) + 1 == FE10_PROC_PAYLOAD_OFFSET',
        'payload_pointer_aligned': 'FE10_PROC_PAYLOAD_OFFSET % sizeof(void *) == 0',
        'payload_of_plan': f'FE10_PROC_PAYLOAD_OFFSET == {payload.NATIVE_PAYLOAD[0]}',
        'payload_capacity': f'sizeof(Proc) - FE10_PROC_PAYLOAD_OFFSET >= 0x{payload.WII_CAPACITY - payload.WII_HEADER:X}'
                            ' / 4 * sizeof(void *)',
    }
    for wii, (name, native, size, pointer) in sorted(hmap.items()):
        checks[f'field_{name}_0x{wii:X}'] = f'__builtin_offsetof(Proc, {name}) == {native}'
    for index, (name, condition) in enumerate(checks.items()):
        lines.append(f'typedef char check_{index}[({condition}) ? 1 : -1]; /* {name} */')
    test = report / 'proc_header_check.cpp'
    test.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    entries = json.loads((tree / 'compile_commands.json').read_text(encoding='utf-8'))
    job = next(j for j in source_jobs(tree, entries, TARGET) if j.source.startswith('src/game/rJ_800799AC/')
               and j.source.endswith('.cpp'))
    extra = ['-include', str(PRELUDE), '-DTARGET_PC=1', '-ivfsoverlay', str(sources / 'native-overlay.json'),
             '-include', str(native_port_overlay.MEMORY_RANGES), '-I', str(native_port_overlay.MEMORY_RANGES.parent),
             '-DFE10_NATIVE_POINTER_SLOTS']
    command = [str(clang), *job.flags, *extra, '-fsyntax-only', '-fno-color-diagnostics', str(test)]
    process = subprocess.run(command, cwd=tree, capture_output=True, text=True, encoding='utf-8', errors='replace')
    failed = [name for index, name in enumerate(checks) if re.search(rf"'check_{index}'", process.stderr)]
    return {'flags_from': job.source, 'checks': list(checks), 'exit_code': process.returncode,
            'failed': failed, 'stderr': process.stderr[-4000:]}


def group_facts(group: payload.Group) -> list[tuple[int, int, bool, str]]:
    """(console offset, console size, pointer, origin) of the facts of a group past the header, as each view
    or raw access states them."""
    facts: list[tuple[int, int, bool, str]] = []
    for view in group.views:
        if view.layout is None:
            continue
        for member in view.members:
            if member.pad or member.offset + member.layout.size <= payload.WII_HEADER:
                continue
            for pointer in member.layout.pointers:
                facts.append((member.offset + pointer, 4, True, f'{view.definition.name}.{member.name}'))
            for offset, size in member.layout.scalars:
                facts.append((member.offset + offset, size, False, f'{view.definition.name}.{member.name}'))
    for raw in group.raws:
        for access in raw.accesses:
            if access.offset >= payload.WII_HEADER and access.size:
                facts.append((access.offset, 4 if access.pointer else access.size, access.pointer, raw.name))
    return facts


def check_group(group: payload.Group) -> list[str]:
    """Native intervals of the facts: after the payload start, inside the payload, a pointer on 8 aligned
    bytes, and no overlap between facts that do not overlap on the console."""
    problems: list[str] = []
    capacity = payload.NATIVE_PAYLOAD[0] + (payload.WII_CAPACITY - payload.WII_HEADER) // 4 * 8
    intervals: list[tuple[int, int, int, int, str]] = []
    for offset, size, pointer, origin in group_facts(group):
        native = group.native(offset)
        native_size = 8 if pointer else size
        if pointer and native % 8:
            problems.append(f'{origin}: pointer 0x{offset:X} -> 0x{native:X} not aligned')
        if offset >= payload.WII_HEADER and native < payload.NATIVE_PAYLOAD[0]:
            problems.append(f'{origin}: 0x{offset:X} -> 0x{native:X} before the payload')
        if native + native_size > capacity:
            problems.append(f'{origin}: 0x{offset:X} -> 0x{native:X} outside the payload')
        intervals.append((offset, offset + size, native, native + native_size, origin))
    unique = sorted(set(intervals))
    for index, (start, end, native, native_end, origin) in enumerate(unique):
        for other in unique[index + 1:]:
            if other[0] >= end and other[2] < native_end:
                problems.append(f'overlap: {origin} 0x{start:X} and {other[4]} 0x{other[0]:X}')
            if other[0] >= end:
                break
    return problems


def compiled_checks(sources: Path, plan: payload.Plan) -> dict[str, object]:
    overlay = sources / 'native-overlay'
    declarations: dict[str, str] = {}
    for path in plan.edits:
        target = overlay / path
        if not target.is_file():
            continue
        for name in re.findall(r'typedef char (' + payload.CHECK_PREFIX + r'\w+)\[', target.read_text(encoding='utf-8')):
            declarations[name] = Path(path).as_posix()
    expected = len(plan.converted_views) + len(plan.checked_views)
    diagnostics = (sources / 'diagnostics.tsv').read_text(encoding='utf-8').splitlines()
    named = [line for line in diagnostics if payload.CHECK_PREFIX in line]
    units = [line.split('\t') for line in (sources / 'units.tsv').read_text(encoding='utf-8').splitlines()]
    header, rows = units[0], units[1:]
    errors = header.index('errors') if 'errors' in header else None
    failing = [row[header.index('unit')] for row in rows if errors is not None and row[errors] not in ('0', '')]
    return {'declarations_in_overlay': len(declarations), 'expected': expected,
            'diagnostics_naming_checks': named[:20], 'units_with_errors': failing[:20],
            'units': len(rows)}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--clang', type=Path, required=True)
    parser.add_argument('--sources', type=Path, required=True, help='compilation made with --native-port')
    parser.add_argument('--tree', type=Path, default=TREE)
    parser.add_argument('--report', type=Path, required=True)
    arguments = parser.parse_args()
    tree = arguments.tree.resolve()
    sources = arguments.sources.resolve()
    report = arguments.report.resolve()
    report.mkdir(parents=True, exist_ok=False)

    header = header_check(arguments.clang.resolve(), tree, sources, report)
    native_port_overlay.native_pointer_sources(tree)
    plan = payload.LAST_PLAN[0]
    covered = [g for g in plan.groups if not g.problem]
    group_problems = {', '.join(sorted(g.scripts)[:3]) or g.views[0].definition.name: check_group(g) for g in covered}
    group_problems = {k: v for k, v in group_problems.items() if v}
    compiled = compiled_checks(sources, plan)

    views_by_state = Counter(v.state for g in plan.groups for v in g.views)
    uncovered = [{'scripts': sorted(g.scripts), 'reason': g.problem, 'pointer_conflicts': g.conflicts,
                  'views': [f'{v.path.as_posix()}:{v.definition.name}:{v.state}' for v in g.views],
                  'raw_functions': [f'{r.path.as_posix()}:{r.name}' for r in g.raws]}
                 for g in plan.groups if g.problem]
    widened = [{'scripts': sorted(g.scripts), 'converted': not g.problem,
                'offsets': {f'0x{o:X}': why for o, why in sorted(g.widened.items())}}
               for g in plan.groups if g.widened]
    inventory = {
        'callbacks_of_dol_scripts': plan.callbacks,
        'callbacks_located': plan.located,
        'callbacks_without_source': len(plan.unlocated),
        'groups': len(plan.groups),
        'groups_converted': len(covered),
        'groups_uncovered': len(uncovered),
        'views_by_state': dict(views_by_state),
        'views_converted': len(plan.converted_views),
        'views_already_adapted_checked': len(plan.checked_views),
        'raw_functions_converted': len(plan.converted_raws),
        'files_edited': len(plan.edits),
        'native_views': len(plan.natives),
        'other_first_parameters': len(plan.others),
        'converted_groups_with_unread_callbacks': sum(1 for g in covered if g.unread),
        'numbers_widened_to_pointers': sum(len(g.widened) for g in covered),
        'pointer_conflicts_left': sum(len(g.conflicts) for g in plan.groups),
    }
    ok = (header['exit_code'] == 0 and not header['failed'] and not group_problems
          and compiled['declarations_in_overlay'] == compiled['expected']
          and not compiled['diagnostics_naming_checks'] and not compiled['units_with_errors'])
    result = {
        'ok': ok, 'sources': str(sources), 'tree': str(tree), 'header': header, 'inventory': inventory,
        'group_problems': group_problems, 'compiled': compiled, 'uncovered_groups': uncovered,
        'widened_numbers': widened,
        'other_first_parameters': [{'function': f, 'reason': r} for f, r in plan.others],
        'callbacks_without_source': plan.unlocated,
        'converted_groups_with_unread_callbacks': [
            {'scripts': sorted(g.scripts), 'unread': sorted(g.unread),
             'views': [f'{v.path.as_posix()}:{v.definition.name}' for v in g.views]}
            for g in covered if g.unread],
        'converted': {
            'views': sorted(f'{v.path.as_posix()}:{v.definition.name}' for v in plan.converted_views),
            'raw_functions': sorted(f'{r.path.as_posix()}:{r.name}' for r in plan.converted_raws),
            'checked_views': sorted(f'{v.path.as_posix()}:{v.definition.name}' for v in plan.checked_views),
        },
    }
    (report / 'result.json').write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(json.dumps({'ok': ok, 'header_failed': header['failed'], 'header_exit': header['exit_code'],
                      'inventory': inventory, 'group_problems': len(group_problems),
                      'compiled': {k: v for k, v in compiled.items() if k != 'diagnostics_naming_checks'}},
                     indent=2, ensure_ascii=False))
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
