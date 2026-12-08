"""Derive a fallback lot whose native fallbacks follow the current overlay of the native compile.

tools/native/fallbacks/native_fallbacks.py alone does not rebuild a complete lot: many fallbacks of the current lot were patched
by hand in successive copies, and a fresh run fails on them. This tool keeps the current lot and takes from a fresh
run only what that run gets right with the current overlay:

- a fallback that the fresh run compiled with the overlay (a native edit of native_fallbacks.py applied, such as
  the THP player's Open and Prepare) and whose source differs from the current lot's: its source, object and
  command come from the fresh run;
- every other fallback that the current lot compiled with an overlay is recompiled from its own source against
  the new overlay; if that fails, its previous object stays and the failure is reported.

The fresh run is made beforehand with
    native_fallbacks.py --native-port-overlay <compile>/native-overlay.json --out <fresh lot>
and its own compile errors do not matter. The result goes into refresh.json of the new lot.
"""

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import _paths  # noqa: E402,F401
from _paths import remap_moved_tool_paths  # noqa: E402
from native_compile_public import TREE
from native_gx_fallbacks import copy_lot


def text_of(path: str) -> str | None:
    file = Path(path)
    return file.read_text(encoding='utf-8') if file.is_file() else None


def normalized(text: str | None) -> str | None:
    return None if text is None else ''.join(text.split())


def with_overlay(command: list[str], overlay: str) -> list[str]:
    result: list[str] = list(command)
    for index, argument in enumerate(result[:-1]):
        if argument == '-ivfsoverlay':
            result[index + 1] = overlay
    return result


def adopt(entry: dict, fresh: dict, fresh_lot: Path, lot: Path) -> None:
    fresh_source = Path(fresh['source'])
    source = lot / fresh_source.relative_to(fresh_lot)
    source.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(fresh_source, source)
    obj = Path(entry['object'])
    shutil.copyfile(fresh['object'], obj)
    spellings = ((str(fresh_lot), str(lot)), (fresh_lot.as_posix(), lot.as_posix()))
    command: list[str] = []
    for argument in fresh['command']:
        for before, after in spellings:
            argument = argument.replace(before, after)
        command.append(argument)
    for key in ('origin', 'original', 'workshop_unit', 'source_override', 'language', 'extra_symbols'):
        if key in fresh:
            entry[key] = fresh[key]
    entry.update(source=str(source), command=command, native_port_overlay=fresh['native_port_overlay'],
                 status='ok', refreshed='fresh')


def recompile(entry: dict, overlay: str) -> int:
    obj = Path(entry['object'])
    backup = obj.with_suffix('.obj.previous')
    shutil.copyfile(obj, backup)
    command = with_overlay(remap_moved_tool_paths(entry['command']), overlay)
    result = subprocess.run(command, cwd=TREE, capture_output=True, text=True, encoding='utf-8', errors='replace')
    Path(entry['log']).write_text(result.stdout + result.stderr, encoding='utf-8')
    if result.returncode == 0 and obj.is_file():
        backup.unlink()
        entry.update(command=command, native_port_overlay=overlay, refreshed='overlay')
    else:
        shutil.move(backup, obj)
        entry['refreshed'] = 'overlay_failed'
    return result.returncode


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-lot', type=Path, required=True, help='current lot')
    parser.add_argument('--fresh-lot', type=Path, required=True, help='native_fallbacks.py run on the current overlay')
    parser.add_argument('--lot', type=Path, required=True, help='new lot directory (must not exist)')
    args = parser.parse_args()
    old, fresh_lot, new = args.source_lot.resolve(), args.fresh_lot.resolve(), args.lot.resolve()
    if new.exists():
        parser.error(f'{new} already exists, use a fresh lot name')
    fresh_entries: dict[str, dict] = {row['name']: row for row in
                                      json.loads((fresh_lot / 'manifest.json').read_text(encoding='utf-8'))}
    overlays: set[str] = {row['native_port_overlay'] for row in fresh_entries.values() if row.get('native_port_overlay')}
    if len(overlays) != 1:
        parser.error(f'the fresh lot must use exactly one overlay, not {sorted(overlays)}')
    overlay: str = overlays.pop()
    copy_lot(old, new)
    manifest: list[dict] = json.loads((new / 'manifest.json').read_text(encoding='utf-8'))
    report: list[dict] = []
    for entry in manifest:
        fresh = fresh_entries.get(entry['name'])
        if (fresh and fresh['status'] == 'ok' and fresh.get('native_port_overlay')
                and normalized(text_of(fresh['source'])) != normalized(text_of(entry['source']))):
            adopt(entry, fresh, fresh_lot, new)
            report.append({'name': entry['name'], 'refreshed': 'fresh'})
        elif entry.get('native_port_overlay'):
            code = recompile(entry, overlay)
            report.append({'name': entry['name'], 'refreshed': entry['refreshed'], 'compile': code})
    (new / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    summary = {'source_lot': old.name, 'fresh_lot': fresh_lot.name, 'lot': new.name, 'overlay': overlay,
               'entries': report}
    (new / 'refresh.json').write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8')
    for row in report:
        print(f"{row['name']}: {row['refreshed']}")
    failed: list[str] = [row['name'] for row in report if row['refreshed'] == 'overlay_failed']
    print(f"{sum(row['refreshed'] == 'fresh' for row in report)} taken from the fresh run, "
          f"{sum(row['refreshed'] == 'overlay' for row in report)} recompiled on the new overlay, {len(failed)} kept")
    return 0


if __name__ == '__main__':
    sys.exit(main())
