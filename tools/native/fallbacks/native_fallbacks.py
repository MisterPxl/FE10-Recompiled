"""Stage, adapt, and compile the native fallback replacements outside the PowerPC trees.

Rebuilds the entire fallback lot in one command from the pinned revision 1 public base tree
plus the CC0 selection, patches, and local stand-ins under `public-base/fallbacks/`.
"""

from __future__ import annotations

import argparse
from collections import Counter
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from functools import partial
import json
import os
from pathlib import Path
import re
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import _paths  # noqa: E402,F401
from native_compile_public import PRELUDE, TREE
from native_actor_tint_overlay import ACTOR_TINT_FALLBACK, ACTOR_TINT_SOURCE, actor_tint_fallback_source
from native_archive_overlay import ARCHIVE_FALLBACKS, archive_fallback_source
from native_bitfield_exceptions_overlay import bitfield_exception_fallback_sources
from native_bitfield_overlay import bitfield_fallback_source
from native_camera_draw_overlay import RING_FALLBACK, RING_SOURCE, camera_ring_fallback_source
from native_card_selector_overlay import CARD_FALLBACKS, SELECTOR_SOURCE, card_fallback_source
from native_dialogue_render_overlay import SHOP_STOCK_FALLBACKS, shop_stock_fallback_source
from native_dol_dialogue import DIALOGUE_GETTERS, HEADER as DIALOGUE_HEADER, dialogue_init_fallback
from native_dol_menu_init import menu_init_fallback
from native_dol_records_overlay import config_row_fallback
from native_float_abi_overlay import float_abi_fallback_source
from native_gx_fallbacks import PIPE as GX_PIPE, code_only as gx_code_only, rewrite as gx_rewrite
from native_heap_fallbacks import NAME as HEAP_FALLBACK, heap_fallback_sources
from native_link_ownership import native_fallback_ownership
from native_map_decor_overlay import FALLBACKS as MAP_DECOR_FALLBACKS, map_decor_fallback_source
from native_menu_lists_overlay import MENU_LIST_FALLBACKS, MENU_LIST_SOURCE, SCROLLBAR_FALLBACKS, menu_list_fallback_source
from native_odr_overlay import odr_fallback_source, scan_fallback_needed_members
from native_port_overlay import MEMORY_RANGES
from native_remaining_ui_overlay import (
    SHOP_ITEM_WIDGET_FALLBACKS,
    SHOP_ITEM_WIDGET_SOURCE,
    shop_item_widget_fallback_source,
)
from native_resource_fallbacks import (
    CONSOLE_STATICS as RESOURCE_CONSOLE_STATICS,
    NATIVE_BODIES as RESOURCE_FALLBACKS,
    resource_fallback_sources,
)
from native_resource_overlay import WAVE_FALLBACK, WAVE_SOURCE, wave_fallback_source
from native_roster_overlay import ROSTER_FALLBACK, ROSTER_SOURCE, roster_fallback_source
from native_support_tables_overlay import SUPPORT_FALLBACKS, SUPPORT_SOURCE, support_fallback_source
from native_text_render_overlay import TEXT_DRAW_FALLBACKS, text_draw_fallback_source
from native_thread_types_overlay import THREAD_FALLBACK, THREAD_FALLBACK_PATH, thread_fallback_source
from native_thp_overlay import NATIVE_HEADER as THP_HEADER, PLAYER_HEADER as THP_PLAYER_HEADER, thp_fallback_sources
from public_base_target import Base

ROOT: Path = Path(__file__).resolve().parents[3]
TARGET: str = 'x86_64-w64-windows-gnu'
FALLBACKS_DIR: Path = ROOT / 'public-base/fallbacks'
DEFAULT_SELECTION: Path = FALLBACKS_DIR / 'selection.json'
DEFAULT_CLANG: Path = ROOT / '.tools/llvm-mingw/llvm-mingw-20261117-ucrt-x86_64/bin/clang.exe'
INTRINSICS: Path = ROOT / 'tools/native/fallbacks/native_fallback_intrinsics.h'
CONSOLE_HEAP_LOCK: str = 'fn_8031DD44'
HUNK_HEADER: re.Pattern[str] = re.compile(r'^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@')
PIPE_IMMEDIATE: re.Pattern[str] = re.compile(r'0xcc008000\b|-0x33ff8000\b', re.I)


