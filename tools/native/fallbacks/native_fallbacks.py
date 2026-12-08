"""Stage and compile the selected native replacements outside the PowerPC trees."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from functools import lru_cache, partial
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import _paths  # noqa: E402,F401
from native_compile_public import PRELUDE, TREE
from native_actor_tint_overlay import ACTOR_TINT_FALLBACK, ACTOR_TINT_SOURCE, actor_tint_fallback_source
from native_archive_overlay import ARCHIVE_FALLBACKS, archive_fallback_source
from native_bitfield_exceptions_overlay import bitfield_exception_fallback_sources
from native_camera_draw_overlay import RING_FALLBACK, RING_SOURCE, camera_ring_fallback_source
from native_card_selector_overlay import CARD_FALLBACKS, SELECTOR_SOURCE, card_fallback_source
from native_dialogue_render_overlay import SHOP_STOCK_FALLBACKS, shop_stock_fallback_source
from native_dol_dialogue import DIALOGUE_GETTERS, HEADER as DIALOGUE_HEADER, dialogue_init_fallback
from native_dol_records_overlay import config_row_fallback
from native_dol_menu_init import menu_init_fallback
from native_link_ownership import native_fallback_ownership
from native_map_decor_overlay import FALLBACKS as MAP_DECOR_FALLBACKS, map_decor_fallback_source
from native_menu_lists_overlay import MENU_LIST_FALLBACKS, MENU_LIST_SOURCE, SCROLLBAR_FALLBACKS, menu_list_fallback_source
from native_remaining_ui_overlay import (
    SHOP_ITEM_WIDGET_FALLBACKS,
    SHOP_ITEM_WIDGET_SOURCE,
    shop_item_widget_fallback_source,
)
from native_resource_overlay import WAVE_FALLBACK, WAVE_SOURCE, wave_fallback_source
from native_resource_fallbacks import resource_fallback_sources
from native_heap_fallbacks import heap_fallback_sources
from native_float_abi_overlay import float_abi_fallback_source
from native_roster_overlay import ROSTER_FALLBACK, ROSTER_SOURCE, roster_fallback_source
from native_support_tables_overlay import SUPPORT_FALLBACKS, SUPPORT_SOURCE, support_fallback_source
from native_text_render_overlay import TEXT_DRAW_FALLBACKS, text_draw_fallback_source
from native_thread_types_overlay import THREAD_FALLBACK, THREAD_FALLBACK_PATH, thread_fallback_source
from native_thp_overlay import NATIVE_HEADER as THP_HEADER, PLAYER_HEADER as THP_PLAYER_HEADER, thp_fallback_sources
from native_port_overlay import MEMORY_RANGES
from public_base_export import (DATABASE, IDENTIFIER, NAME_OR_STRING, PROJECT, ROOT, SYMBOL, block,
                                c_linkage, close_over, code_of, expanded, for_revision_1,
                                items_up_to, render, tree_names)
from public_base_target import Base
from public_retarget_revision import Revision


TARGET = 'x86_64-w64-windows-gnu'
SCORES = ROOT / '.local/diagnostics/fallback-sources-20261204/scores-base-258.json'
CLANG = ROOT / '.tools/llvm-mingw/llvm-mingw-20261117-ucrt-x86_64/bin/clang.exe'
REV0 = ROOT / '.local/retarget/rd-rev0'
CPP_DECLARATION = re.compile(r'^\s*namespace\s|\bextern\s*"C"|\bvirtual\s')
INTRINSICS = ROOT / 'tools/native/fallbacks/native_fallback_intrinsics.h'


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


def workshop_rows():
    with sqlite3.connect(f'file:{DATABASE.as_posix()}?mode=ro', uri=True) as db:
        return {row[0]: row[1:] for row in db.execute(
            'SELECT f.name, f.unit, f.best_source, f.matched_source FROM functions f '
            'JOIN projects p ON p.id=f.project_id WHERE p.slug=?', ('fe10-rfee01',))}


@lru_cache(maxsize=None)
def unit_lines(unit):
    return expanded(unit, set())


def workshop_source(unit, name, candidate, game_symbols, aliases):
    lines = unit_lines(unit)
    span = block(lines, name)
    if span:
        start, end = span
        before, _ = items_up_to([*lines[:start], 'void fallback_end_(void) {}'], 'fallback_end_', game_symbols)
        declarations, target = items_up_to(lines[start + 1:end], name, game_symbols)
        declarations = [item if 'FE10_PROTO' in item.uses else c_linkage(item) for item in declarations]
    else:
        declarations, target = items_up_to(lines, name, game_symbols)

    target_lines = candidate.strip().splitlines()
    uses = frozenset(IDENTIFIER.findall(code_of(target_lines)))
    target = replace(target, lines=target_lines, uses=uses)
    close_over(declarations, set(uses) - {name})
    kept = [item for item in declarations if item.keep]
    last_pragma = next((line for item in reversed(declarations) for line in reversed(item.lines)
                        if re.match(r'^\s*#\s*pragma\s+cplusplus\s+(on|off|reset)\b', line)), '')
    cpp = bool(span) or last_pragma.strip().endswith(' on') or any(
        CPP_DECLARATION.search(line) for item in (*kept, target) for line in item.lines)
    if cpp and 'FE10_PROTO' not in uses:
        target = c_linkage(target)
    if span:
        close_over(before, {word for item in (*kept, target) for word in item.uses})
        prefix = render([item for item in before if item.keep], replace(target, lines=[]), [])
        text = prefix + lines[start] + '\n' + render(kept, target, []) + '}\n'
    else:
        text = render(kept, target, [])
    return NAME_OR_STRING.sub(lambda token: aliases.get(token[0], token[0]), text), cpp


def stage(row, out, tree, workshop, revision, game_symbols, aliases):
    name = row['name_rev1']
    original = row['selected_path']
    origin = row['selected_origin']
    unit = None
    if origin.startswith('public:'):
        origin_path = tree / original
        content = origin_path.read_bytes()
        cpp = origin_path.suffix in ('.cpp', '.cp')
        source = out / 'src/public' / origin_path.relative_to(tree)
    else:
        old_name = row['name_rev0']
        unit, best, matched = workshop[old_name]
        candidate = matched if origin == 'workshop:matched' else best
        if not candidate:
            raise ValueError(f'{old_name} has no {origin} source in the workshop')
        origin_path = PROJECT / 'src/auto' / (Path(unit).name + '.c')
        content, cpp = workshop_source(origin_path, old_name, candidate, game_symbols, aliases)
        content = for_revision_1(content, revision).encode('utf-8')
        source = out / 'src/workshop' / (name + ('.cpp' if cpp else '.c'))

    source_override = row.get('source_override')
    if source_override:
        patch = Path(source_override)
        content = patch.read_bytes()
        source = out / 'src/ported' / (name + source.suffix)
    if not source.exists():
        source.parent.mkdir(parents=True, exist_ok=True)
        source.write_bytes(content)
    return dict(name=name, origin=origin, original=str(origin_path), workshop_unit=unit, source=str(source),
                source_override=source_override,
                language='c++' if cpp else 'c')


def compile_source(entries, out, tree, clang, nm):
    entry = entries[0]
    source = Path(entry['source'])
    target = out / 'obj' / (entry['name'] + '.obj')
    command = [str(clang), f'--target={TARGET}', '-x', entry['language'],
               '-std=gnu++17' if entry['language'] == 'c++' else '-std=gnu99',
               '-fno-builtin', '-DFE10_NONMATCHING', '-DTARGET_PC=1', '-include', str(PRELUDE),
               '-include', str(INTRINSICS),
               '-iquote', str(Path(entry['original']).parent), '-I', str(tree / 'src')]
    overlay = entry.get('native_port_overlay')
    if overlay:
        command += ['-ivfsoverlay', overlay, '-include', str(MEMORY_RANGES),
                    '-I', str(MEMORY_RANGES.parent), '-DFE10_NATIVE_POINTER_SLOTS']
    if entry['workshop_unit']:
        command += ['-I', str(PROJECT / 'include'), '-I', str(PROJECT / 'src')]
    command += ['-ferror-limit=0', '-fno-color-diagnostics', '-c', str(source), '-o', str(target)]
    build = subprocess.run(command, cwd=tree, capture_output=True, encoding='utf-8', errors='replace', timeout=90)
    log = out / 'logs' / (entry['name'] + '.log')
    log.write_text(build.stdout + build.stderr, encoding='utf-8')
    results = [dict(row, command=command, status='compile_error', log=str(log)) for row in entries]
    if build.returncode == 0 and target.is_file():
        symbols = subprocess.run([str(nm), '--defined-only', '--extern-only', '--format=posix', str(target)],
                                 check=True, capture_output=True, text=True, timeout=30)
        exports = {fields[0]: fields[1] for line in symbols.stdout.splitlines()
                   if len(fields := line.split()) >= 2}
        names = {row['name'] for row in entries}
        for result in results:
            result.update(status='ok' if exports.get(result['name']) in ('T', 'W') else 'symbol_missing',
                          object=str(target), extra_symbols=sorted(exports.keys() - names))
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--scores', type=Path, default=SCORES)
    parser.add_argument('--tree', type=Path, default=TREE)
    parser.add_argument('--clang', type=Path, default=CLANG)
    parser.add_argument('--native-port-overlay', '--native-archive-overlay', type=Path,
                        help='VFS overlay from the native source compile')
    parser.add_argument('--out', type=Path, required=True, help='new directory under .local/')
    parser.add_argument('--jobs', type=int, default=min(8, os.cpu_count() or 1))
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error('--jobs must be positive')
    out, tree, clang = args.out.resolve(), args.tree.resolve(), args.clang.resolve()
    if (out == ROOT / '.local' or not out.is_relative_to(ROOT / '.local')
            or any(out.is_relative_to(path) for path in (tree, REV0, PROJECT))):
        parser.error('--out must be a new .local directory outside the reference trees and workshop')
    nm = clang.with_name('llvm-nm.exe')
    overlay = args.native_port_overlay.resolve(strict=True) if args.native_port_overlay else None
    overlay_files = (json.loads(overlay.read_bytes())['roots'] if overlay else [])
    overlay_names = [row['name'] for row in overlay_files]
    shop_stock = any(
        '#include "native_shop_scene.h"' in Path(row['external-contents']).read_text(encoding='utf-8')
        for row in overlay_files if row['name'].endswith('/rI_801DD7D4/fn_80205778.cpp')
    )
    native_edits = {name: edit for name, path, edit in (
        (WAVE_FALLBACK, WAVE_SOURCE, wave_fallback_source),
        (ROSTER_FALLBACK, ROSTER_SOURCE, roster_fallback_source),
        (ACTOR_TINT_FALLBACK, ACTOR_TINT_SOURCE, actor_tint_fallback_source),
        (THREAD_FALLBACK, THREAD_FALLBACK_PATH, thread_fallback_source),
    ) if any(overlay_name.endswith('/' + path.as_posix()) for overlay_name in overlay_names)}
    if any('#include "native_dol_records.h"' in Path(row['external-contents']).read_text(encoding='utf-8')
           for row in overlay_files if row['name'].endswith('/rF_8017F400/fn_8018732C.cpp')):
        native_edits['fn_801875CC'] = config_row_fallback
    if overlay:
        native_edits['fn_8004B870'] = menu_init_fallback
        native_edits.update(resource_fallback_sources())
        native_edits.update(heap_fallback_sources())
        # native_edits.update(bitfield_exception_fallback_sources())  # disconnected on 6 Dec. (stop requested)
    if any(DIALOGUE_HEADER in Path(row['external-contents']).read_text(encoding='utf-8')
           for row in overlay_files if row['name'].endswith('/' + DIALOGUE_GETTERS.as_posix())):
        native_edits['fn_8006C19C'] = dialogue_init_fallback
    if any('#include "camera_ring_proc.h"' in Path(row['external-contents']).read_text(encoding='utf-8')
           for row in overlay_files if row['name'].endswith('/' + RING_SOURCE.as_posix())):
        native_edits[RING_FALLBACK] = camera_ring_fallback_source
    menu_lists = any(row['name'].endswith('/' + MENU_LIST_SOURCE.as_posix()) and
                     '#include "native_menu_lists.h"' in Path(row['external-contents']).read_text(encoding='utf-8')
                     for row in overlay_files)
    if menu_lists:
        for name in (*MENU_LIST_FALLBACKS, *SCROLLBAR_FALLBACKS):
            native_edits.setdefault(name, lambda source: source)
    for path, header, names, adapt in (
        (SELECTOR_SOURCE.as_posix(), 'native_card_selector.h', CARD_FALLBACKS, card_fallback_source),
        ('src/game/rR_80175E5C/fn_80175E7C.cpp', 'native_text_draw_proc.h',
         TEXT_DRAW_FALLBACKS, text_draw_fallback_source),
        ('src/game/auto/801C0000/fn_801C9FC4.c', 'map_decor_loader.inc',
         MAP_DECOR_FALLBACKS, map_decor_fallback_source),
        (SUPPORT_SOURCE.as_posix(), 'native_support_tables.h', SUPPORT_FALLBACKS, support_fallback_source),
    ):
        if any(f'#include "{header}"' in Path(row['external-contents']).read_text(encoding='utf-8')
               for row in overlay_files if row['name'].endswith('/' + path)):
            native_edits.update({name: partial(adapt, name) for name in names})
    if any(THP_HEADER in Path(row['external-contents']).read_text(encoding='utf-8')
           for row in overlay_files if row['name'].endswith('/' + THP_PLAYER_HEADER.as_posix())):
        native_edits.update(thp_fallback_sources())
    for row in overlay_files:
        if row['name'].endswith('/' + SHOP_ITEM_WIDGET_SOURCE.as_posix()):
            widget_source = Path(row['external-contents']).read_text(encoding='utf-8')
            if '#include "shop_selected_item_widget.h"' in widget_source:
                native_edits.update({name: partial(shop_item_widget_fallback_source, name)
                                     for name in SHOP_ITEM_WIDGET_FALLBACKS})
            break
    version = subprocess.run([str(clang), '--version'], check=True, capture_output=True, text=True).stdout.splitlines()[0]
    if not nm.is_file():
        parser.error(f'{nm} is required to verify the generated symbols')

    rows = json.loads(args.scores.read_bytes())
    base = Base.read(tree)
    expected = {name for address, name in base.names.items() if address in base.game and name not in base.exact}
    actual = [row['name_rev1'] for row in rows]
    if len(actual) != len(expected) or set(actual) != expected:
        parser.error('the candidate list does not cover exactly the current gaps in revision 1')

    out.mkdir(parents=True, exist_ok=False)
    for folder in ('src', 'obj', 'logs'):
        (out / folder).mkdir()
    revision = Revision.load().inverse()
    workshop = workshop_rows()
    aliases = tree_names(REV0)
    game_symbols = frozenset(name for name, section, _ in SYMBOL.findall(
        (REV0 / 'config/RFEE01/symbols.base.txt').read_text(encoding='utf-8')) if section == '.text')
    entries, failures = [], []
    for row in rows:
        try:
            entry = stage(row, out, tree, workshop, revision, game_symbols, aliases)
            name = entry['name']
            if overlay:
                source = Path(entry['source'])
                original_content = source.read_text(encoding='utf-8')
                content = original_content
                needs_overlay = name in ARCHIVE_FALLBACKS or name in native_edits
                if name in ARCHIVE_FALLBACKS:
                    content = archive_fallback_source(name, content)
                elif name in native_edits:
                    content = native_edits[name](content)
                if shop_stock and name in SHOP_STOCK_FALLBACKS:
                    content = shop_stock_fallback_source(name, content)
                if menu_lists and (name in MENU_LIST_FALLBACKS or name in SCROLLBAR_FALLBACKS):
                    content = menu_list_fallback_source(name, content)
                content = native_fallback_ownership(name, content)
                content = float_abi_fallback_source(content)
                if needs_overlay or content != original_content:
                    patched = out / 'src/native' / source.relative_to(out / 'src')
                    patched.parent.mkdir(parents=True, exist_ok=True)
                    patched.write_text(content, encoding='utf-8', newline='\n')
                    entry['source'] = str(patched)
                    if needs_overlay:
                        entry['native_port_overlay'] = str(overlay)
            entries.append(entry)
        except ValueError as exc:
            failures.append(dict(name=row['name_rev1'], origin=row['selected_origin'],
                                 status='prepare_error', error=str(exc)))

    grouped = {}
    for entry in entries:
        grouped.setdefault(entry['source'], []).append(entry)
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        units = list(pool.map(lambda group: compile_source(group, out, tree, clang, nm), grouped.values()))
    built = [row for unit in units for row in unit]
    results = sorted([*built, *failures], key=lambda row: row['name'])
    counts = Counter(row['status'] for row in results)
    by_origin = {origin: dict(Counter(row['status'] for row in results if row['origin'] == origin))
                 for origin in sorted({row['origin'] for row in results})}
    owners = {}
    for unit in units:
        for row in unit:
            if row['status'] == 'ok':
                for name in (row['name'], *row['extra_symbols']):
                    owners.setdefault(name, set()).add(Path(row['object']).name)
    write_json(out / 'compile_commands.json', [dict(directory=str(tree), file=unit[0]['source'],
                                                   arguments=unit[0]['command']) for unit in units])
    write_json(out / 'manifest.json', results)
    write_json(out / 'duplicate-exports.json', {name: sorted(objects) for name, objects in sorted(owners.items())
                                               if len(objects) > 1})
    write_json(out / 'summary.json', dict(clang=version, target=TARGET, revision=1, total=len(results),
                                         translation_units=len(units), counts=counts, by_origin=by_origin))
    print(f'{len(results)} functions, {dict(counts)} -> {out}')


if __name__ == '__main__':
    main()
