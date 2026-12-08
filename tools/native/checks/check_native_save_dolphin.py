"""Build and run the probe that reads a real console save (FE10_US.dat from the user's Dolphin NAND or a Wii) with
the native save code, writes it back and compares the bytes (tools/native/checks/check_native_save_dolphin.cpp).

The save is copied into a fresh NAND root under the report directory; the source file is only read. The game
sources are taken from the native overlay of the tree and compiled with the flags of the native build. Their
calls into the rest of the game that the save path does not reach are left unresolved at link time.
The section tags of the slot stream come from the string pool lbl_80372B4C of the DOL.
"""

import argparse
import shutil
import struct
import subprocess
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import _paths  # noqa: E402,F401
from native_bin import bin_path
from native_port_overlay import MEMORY_RANGES, create_overlay

ROOT = Path(__file__).resolve().parents[3]
NATIVE = ROOT / 'native-port'
PRELUDE = ROOT / 'tools/native/native_port_prelude.h'
TARGET = 'x86_64-w64-windows-gnu'
POOL = 0x80372B4C
POOL_SIZE = 0x134

SOURCES = [
    # File, headers and system block (as in check_native_save.py).
    'src/game/rS_8023FD30/fn_80245104.cpp',
    'src/game/rS_8023FD30/fn_80244D90.cpp',
    'src/game/rS_8023FD30/fn_80245888.cpp',
    'src/game/rS_8023FD30/fn_802479A8.cpp',
    'src/game/rS_8023FD30/fn_80248CCC.c',
    'src/game/rS_8023FD30/fn_8024953C.cpp',
    # Stream methods.
    'src/game/rD_8008E3B4/fn_80089AA8.cpp',
    'src/game/rJ_800799AC/fn_8008A22C.cpp',
    'src/game/rJ_800799AC/fn_8008A37C.cpp',
    'src/game/auto/80080000/fn_8008A1A0.c',
    'src/game/auto/80080000/fn_8008A3D8.c',
    'src/game/auto/80080000/fn_8008A43C.c',
    'src/game/auto/80080000/fn_8008A48C.c',
    'src/game/auto/80080000/fn_8008A5AC.c',
    'src/game/auto/80080000/fn_8008A5C0.c',
    'src/game/auto/80080000/fn_8008A6CC.c',
    'src/game/auto/80080000/fn_8008A71C.c',
    'src/game/auto/80080000/fn_8008A780.c',
    # Slot sections: system data and options, id tables, game data.
    'src/game/auto/80100000/fn_8010940C.c',
    'src/game/rP_80105B04/fn_8010940C.cpp',
    'src/game/auto/80240000/fn_80242BB0.c',
    'src/game/auto/80240000/fn_8024CAD0.c',
    'src/game/rS_8023FD30/fn_8024CB10.cpp',
    'src/game/rS_8023FD30/fn_80242E50.cpp',
    'src/game/rS_8023FD30/fn_80242920.cpp',
    'src/game/rC2_8005259C/fn_80062AE8.cpp',
    'src/game/rC2_8005259C/fn_800601E4.cpp',
    'src/game/rC2_8005259C/fn_80062A7C.cpp',
    'src/game/auto/80100000/fn_8010E890.c',
    'src/game/auto/80100000/fn_8010E914.c',
]
CPP_SOURCES = {'src/game/rS_8023FD30/fn_80248CCC.c'}
CONVERSATIONS = 'src/game/rI_801DD7D4/fn_801E75B0.cpp'


def conversation_unit(source: str) -> str:
    start = source.index('extern char lbl_8036EE94[];')
    body = source.index('\nvoid fn_801E74CC(void) {', start)
    end = source.index('\n}\n', body) + 3
    return '#include "game/rI_801DD7D4/types.h"\nextern "C" {\n' + source[start:end] + '}\n'


def dol_bytes(dol: bytes, address: int, size: int) -> bytes:
    """Bytes at a loaded address of a DOL (7 text and 11 data sections)."""
    for index in range(18):
        offset, = struct.unpack_from('>I', dol, 4 * index)
        start, = struct.unpack_from('>I', dol, 0x48 + 4 * index)
        length, = struct.unpack_from('>I', dol, 0x90 + 4 * index)
        if start <= address and address + size <= start + length:
            return dol[offset + address - start:offset + address - start + size]
    raise SystemExit(f'0x{address:08X} is not in a DOL section')


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--clang', type=Path, required=True, help='LLVM-MinGW clang.exe')
    parser.add_argument('--tree', type=Path, default=ROOT / '.local/retarget/rd-rev1')
    parser.add_argument('--dol', type=Path, default=ROOT / '.local/orig-rev1/RFEE01/sys/main.dol')
    parser.add_argument('--save', type=Path, default=ROOT / '.local/saves/dolphin-20261206/FE10_US.dat')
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
    data = nand / 'title/00010000/52464545/data'
    data.mkdir(parents=True)
    shutil.copyfile(args.save, data / 'FE10_US.dat')
    original = report / 'original.dat'
    shutil.copyfile(args.save, original)
    pool = report / 'pool.bin'
    pool.write_bytes(dol_bytes(args.dol.read_bytes(), POOL, POOL_SIZE))
    clang = str(args.clang.resolve())

    overlay, patched = create_overlay(tree, report)
    game_flags = [f'--target={TARGET}', '-nostdinc', '-fno-builtin', '-Iinclude', '-Isrc', '-include', str(PRELUDE),
                  '-DTARGET_PC=1', '-ivfsoverlay', str(overlay), '-include', str(MEMORY_RANGES),
                  '-I', str(MEMORY_RANGES.parent), '-DFE10_NATIVE_POINTER_SLOTS', '-O1', '-g', '-c']
    linked = []
    for source in SOURCES:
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

    exe = bin_path('check-save-dolphin.exe')
    subprocess.run([
        clang, f'--target={TARGET}', '-O1', '-g', '-Wall', '-Wextra', '-fuse-ld=lld', '-static', '-I', str(NATIVE),
        str(ROOT / 'tools/native/checks/check_native_save_dolphin.cpp'), '-x', 'c', str(NATIVE / 'windows_nand.c'),
        str(NATIVE / 'pointer_slots.c'), '-x', 'none', *map(str, linked), '-Wl,-Xlink=-force:unresolved',
        '-o', str(exe),
    ], check=True)
    result = subprocess.run([exe, str(nand), str(original), str(pool), str(report)], capture_output=True,
                            text=True, errors='replace', timeout=300)
    text = result.stdout + result.stderr + ('PASS\n' if result.returncode == 0 else 'FAILED\n')
    (report / 'run.log').write_text(text, encoding='utf-8')
    print(text, end='')
    if result.returncode != 0:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