def detect_clang() -> Path:
    env_bin: str | None = os.environ.get('FE10_LLVM_MINGW_BIN')
    if env_bin:
        candidate: Path = Path(env_bin) / 'clang.exe'
        if candidate.is_file():
            return candidate
    if DEFAULT_CLANG.is_file():
        return DEFAULT_CLANG
    tool_root: Path = ROOT / '.tools/llvm-mingw'
    if tool_root.is_dir():
        found: list[Path] = sorted(tool_root.glob('*/bin/clang.exe'))
        if found:
            return found[-1]
    return DEFAULT_CLANG


def write_json(path: Path, data: object) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


def apply_unified_patch(source: str, patch_text: str, label: str) -> str:
    """Apply a unified diff strictly in memory, raising ValueError on any context mismatch."""
    src_lines: list[str] = source.replace('\r\n', '\n').splitlines(keepends=True)
    patch_lines: list[str] = patch_text.replace('\r\n', '\n').splitlines(keepends=True)
    out: list[str] = []
    src_index: int = 0
    i: int = 0
    hunks: int = 0

    while i < len(patch_lines):
        line: str = patch_lines[i]
        if line.startswith(('--- ', '+++ ')):
            i += 1
            continue
        match: re.Match[str] | None = HUNK_HEADER.match(line)
        if not match:
            i += 1
            continue
        hunks += 1
        old_start: int = int(match.group(1))
        old_count: int = int(match.group(2)) if match.group(2) is not None else 1
        new_count: int = int(match.group(4)) if match.group(4) is not None else 1
        target_index: int = old_start - 1 if old_count > 0 else old_start
        if target_index < src_index or target_index > len(src_lines):
            raise ValueError(f'{label}: hunk {hunks} starts out of range at line {old_start}')
        out.extend(src_lines[src_index:target_index])
        src_index = target_index
        i += 1

        seen_old: int = 0
        seen_new: int = 0
        while i < len(patch_lines) and (seen_old < old_count or seen_new < new_count):
            hline: str = patch_lines[i]
            if hline.startswith('\\ No newline at end of file'):
                i += 1
                continue
            if not hline:
                raise ValueError(f'{label}: unexpected empty line in hunk {hunks}')
            tag: str = hline[0]
            body: str = hline[1:]
            if tag == ' ':
                if src_index >= len(src_lines) or src_lines[src_index] != body:
                    raise ValueError(f'{label}: context mismatch in hunk {hunks} at line {src_index + 1}')
                out.append(src_lines[src_index])
                src_index += 1
                seen_old += 1
                seen_new += 1
            elif tag == '-':
                if src_index >= len(src_lines) or src_lines[src_index] != body:
                    raise ValueError(f'{label}: removal mismatch in hunk {hunks} at line {src_index + 1}')
                src_index += 1
                seen_old += 1
            elif tag == '+':
                out.append(body)
                seen_new += 1
            else:
                raise ValueError(f'{label}: unexpected diff tag {tag!r} in hunk {hunks}')
            i += 1
        if i < len(patch_lines) and patch_lines[i].startswith('\\ No newline at end of file'):
            if out and out[-1].endswith('\n'):
                out[-1] = out[-1][:-1]
            i += 1
        if seen_old != old_count or seen_new != new_count:
            raise ValueError(f'{label}: incomplete hunk {hunks}')

    if hunks == 0:
        raise ValueError(f'{label}: patch contains no hunks')
    out.extend(src_lines[src_index:])
    return ''.join(out)


