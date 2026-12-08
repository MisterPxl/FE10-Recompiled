"""Build and run the Windows probe of the save data on the native layout (tools/native/overlays/native_save_overlay.py).

The save sources are taken from the native overlay of the tree, compiled with the flags of the native build,
and linked with native-port/windows_nand.c on a fresh NAND root under the report directory. fn_801E74CC is
cut out of its overlaid file, whose other functions need most of the game.
"""

import argparse
from pathlib import Path
import shutil
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import _paths  # noqa: E402,F401
from native_bin import bin_path
from native_port_overlay import MEMORY_RANGES, create_overlay

ROOT = Path(__file__).resolve().parents[3]
NATIVE = ROOT / 'native-port'
PRELUDE = ROOT / 'tools/native/native_port_prelude.h'
TARGET = 'x86_64-w64-windows-gnu'

SAVE_SOURCES = [
    'src/game/rS_8023FD30/fn_80245104.cpp',
    'src/game/rS_8023FD30/fn_80244D90.cpp',
    'src/game/rS_8023FD30/fn_80245888.cpp',
    'src/game/rS_8023FD30/fn_802479A8.cpp',
    'src/game/rS_8023FD30/fn_80248CCC.c',
    'src/game/rS_8023FD30/fn_8024953C.cpp',
    'src/game/auto/80080000/fn_8008A1A0.c',
    'src/game/auto/80080000/fn_8008A5AC.c',
    'src/game/auto/80080000/fn_8008A43C.c',
    'src/game/auto/80080000/fn_8008A780.c',
    'src/game/auto/80080000/fn_8008A48C.c',
]
CPP_SOURCES = {'src/game/rS_8023FD30/fn_80248CCC.c'}
CONVERSATIONS = 'src/game/rI_801DD7D4/fn_801E75B0.cpp'


def conversation_unit(source: str) -> str:
    start = source.index('extern char lbl_8036EE94[];')
    body = source.index('\nvoid fn_801E74CC(void) {', start)
    end = source.index('\n}\n', body) + 3
    return '#include "game/rI_801DD7D4/types.h"\nextern "C" {\n' + source[start:end] + '}\n'


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--clang', type=Path, required=True, help='LLVM-MinGW clang.exe')
    parser.add_argument('--tree', type=Path, default=ROOT / '.local/retarget/rd-rev1')
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()

    tree = args.tree.resolve()
    report = args.report.resolve()
    report.mkdir(parents=True, exist_ok=True)
    objects = report / 'obj'
    objects.mkdir(exist_ok=True)
    nand = report / 'nand'
    if nand.exists():
        shutil.rmtree(nand)
    clang = str(args.clang.resolve())

    overlay, patched = create_overlay(tree, report)
    game_flags = [f'--target={TARGET}', '-nostdinc', '-fno-builtin', '-Iinclude', '-Isrc', '-include', str(PRELUDE),
                  '-DTARGET_PC=1', '-ivfsoverlay', str(overlay), '-include', str(MEMORY_RANGES),
                  '-I', str(MEMORY_RANGES.parent), '-DFE10_NATIVE_POINTER_SLOTS', '-O1', '-g', '-c']
    linked = []
    for source in SAVE_SOURCES:
        cpp = source.endswith('.cpp') or source in CPP_SOURCES
        language = ['--language=c++', '--std=c++98'] if cpp else ['--language=c', '--std=c99']
        output = objects / (Path(source).name + '.obj')
        subprocess.run([clang, *game_flags, *language, source, '-o', str(output)], cwd=tree, check=True)
        linked.append(output)
    unit = report / 'fn_801E74CC.cpp'
    unit.write_text(conversation_unit(patched[CONVERSATIONS].read_text(encoding='utf-8')), encoding='utf-8')
    output = objects / 'fn_801E74CC.obj'
    subprocess.run([clang, *game_flags, '--language=c++', '--std=c++98', str(unit), '-o', str(output)],
                   cwd=tree, check=True)
    linked.append(output)

    exe = bin_path('check-save.exe')
    subprocess.run([
        clang, f'--target={TARGET}', '-O1', '-g', '-Wall', '-Wextra', '-fuse-ld=lld', '-I', str(NATIVE),
        str(ROOT / 'tools/native/checks/check_native_save.cpp'), '-x', 'c', str(NATIVE / 'windows_nand.c'),
        str(NATIVE / 'pointer_slots.c'), '-x', 'none', *map(str, linked), '-o', str(exe),
    ], check=True)
    result = subprocess.run([exe, str(nand)], capture_output=True, text=True, errors='replace', timeout=120)
    text = result.stdout + result.stderr + ('PASS\n' if result.returncode == 0 else 'FAILED\n')
    (report / 'run.log').write_text(text, encoding='utf-8')
    print(text, end='')
    if result.returncode != 0:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
