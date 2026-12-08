"""Test unit construction, reset and destruction under Windows x64."""

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys


sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import _paths  # noqa: E402,F401
from native_bin import bin_path

ROOT = Path(__file__).resolve().parents[3]
TARGET = 'x86_64-w64-windows-gnu'


def symbols(nm: Path, objects: list[Path], option: str) -> set[str]:
    output = subprocess.check_output(
        [nm, option, '--extern-only', '--format=posix', *objects], encoding='utf-8')
    return {parts[0] for line in output.splitlines() if len(parts := line.split()) >= 2}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sources', type=Path, required=True, help='Native source compilation report')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    sources, out = args.sources.resolve(), args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    summary = json.loads((sources / 'summary.json').read_bytes())
    run, = summary['runs']
    if (run['target'] != TARGET or run['errors'] or run['objects_emitted'] != run['units']
            or not summary['emit_objects'] or not summary['native_port']):
        parser.error('expected a successful Windows x64 native object build')
    clang = Path(run['command'][0])
    cxx = clang.with_name('clang++.exe')
    target = f'--target={TARGET}'

    check = out / 'check.obj'
    subprocess.run([cxx, target, '-std=c++17', '-UNDEBUG', '-I', Path(summary['tree']) / 'src',
                    '-I', ROOT / 'native-port', '-ivfsoverlay', sources / 'native-overlay.json',
                    '-c', ROOT / 'tools/native/checks/check_native_unit_construction.cpp', '-o', check], check=True)
    objects = [check]
    for source in ('array_runtime.cpp', 'pointer_slots.c'):
        obj = out / Path(source).with_suffix('.obj')
        subprocess.run([clang, target, '-c', ROOT / 'native-port' / source, '-o', obj], check=True)
        objects.append(obj)

    game = sources / 'objects' / TARGET / 'src/game'
    objects.extend(game / path for path in (
        'rB_8002E1C4/fn_8002E1C4.c.obj',
        'rH_80112B48/fn_8012C5D8.cpp.obj',
        'rH_80112B48/fn_8012E264.cpp.obj',
        'rH_80112B48/fn_80121E3C.cpp.obj',
        'rH_80112B48/fn_801223E0.cpp.obj',
        'rH_80112B48/fn_8011B32C.cpp.obj',
        'auto/80100000/fn_80106DD0.c.obj',
        'auto/80100000/fn_8010B23C.c.obj',
        'auto/80100000/fn_8010DF10.c.obj',
        'auto/80110000/fn_80111B34.c.obj',
        'auto/80110000/fn_80111C24.c.obj',
        'rP_80105B04/fn_8010889C.cpp.obj',
        'rP_80105B04/fn_8010DB48.cpp.obj',
        'rP_80105B04/fn_80110D38.cpp.obj',
    ))

    nm = clang.with_name('llvm-nm.exe')
    unresolved = symbols(nm, objects, '--undefined-only') - symbols(nm, objects, '--defined-only')
    fixtures = []
    for name in sorted(unresolved):
        if re.fullmatch(r'lbl_[0-9A-F]{8}', name):
            fixtures.append(f'_Alignas(16) unsigned char {name}[256];')
        elif re.fullmatch(r'fn_[0-9A-F]{8}', name):
            fixtures.append(f'void {name}(void) {{ __builtin_trap(); }}')
    fixture = out / 'fixture.c'
    fixture.write_text('\n'.join(fixtures) + '\n', encoding='utf-8')
    fixture_obj = out / 'fixture.obj'
    subprocess.run([clang, target, '-c', fixture, '-o', fixture_obj], check=True)
    exe = bin_path('check.exe')
    subprocess.run([cxx, target, '-fuse-ld=lld', '-static', '-Wl,--wrap=fn_80111C24',
                    *objects, fixture_obj, '-o', exe], check=True)
    subprocess.run([exe], check=True, timeout=30)


if __name__ == '__main__':
    main()