def stage(row: dict[str, str], out: Path, tree: Path, selection_dir: Path) -> dict[str, object]:
    name: str = row['name']
    origin: str = row['origin']
    rel_path: str = row['path']
    patch_rel: str | None = row.get('patch')
    patch_path: Path | None = None

    if origin.startswith('public:'):
        origin_path: Path = tree / rel_path
        if not origin_path.is_file():
            raise ValueError(f'{name}: upstream file not found: {origin_path}')
        text: str = origin_path.read_text(encoding='utf-8').replace('\r\n', '\n')
        cpp: bool = origin_path.suffix in ('.cpp', '.cp')
        if patch_rel:
            patch_path = selection_dir / 'patches' / patch_rel
            if not patch_path.is_file():
                raise ValueError(f'{name}: patch file not found: {patch_path}')
            text = apply_unified_patch(text, patch_path.read_text(encoding='utf-8'), f'{name} ({patch_rel})')
            source: Path = out / 'src/ported' / (name + origin_path.suffix)
        else:
            source = out / 'src/public' / origin_path.relative_to(tree)
    elif origin == 'local':
        origin_path = selection_dir / 'sources' / rel_path
        if not origin_path.is_file():
            raise ValueError(f'{name}: local fallback source not found: {origin_path}')
        text = origin_path.read_text(encoding='utf-8').replace('\r\n', '\n')
        cpp = origin_path.suffix in ('.cpp', '.cp')
        source = out / 'src/local' / origin_path.name
    else:
        raise ValueError(f'{name}: unsupported fallback origin {origin!r}')

    if not source.exists():
        source.parent.mkdir(parents=True, exist_ok=True)
        source.write_text(text, encoding='utf-8', newline='\n')
    return {
        'name': name,
        'origin': origin,
        'original': str(origin_path),
        'patch': str(patch_path) if patch_path else None,
        'source': str(source),
        'language': 'c++' if cpp else 'c',
    }


def pipe_immediates(objdump: Path, obj: Path) -> int:
    text: str = subprocess.run(
        [str(objdump), '-d', '--no-show-raw-insn', str(obj)],
        check=True, capture_output=True, text=True, encoding='utf-8', timeout=30,
    ).stdout
    return len(PIPE_IMMEDIATE.findall(text))


def undefined_symbols(nm: Path, obj: Path) -> set[str]:
    output: str = subprocess.run(
        [str(nm), '--undefined-only', '--format=posix', str(obj)],
        check=True, capture_output=True, text=True, encoding='utf-8', timeout=30,
    ).stdout
    return {fields[0] for line in output.splitlines() if (fields := line.split())}


