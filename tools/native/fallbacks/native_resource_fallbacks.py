"""Native versions of the archive manager's unloading fallbacks, and a fallback lot derived with them.

fn_8023CD24 (unload a heap group), fn_8023E264 and fn_8023E8EC (evict the unreferenced entries of list A
or B) are precompiled from workshop sources. Those address the manager's statics from lbl_80425478 at the
console offsets, with the console entry layout; in the native link that label is zero-filled storage, so
the lock's table pointer is null (docs/porting-notes.md, section 9.5).
The native bodies are in native-port/windows_resource.h. Under TARGET_PC each fallback source becomes a
call to them; the workshop source stays in the #else branch.

native_fallbacks.py applies resource_fallback_sources() when it builds a lot. This script derives a lot
from an existing one: it copies the lot, rewrites these three sources and recompiles their objects with
the flags native_fallbacks.py gives the sources it adapts.
"""

import argparse
from collections.abc import Callable
import json
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import _paths  # noqa: E402,F401
from _paths import remap_moved_tool_paths  # noqa: E402

ROOT: Path = Path(__file__).resolve().parents[3]
NATIVE: Path = ROOT / 'native-port'
MEMORY_RANGES: Path = NATIVE / 'memory_ranges.h'
NM: Path = ROOT / '.tools/llvm-mingw/llvm-mingw-20261117-ucrt-x86_64/bin/llvm-nm.exe'
HEADER: str = '#include "windows_resource.h"'
CONSOLE_STATICS: set[str] = {'lbl_80425478', 'lbl_80425490', 'lbl_8042549C'}

# Fallback name: (signature in the workshop source, native definition).
NATIVE_BODIES: dict[str, tuple[str, str]] = {
    'fn_8023CD24': ('void fn_8023CD24(signed char unit) {',
                    'void fn_8023CD24(signed char unit) { fe10_resource_unload_group(unit); }'),
    'fn_8023E264': ('extern "C" void fn_8023E264(int unit, int mode) {',
                    'extern "C" void fn_8023E264(int unit, int mode) { fe10_resource_evict(fe10_fe_sA, unit, mode); }'),
    'fn_8023E8EC': ('extern "C" void fn_8023E8EC(int unit, int mode) {',
                    'extern "C" void fn_8023E8EC(int unit, int mode) { fe10_resource_evict(fe10_fe_sB, unit, mode); }'),
}


def resource_fallback_source(name: str, source: str) -> str:
    signature, native = NATIVE_BODIES[name]
    if source.count(signature) != 1:
        raise ValueError(f'{name}: resource fallback edit no longer applies to {signature!r}')
    return f'#if TARGET_PC\n{HEADER}\n{native}\n#else\n{source}\n#endif\n'


def resource_fallback_sources() -> dict[str, Callable[[str], str]]:
    return {name: (lambda source, name=name: resource_fallback_source(name, source)) for name in NATIVE_BODIES}


def native_command(command: list[str], source: Path, overlay: Path) -> list[str]:
    """The recorded command with the flags native_fallbacks.compile_source adds for an adapted source."""
    command = remap_moved_tool_paths(command)
    position = command.index('-ferror-limit=0')
    extra = ['-ivfsoverlay', str(overlay), '-include', str(MEMORY_RANGES), '-I', str(NATIVE),
             '-DFE10_NATIVE_POINTER_SLOTS']
    compiled = command.index('-c')
    result = [*command[:position], *extra, *command[position:]]
    result[compiled + len(extra) + 1] = str(source)
    return result


def defined_symbols(obj: Path) -> dict[str, str]:
    output = subprocess.run([str(NM), '--defined-only', '--extern-only', '--format=posix', str(obj)],
                            check=True, capture_output=True, text=True).stdout
    return {fields[0]: fields[1] for line in output.splitlines() if len(fields := line.split()) >= 2}


def undefined_symbols(obj: Path) -> set[str]:
    output = subprocess.run([str(NM), '--undefined-only', '--format=posix', str(obj)],
                            check=True, capture_output=True, text=True).stdout
    return {fields[0] for line in output.splitlines() if (fields := line.split())}


def main() -> int:
    from native_gx_fallbacks import copy_lot

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-lot', type=Path, required=True)
    parser.add_argument('--lot', type=Path, required=True, help='new lot directory (must not exist)')
    parser.add_argument('--native-port-overlay', type=Path, required=True,
                        help='native-overlay.json of the native source compile')
    args = parser.parse_args()
    old: Path = args.source_lot.resolve()
    new: Path = args.lot.resolve()
    overlay: Path = args.native_port_overlay.resolve(strict=True)
    if new.exists():
        parser.error(f'{new} already exists, use a fresh lot name')
    if not new.is_relative_to(ROOT / '.local/native-fallbacks'):
        parser.error('--lot must be under .local/native-fallbacks')
    copy_lot(old, new)
    manifest: list[dict] = json.loads((new / 'manifest.json').read_text(encoding='utf-8'))
    commands: list[dict] = json.loads((new / 'compile_commands.json').read_text(encoding='utf-8'))
    report: list[dict] = []
    for entry in manifest:
        name: str = entry['name']
        if name not in NATIVE_BODIES:
            continue
        source = Path(entry['source'])
        text: str = source.read_text(encoding='utf-8')
        if HEADER in text:
            raise SystemExit(f'{name}: the source lot already has the native version')
        patched = new / 'src/native' / source.relative_to(new / 'src')
        patched.parent.mkdir(parents=True, exist_ok=True)
        patched.write_text(resource_fallback_source(name, text), encoding='utf-8', newline='\n')
        command: list[str] = native_command(entry['command'], patched, overlay)
        result = subprocess.run(command, capture_output=True, text=True, encoding='utf-8', errors='replace')
        Path(entry['log']).write_text(result.stdout + result.stderr, encoding='utf-8')
        obj = Path(entry['object'])
        exports: dict[str, str] = defined_symbols(obj) if result.returncode == 0 else {}
        console_statics: list[str] = sorted(CONSOLE_STATICS & undefined_symbols(obj)) if exports else []
        ok: bool = exports.get(name) in ('T', 'W') and not console_statics
        for unit in commands:
            if unit['file'] == str(source):
                unit.update(file=str(patched), arguments=command)
        entry.update(source=str(patched), command=command, native_port_overlay=str(overlay),
                     status='ok' if ok else 'compile_error', resource_lot=old.name,
                     extra_symbols=sorted(set(exports) - {name}))
        report.append({'name': name, 'compile': result.returncode, 'exported': exports.get(name),
                       'console_statics': console_statics})
    if len(report) != len(NATIVE_BODIES):
        raise SystemExit(f'the source lot has {len(report)} of the {len(NATIVE_BODIES)} resource fallbacks')
    (new / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    (new / 'compile_commands.json').write_text(json.dumps(commands, indent=2) + '\n', encoding='utf-8')
    (new / 'resource.json').write_text(json.dumps({'source_lot': old.name, 'lot': new.name,
                                                   'native_port_overlay': str(overlay), 'rewritten': report},
                                                  indent=2) + '\n', encoding='utf-8')
    for row in report:
        print(f"{row['name']}: compile {row['compile']}, exported {row['exported']}, "
              f"console statics {row['console_statics'] or 'none'}")
    return 0 if all(row['compile'] == 0 and row['exported'] in ('T', 'W') and not row['console_statics']
                    for row in report) else 1


if __name__ == '__main__':
    sys.exit(main())
