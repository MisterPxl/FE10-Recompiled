"""Behaviour probes for the bit-field cases of the Windows x64 port (docs/porting-notes.md, section 8).

On the console (CodeWarrior, big-endian) the first declared bit-field is the most significant bit of its unit. clang
for x86-64 gives it the least significant bit. The overlay B (tools/native/overlays/native_bitfield_overlay.py) reverses the fields of
each unit so that the numeric value of the unit, and the byte of a one-byte unit, are the console's. This probe builds
the real overlaid sources of the cases below, runs them against stubs, and compares with values decoded MSB-first
from the console numbers:

  * options: `fn_8010940C.cpp` (reader, `Opt`, the 38 views that read by field) and `fn_8010940C.c` (writer), with
    the option words of the real Dolphin save (`--save`, only read) and a synthetic vector;
  * item flag `f20` (`fn_801116B8.cpp`, bit 0x20 of the flag byte, the mask of `auto/80110000/fn_80110DA8.c`);
  * the `pad67` bit of the `SFile` header (`fn_80106190.cpp`), byte 0x67, which must be 0x80;
  * `RunBits.b4` against the numeric masks of `lbl_804CB700` (`fn_80025660.c`);
  * the small-string flag (byte 0, bit 7) and the `WStr` layout (16 bytes, buffer at 1), from the overlaid text.

`--without-bitfield-overlay` turns the overlay B off (the exceptions stay), to show the state without it: the probes
must fail there and pass with it. Nothing of the game is copied into the repository; the save is only read.
"""

import argparse
import re
import subprocess
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import _paths  # noqa: E402,F401
import native_port_overlay
from native_bin import bin_path
from native_odr_overlay import CLOSE_LOCAL, OPEN_LOCAL
from native_port_overlay import MEMORY_RANGES, create_overlay

ROOT = Path(__file__).resolve().parents[3]
NATIVE = ROOT / 'native-port'
PRELUDE = ROOT / 'tools/native/native_port_prelude.h'
TARGET = 'x86_64-w64-windows-gnu'

# Units compiled as they are, linked with the probe. (path, language)
UNITS: tuple[str, ...] = (
    'src/game/rP_80105B04/fn_8010940C.cpp',
    'src/game/auto/80100000/fn_8010940C.c',
    'src/game/rP_80105B04/fn_801116B8.cpp',
    'src/game/rP_80105B04/fn_80106190.cpp',
    'src/game/auto/80020000/fn_80025660.c',
)

# Records copied from the overlaid text into headers of the report: (header name, file, record name, until).
# `until` is a text that ends the extract (the record itself ends at its closing `};`).
RunBitsFiles: tuple[str, ...] = (
    'src/game/rD_8008E3B4/fn_8009E900.cpp', 'src/game/rD_8008E3B4/fn_8009CF6C.cpp',
    'src/game/rD_8008E3B4/fn_800A04C8.cpp', 'src/game/rD_8008E3B4/fn_800A15F4.cpp',
    'src/game/rD_8008E3B4/fn_800A1848.cpp', 'src/game/rD_8008E3B4/fn_8009EEEC.cpp',
)
Extract = tuple[str, str, str, str]
EXTRACTS: tuple[Extract, ...] = (
    ('opt.h', 'src/game/rP_80105B04/fn_8010940C.cpp', 'Opt', ''),
    ('item.h', 'src/game/rP_80105B04/fn_801116B8.cpp', 'ItemE', ''),
    ('item_color.h', 'src/game/rP_80105B04/fn_801116B8.cpp', 'Color', ''),
    ('item_slot.h', 'src/game/rP_80105B04/fn_801116B8.cpp', 'FSlot', ''),
    ('msl_string.h', 'src/game/rH_80112B48/fn_80128AA0.cpp', 'MslString', ''),
    ('msl_string_b.h', 'src/game/rS_8023FD30/fn_80244470.cpp', 'MslString', ''),
    ('msl_string_c.h', 'src/game/rI_801DD7D4/fn_80216A8C.cpp', 'MslString', ''),
    ('sso_str.h', 'src/game/rA_800068A0/fn_80024EFC.cpp', 'SsoStr', ''),
    ('str.h', 'src/game/rA_800068A0/fn_80024EFC.cpp', 'Str', 'strSetCap'),
    ('wstr.h', 'src/game/rF_8017F400/fn_801D5914.cpp', 'WStr', ''),
    ('wstr_b.h', 'src/game/rR_80175E5C/fn_801D41FC.cpp', 'WStr', ''),
    *((f'runbits_{index}.h', path, 'RunBits', '') for index, path in enumerate(RunBitsFiles)),
)