def compile_source(
    entries: list[dict[str, object]],
    out: Path,
    tree: Path,
    clang: Path,
    nm: Path,
    objdump: Path,
    apply_odr: bool = False,
    needed_members: dict[str, set[str]] | None = None,
) -> list[dict[str, object]]:
    entry: dict[str, object] = entries[0]
    source = Path(str(entry['source']))
    target: Path = out / 'obj' / (str(entry['name']) + '.obj')
    language: str = str(entry['language'])
    command: list[str] = [
        str(clang), f'--target={TARGET}', '-x', language,
        '-std=gnu++17' if language == 'c++' else '-std=gnu99',
        '-fno-builtin', '-DFE10_NONMATCHING', '-DTARGET_PC=1', '-include', str(PRELUDE),
        '-include', str(INTRINSICS),
        '-iquote', str(Path(str(entry['original'])).parent), '-I', str(tree / 'src'),
    ]
    overlay: str | None = entry.get('native_port_overlay')  # type: ignore[assignment]
    if overlay:
        command += [
            '-ivfsoverlay', overlay, '-include', str(MEMORY_RANGES),
            '-I', str(MEMORY_RANGES.parent), '-DFE10_NATIVE_POINTER_SLOTS',
        ]
    command += ['-ferror-limit=0', '-fno-color-diagnostics', '-c', str(source), '-o', str(target)]
    if apply_odr and language == 'c++':
        odr_updated: str | None = odr_fallback_source(command, source, tree, needed_members=needed_members)
        if odr_updated is not None:
            odr_source: Path = out / 'src/odr' / source.relative_to(out / 'src')
            odr_source.parent.mkdir(parents=True, exist_ok=True)
            odr_source.write_text(odr_updated, encoding='utf-8', newline='\n')
            command = [str(odr_source) if part == str(source) else part for part in command]
            source = odr_source
            for row in entries:
                row['source'] = str(odr_source)
    build = subprocess.run(command, cwd=tree, capture_output=True, encoding='utf-8', errors='replace', timeout=90)
    log: Path = out / 'logs' / (str(entry['name']) + '.log')
    log.write_text(build.stdout + build.stderr, encoding='utf-8')
    results: list[dict[str, object]] = [
        dict(row, command=command, status='compile_error', log=str(log)) for row in entries
    ]
    if build.returncode == 0 and target.is_file():
        symbols = subprocess.run(
            [str(nm), '--defined-only', '--extern-only', '--format=posix', str(target)],
            check=True, capture_output=True, text=True, timeout=30,
        )
        exports: dict[str, str] = {
            fields[0]: fields[1] for line in symbols.stdout.splitlines() if len(fields := line.split()) >= 2
        }
        immediates: int = pipe_immediates(objdump, target)
        names: set[str] = {str(row['name']) for row in entries}
        undefs: set[str] | None = None
        if overlay and (names & (set(RESOURCE_FALLBACKS) | {HEAP_FALLBACK})):
            undefs = undefined_symbols(nm, target)
        for result in results:
            sym_name: str = str(result['name'])
            status: str = 'ok' if exports.get(sym_name) in ('T', 'W') else 'symbol_missing'
            if status == 'ok' and immediates:
                status = 'gx_pipe_error'
            if status == 'ok' and undefs is not None:
                if sym_name in RESOURCE_FALLBACKS and (RESOURCE_CONSOLE_STATICS & undefs):
                    status = 'console_static_error'
                elif sym_name == HEAP_FALLBACK and CONSOLE_HEAP_LOCK in undefs:
                    status = 'console_lock_error'
            result.update(
                status=status,
                object=str(target),
                pipe_immediates=immediates,
                extra_symbols=sorted(exports.keys() - names),
            )
    return results


