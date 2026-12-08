"""Run the Windows DisplayInit checkpoints against the compiled game and Aurora."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import _paths  # noqa: E402,F401
from native_dol_label_inventory import read_dol, read_symbols
from native_dol_layouts import TARGET

from native_bin import bin_path

ROOT = Path(__file__).resolve().parents[3]
NATIVE = ROOT / 'native-port'


def stage_demo_strings(tree: Path, report: Path) -> Path:
    config = tree / 'config/RFEE01'
    dol = (tree / 'orig/RFEE01/sys/main.dol').read_bytes()
    if hashlib.sha1(dol).hexdigest() != (config / 'build.sha1').read_text(encoding='utf-8').split()[0]:
        raise ValueError('The DOL does not match the compiled revision')
    label = read_symbols(config / 'symbols.txt')['lbl_803726A8']
    segments, _ = read_dol(dol)
    segment, = [segment for segment in segments if segment.contains(label.address, label.size)]
    offset = segment.offset + label.address - segment.address
    data = ', '.join(f'0x{byte:02x}' for byte in dol[offset:offset + label.size])
    source = report / 'demo-strings.c'
    source.write_text(f'const char lbl_803726A8[] = {{{data}}};\n', encoding='utf-8')
    return source


def extract_game_function(clang: Path, source: Path, output: Path, name: str, *labels: str) -> Path:
    # Keep compiled code, relocation slots and unwind info from the original native object.
    sections = [f'.{kind}${name}' for kind in ('text', 'xdata', 'pdata')]
    sections.extend(f'.rdata$.refptr.{label}' for label in labels)
    subprocess.run([clang.with_name('llvm-objcopy.exe'), '--strip-unneeded',
                    *(f'--only-section={section}' for section in sections), source, output], check=True)
    return output


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sources', type=Path, required=True, help='Native Windows compile directory')
    parser.add_argument('--aurora-source', type=Path, required=True)
    parser.add_argument('--aurora-import-library', type=Path, required=True)
    parser.add_argument('--runtime-dir', type=Path, action='append', default=[],
                        help='Directory containing DLL dependencies, repeatable')
    parser.add_argument('--disc', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()

    report = args.report.resolve()
    report.mkdir(parents=True, exist_ok=True)
    build = json.loads((args.sources / 'summary.json').read_bytes())
    run, = build['runs']
    if run['target'] != TARGET or run['errors'] or run['objects_emitted'] != run['units']:
        parser.error('--sources must be a successful Windows x64 native compile')
    clang = Path(run['command'][0])
    game = args.sources / 'objects' / TARGET / 'src/game'
    demo = game / 'rI_801DD7D4'
    video = game / 'rJ_800799AC'
    strings = stage_demo_strings(Path(build['tree']), report)
    heap_init = extract_game_function(
        clang, video / 'fn_80077F98.cpp.obj', report / 'game-heap-init.obj', 'fn_800784E0',
        'lbl_804CB5A0', 'lbl_804CB5A4', 'lbl_804CB5A8', 'lbl_804CB5AC', 'lbl_803CD868',
    )
    current_xfb = extract_game_function(clang, demo / 'fn_80226BF0.cpp.obj',
                                        report / 'game-current-xfb.obj', 'fn_802356B4', 'lbl_804CBF38')
    exe = bin_path('check-display-init.exe')
    subprocess.run([
        clang, f'--target={TARGET}', '-fuse-ld=lld', '-DTARGET_PC=1', '-DREVOLUTION=1',
        '-I', NATIVE, '-I', args.aurora_source / 'include',
        ROOT / 'tools/native/checks/check_native_display_init.c', strings, NATIVE / 'windows_aurora.c',
        NATIVE / 'windows_os.c', NATIVE / 'windows_boot.c', NATIVE / 'memory_ranges.c',
        NATIVE / 'pointer_slots.c', NATIVE / 'windows_arenas.c', NATIVE / 'windows_threads.c', NATIVE / 'windows_msl.c',
        NATIVE / 'windows_nand.c', NATIVE / 'windows_card.c',
        video / 'fn_8008BDDC.cpp.obj', demo / 'fn_80234F1C.cpp.obj',
        demo / 'fn_80235098.cpp.obj', demo / 'fn_802352C8.cpp.obj', current_xfb,
        heap_init, video / 'fn_800785FC.cpp.obj',
        game / 'auto/80230000/fn_8023FBEC.c.obj', game / 'auto/80080000/fn_8008BDCC.c.obj',
        args.aurora_import_library,
        '-o', exe,
    ], check=True)

    env = os.environ.copy()
    card_dir = report / 'aurora-user'
    card_dir.mkdir(exist_ok=True)
    env['FE10_AURORA_USER_DIR'] = str(card_dir)
    env['PATH'] = os.pathsep.join([
        str(args.aurora_import_library.resolve().parent), str(clang.parent),
        *(str(path.resolve()) for path in args.runtime_dir), env['PATH'],
    ])
    result = subprocess.run([exe, args.disc.resolve()], env=env, cwd=report,
                            capture_output=True, text=True, errors='replace', timeout=60)
    log = result.stdout + result.stderr
    (report / 'gx.log').write_text(log, encoding='utf-8')
    print(log, end='')
    result.check_returncode()
    if 'DisplayInit returned without function fixtures' not in result.stdout:
        raise RuntimeError('Expected DisplayInit return checkpoint was not logged')


if __name__ == '__main__':
    main()