def record_text(text: str, name: str, until: str, where: str) -> str:
    """The text of the record `name` (balanced braces, the `#if` lines inside included), then, when `until` is set,
    everything up to the end of the function `until` that follows it (the helpers of the record)."""
    heads: list[str] = [m.group(0) for m in re.finditer(rf'(struct\s+(?:__attribute__\(\([^)]*\)\)\s+)?{name}\s*\{{)', text)]
    if not heads:
        raise SystemExit(f'{where}: no struct {name}')
    # The first definition is the TARGET_PC one (the overlays put it first); the text is taken from its `#if`.
    start: int = text.index(heads[0])
    depth: int = 0
    end: int = start
    for index in range(start, len(text)):
        if text[index] == '{':
            depth += 1
        elif text[index] == '}':
            depth -= 1
            if depth == 0:
                end = text.index('\n', index) + 1
                break
    block: str = text[start:end]
    if until:
        tail: int = text.index(f'void {until}', end)
        block += text[end:text.index('\n}\n', tail) + 3]
    block = block.replace(OPEN_LOCAL, '').replace(CLOSE_LOCAL, '')
    return block


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--clang', type=Path, required=True, help='LLVM-MinGW clang.exe')
    parser.add_argument('--tree', type=Path, default=ROOT / '.local/retarget/rd-rev1')
    parser.add_argument('--save', type=Path, default=ROOT / '.local/saves/dolphin-20261206/FE10_US.dat')
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--without-bitfield-overlay', action='store_true',
                        help='the state without the overlay B (the probes must fail)')
    args = parser.parse_args()

    if args.without_bitfield_overlay:
        native_port_overlay.bitfield_edits = lambda tree, edits: None

    tree: Path = args.tree.resolve()
    report: Path = args.report.resolve()
    report.mkdir(parents=True, exist_ok=True)
    objects: Path = report / 'obj'
    objects.mkdir(exist_ok=True)
    clang: str = str(args.clang.resolve())

    overlay, patched = create_overlay(tree, report, clang=args.clang.resolve())

    def overlaid(key: str) -> str:
        path: Path = patched.get(key, tree / key)
        return path.read_text(encoding='utf-8')

    # Defined by the pair (TARGET_PC first); with the overlay B off the TARGET_PC text is the original order.
    headers: Path = report / 'inc'
    headers.mkdir(exist_ok=True)
    for name, source, record, until in EXTRACTS:
        (headers / name).write_text(record_text(overlaid(source), record, until, f'{source}: {record}'),
                                    encoding='utf-8')

    game_flags: list[str] = [f'--target={TARGET}', '-nostdinc', '-fno-builtin', '-Iinclude', '-Isrc', '-include',
                             str(PRELUDE), '-DTARGET_PC=1', '-ivfsoverlay', str(overlay), '-include',
                             str(MEMORY_RANGES), '-I', str(MEMORY_RANGES.parent), '-DFE10_NATIVE_POINTER_SLOTS',
                             '-O1', '-g', '-c']
    linked: list[Path] = []
    for source in UNITS:
        language: list[str] = ['--language=c++', '--std=c++98'] if source.endswith('.cpp') else \
            ['--language=c', '--std=c99']
        output: Path = objects / (Path(source).name + '.obj')
        subprocess.run([clang, *game_flags, *language, source, '-o', str(output)], cwd=tree, check=True)
        linked.append(output)

    exe: Path = bin_path('check-bitfield-cases-off.exe' if args.without_bitfield_overlay
                         else 'check-bitfield-cases.exe')
    subprocess.run([
        clang, '--driver-mode=g++', f'--target={TARGET}', '-O1', '-g', '-Wall', '-Wextra', '-fuse-ld=lld', '-static', '-DTARGET_PC=1',
        '-I', str(headers), '-I', str(NATIVE), str(ROOT / 'tools/native/checks/check_native_bitfield_cases.cpp'),
        *map(str, linked), '-Wl,-Xlink=-force:unresolved', '-o', str(exe),
    ], check=True)
    save: str = str(args.save.resolve()) if args.save.exists() else ''
    result = subprocess.run([exe, save, str(report)], capture_output=True, text=True, errors='replace',
                            timeout=300)
    label: str = 'without B' if args.without_bitfield_overlay else 'with B'
    text: str = result.stdout + result.stderr + (f'PASS ({label})\n' if result.returncode == 0
                                                  else f'FAILED ({label}), {result.returncode} check(s)\n')
    (report / 'run.log').write_text(text, encoding='utf-8')
    print(text, end='')
    raise SystemExit(0 if result.returncode == 0 else 1)


if __name__ == '__main__':
    main()