def build_native_edits(overlay: Path | None, tree: Path) -> tuple[dict[str, Callable[[str], str]], bool, bool]:
    if not overlay:
        return {}, False, False
    overlay_files: list[dict[str, str]] = json.loads(overlay.read_bytes())['roots']
    overlay_names: list[str] = [row['name'] for row in overlay_files]
    shop_stock: bool = any(
        '#include "native_shop_scene.h"' in Path(row['external-contents']).read_text(encoding='utf-8')
        for row in overlay_files if row['name'].endswith('/rI_801DD7D4/fn_80205778.cpp')
    )
    native_edits: dict[str, Callable[[str], str]] = {
        name: edit for name, path, edit in (
            (WAVE_FALLBACK, WAVE_SOURCE, wave_fallback_source),
            (ROSTER_FALLBACK, ROSTER_SOURCE, roster_fallback_source),
            (ACTOR_TINT_FALLBACK, ACTOR_TINT_SOURCE, actor_tint_fallback_source),
            (THREAD_FALLBACK, THREAD_FALLBACK_PATH, thread_fallback_source),
        ) if any(overlay_name.endswith('/' + path.as_posix()) for overlay_name in overlay_names)
    }
    if any(
        '#include "native_dol_records.h"' in Path(row['external-contents']).read_text(encoding='utf-8')
        for row in overlay_files if row['name'].endswith('/rF_8017F400/fn_8018732C.cpp')
    ):
        native_edits['fn_801875CC'] = config_row_fallback
    native_edits['fn_8004B870'] = menu_init_fallback
    native_edits.update(resource_fallback_sources())
    native_edits.update(heap_fallback_sources(tree))
    native_edits.update(bitfield_exception_fallback_sources())
    if any(
        DIALOGUE_HEADER in Path(row['external-contents']).read_text(encoding='utf-8')
        for row in overlay_files if row['name'].endswith('/' + DIALOGUE_GETTERS.as_posix())
    ):
        native_edits['fn_8006C19C'] = dialogue_init_fallback
    if any(
        '#include "camera_ring_proc.h"' in Path(row['external-contents']).read_text(encoding='utf-8')
        for row in overlay_files if row['name'].endswith('/' + RING_SOURCE.as_posix())
    ):
        native_edits[RING_FALLBACK] = camera_ring_fallback_source
    menu_lists: bool = any(
        row['name'].endswith('/' + MENU_LIST_SOURCE.as_posix())
        and '#include "native_menu_lists.h"' in Path(row['external-contents']).read_text(encoding='utf-8')
        for row in overlay_files
    )
    if menu_lists:
        for name in (*MENU_LIST_FALLBACKS, *SCROLLBAR_FALLBACKS):
            native_edits.setdefault(name, lambda source: source)
    for path_str, header, names, adapt in (
        (SELECTOR_SOURCE.as_posix(), 'native_card_selector.h', CARD_FALLBACKS, card_fallback_source),
        ('src/game/rR_80175E5C/fn_80175E7C.cpp', 'native_text_draw_proc.h',
         TEXT_DRAW_FALLBACKS, text_draw_fallback_source),
        ('src/game/auto/801C0000/fn_801C9FC4.c', 'map_decor_loader.inc',
         MAP_DECOR_FALLBACKS, map_decor_fallback_source),
        (SUPPORT_SOURCE.as_posix(), 'native_support_tables.h', SUPPORT_FALLBACKS, support_fallback_source),
    ):
        if any(
            f'#include "{header}"' in Path(row['external-contents']).read_text(encoding='utf-8')
            for row in overlay_files if row['name'].endswith('/' + path_str)
        ):
            native_edits.update({name: partial(adapt, name) for name in names})
    if any(
        THP_HEADER in Path(row['external-contents']).read_text(encoding='utf-8')
        for row in overlay_files if row['name'].endswith('/' + THP_PLAYER_HEADER.as_posix())
    ):
        native_edits.update(thp_fallback_sources())
    for row in overlay_files:
        if row['name'].endswith('/' + SHOP_ITEM_WIDGET_SOURCE.as_posix()):
            widget_source: str = Path(row['external-contents']).read_text(encoding='utf-8')
            if '#include "shop_selected_item_widget.h"' in widget_source:
                native_edits.update({
                    name: partial(shop_item_widget_fallback_source, name)
                    for name in SHOP_ITEM_WIDGET_FALLBACKS
                })
            break
    return native_edits, shop_stock, menu_lists


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--selection', type=Path, default=DEFAULT_SELECTION,
                        help='fallback selection manifest (default: public-base/fallbacks/selection.json)')
    parser.add_argument('--tree', type=Path, default=TREE)
    parser.add_argument('--clang', type=Path, default=detect_clang())
    parser.add_argument('--native-port-overlay', '--native-archive-overlay', type=Path,
                        help='VFS overlay from the native source compile')
    parser.add_argument('--out', type=Path, required=True, help='new directory under .local/')
    parser.add_argument('--jobs', type=int, default=min(8, os.cpu_count() or 1))
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error('--jobs must be positive')
    out: Path = args.out.resolve()
    tree: Path = args.tree.resolve()
    clang: Path = args.clang.resolve()
    selection_path: Path = args.selection.resolve(strict=True)
    selection_dir: Path = selection_path.parent
    if out == ROOT / '.local' or not out.is_relative_to(ROOT / '.local') or out.is_relative_to(tree):
        parser.error('--out must be a new .local directory outside the reference tree')
    nm: Path = clang.with_name('llvm-nm.exe')
    objdump: Path = clang.with_name('llvm-objdump.exe')
    if not nm.is_file():
        parser.error(f'{nm} is required to verify the generated symbols')
    if not objdump.is_file():
        parser.error(f'{objdump} is required to verify no GX pipe addresses remain')
    overlay: Path | None = args.native_port_overlay.resolve(strict=True) if args.native_port_overlay else None
    native_edits, shop_stock, menu_lists = build_native_edits(overlay, tree)
    version: str = subprocess.run(
        [str(clang), '--version'], check=True, capture_output=True, text=True,
    ).stdout.splitlines()[0]

    rows: list[dict[str, str]] = json.loads(selection_path.read_bytes())
    base: Base = Base.read(tree)
    expected: set[str] = {name for address, name in base.names.items() if address in base.game and name not in base.exact}
    actual: list[str] = [row['name'] for row in rows]
    if len(actual) != len(expected) or set(actual) != expected:
        parser.error('the fallback selection does not cover exactly the current gaps in revision 1')

    out.mkdir(parents=True, exist_ok=False)
    for folder in ('src', 'obj', 'logs'):
        (out / folder).mkdir()

    entries: list[dict[str, object]] = []
    failures: list[dict[str, object]] = []
    for row in rows:
        try:
            entry: dict[str, object] = stage(row, out, tree, selection_dir)
            name: str = str(entry['name'])
            source = Path(str(entry['source']))
            original_content: str = source.read_text(encoding='utf-8')
            content: str = original_content
            needs_overlay: bool = False
            if overlay:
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
                content = bitfield_fallback_source(
                    content, name, tree=tree, directory=Path(str(entry['original'])).parent
                )
            if re.search(GX_PIPE, gx_code_only(content)):
                content, stores = gx_rewrite(content)
                entry['gx_pipe_stores'] = stores
            if needs_overlay or content != original_content:
                patched: Path = out / 'src/native' / source.relative_to(out / 'src')
                patched.parent.mkdir(parents=True, exist_ok=True)
                patched.write_text(content, encoding='utf-8', newline='\n')
                entry['source'] = str(patched)
                if needs_overlay and overlay:
                    entry['native_port_overlay'] = str(overlay)
            entries.append(entry)
        except ValueError as exc:
            failures.append({'name': row['name'], 'origin': row['origin'], 'status': 'prepare_error', 'error': str(exc)})

    needed_members: dict[str, set[str]] = scan_fallback_needed_members(tree) if overlay else {}
    grouped: dict[str, list[dict[str, object]]] = {}
    for entry in entries:
        grouped.setdefault(str(entry['source']), []).append(entry)
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        units: list[list[dict[str, object]]] = list(
            pool.map(
                lambda group: compile_source(
                    group, out, tree, clang, nm, objdump,
                    apply_odr=bool(overlay), needed_members=needed_members,
                ),
                grouped.values(),
            )
        )
    built: list[dict[str, object]] = [row for unit in units for row in unit]
    results: list[dict[str, object]] = sorted([*built, *failures], key=lambda row: str(row['name']))
    counts: Counter[str] = Counter(str(row['status']) for row in results)
    by_origin: dict[str, dict[str, int]] = {
        origin: dict(Counter(str(row['status']) for row in results if row['origin'] == origin))
        for origin in sorted({str(row['origin']) for row in results})
    }
    owners: dict[str, set[str]] = {}
    objects_with_pipe: list[str] = []
    for unit in units:
        for row in unit:
            if row.get('pipe_immediates'):
                objects_with_pipe.append(Path(str(row['object'])).name)
            if row['status'] == 'ok':
                for sym in (str(row['name']), *row['extra_symbols']):  # type: ignore[misc]
                    owners.setdefault(sym, set()).add(Path(str(row['object'])).name)
    write_json(
        out / 'compile_commands.json',
        [{'directory': str(tree), 'file': unit[0]['source'], 'arguments': unit[0]['command']} for unit in units],
    )
    write_json(out / 'manifest.json', results)
    write_json(
        out / 'duplicate-exports.json',
        {name: sorted(objects) for name, objects in sorted(owners.items()) if len(objects) > 1},
    )
    write_json(
        out / 'summary.json',
        {
            'clang': version,
            'target': TARGET,
            'revision': 1,
            'total': len(results),
            'translation_units': len(units),
            'counts': dict(counts),
            'by_origin': by_origin,
            'gx_pipe_rewritten': sum(1 for row in results if row.get('gx_pipe_stores')),
            'objects_with_pipe_address': sorted(set(objects_with_pipe)),
        },
    )
    print(f'{len(results)} functions, {dict(counts)} -> {out}')
    return 0 if counts == Counter({'ok': len(results)}) else 1


if __name__ == '__main__':
    sys.exit(main())
