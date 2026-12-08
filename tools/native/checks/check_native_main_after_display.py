"""Run the compiled main() of the complete native link and report the first function it cannot call.

Every symbol left unresolved by the last strict link and not defined by the rebuilt port objects becomes a fixture that names itself
and the call stack when reached. The first fixture reached is the first blocking call.
"""

import argparse
import csv
import json
import os
from pathlib import Path
import re
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import _paths  # noqa: E402,F401
from check_native_display_init import NATIVE, ROOT
from native_bin import bin_path
from native_dol_layouts import TARGET


NL = chr(10)
DATA_NAMES = {'__files', '__OSBusClock', 'lbl_StateBaseVt'}


def is_data_symbol(name: str) -> bool:
    """Tell data from functions in an Itanium or plain C symbol name."""
    if name in DATA_NAMES or name.startswith(('lbl_', '_ZTV', '_ZTI', '_ZTS')):
        return True
    if not name.startswith('_ZN'):
        return False
    # A nested name that ends at its closing E and carries no parameter list is a variable.
    position = 3
    while position < len(name) and name[position].isdigit():
        end = position
        while name[end].isdigit():
            end += 1
        position = end + int(name[position:end])
    return name[position:] == 'E'


def symbol_names(nm: Path, option: str, objects: list[Path]) -> set[str]:
    names: set[str] = set()
    for obj in objects:
        output = subprocess.check_output([nm, option, '--extern-only', '--format=posix', obj],
                                         text=True, encoding='utf-8')
        names.update(parts[0] for line in output.splitlines() if len(parts := line.split()) >= 2)
    return names


def symbol_table(nm: Path, exe: Path) -> list[tuple[int, str]]:
    output = subprocess.check_output([nm, '--numeric-sort', '--defined-only', '--format=posix', exe],
                                     text=True, encoding='utf-8')
    table = []
    for line in output.splitlines():
        parts = line.split()
        if len(parts) >= 3 and parts[1] in 'tTwW':
            table.append((int(parts[2], 16), parts[0]))
    return table


def resolve(table: list[tuple[int, str]], image_base: int, offset: int) -> str:
    candidates = [(address, name) for address, name in table if address <= image_base + offset]
    if not candidates:
        return '?'
    address, name = candidates[-1]
    return f'{name}+0x{image_base + offset - address:x}'


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sources', type=Path, required=True, help='Native Windows compile directory')
    parser.add_argument('--link-report', type=Path, required=True,
                        help='Directory of a strict link report holding fe10-rd-rev1.rsp and unresolved.tsv')
    parser.add_argument('--dol', type=Path, required=True, help='Original RFEE01 revision 1 main.dol')
    parser.add_argument('--main-object', type=Path, required=True, help='Compiled main.obj')
    parser.add_argument('--aurora-source', type=Path, required=True)
    parser.add_argument('--aurora-import-library', type=Path, required=True)
    parser.add_argument('--runtime-dir', type=Path, action='append', default=[])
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
    nm = clang.with_name('llvm-nm.exe')

    # The objects of the last strict link are the whole game. Only the objects rebuilt from
    # native-port sources and main.obj are replaced, so that this probe sees the current port.
    rebuilt = {'windows_aurora.obj', 'windows_os.obj', 'windows_boot.obj', 'windows_arenas.obj',
               'memory_ranges.obj', 'pointer_slots.obj', 'windows_threads.obj', 'windows_font.obj', 'windows_msl.obj',
               'windows_audio.obj', 'windows_mtx.obj', 'windows_tpl.obj', 'windows_hbm.obj', 'windows_audio_out.obj',
               'windows_native_memory.obj', 'windows_nand.obj', 'windows_card.obj', 'main.obj'}
    game_objects = []
    for line in (args.link_report / 'fe10-rd-rev1.rsp').read_text(encoding='utf-8').splitlines():
        path = Path(line.strip().strip('"'))
        if path.suffix == '.obj' and path.name not in rebuilt:
            game_objects.append(path)

    entry = report / 'game-entry.obj'
    subprocess.run([clang.with_name('llvm-objcopy.exe'), '--redefine-sym', 'main=fe10_smoke_main',
                    args.main_object, entry], check=True)
    common = [clang, f'--target={TARGET}', '-DTARGET_PC=1', '-DREVOLUTION=1',
              '-I', NATIVE, '-I', args.aurora_source / 'include']
    compiled = [entry]
    for source in (ROOT / 'tools/native/checks/check_native_main_after_display.c', NATIVE / 'windows_aurora.c',
                   NATIVE / 'windows_os.c', NATIVE / 'windows_boot.c', NATIVE / 'memory_ranges.c',
                   NATIVE / 'pointer_slots.c', NATIVE / 'windows_arenas.c', NATIVE / 'windows_threads.c',
                   NATIVE / 'windows_font.c', NATIVE / 'windows_msl.c', NATIVE / 'windows_audio.c',
                   NATIVE / 'windows_mtx.c', NATIVE / 'windows_tpl.c', NATIVE / 'windows_hbm.c',
                   NATIVE / 'windows_audio_out.c', NATIVE / 'windows_native_memory.c', NATIVE / 'windows_nand.c',
                   NATIVE / 'windows_card.c'):
        obj = report / (source.stem + '.o')
        subprocess.run([*common, '-c', source, '-o', obj], check=True)
        compiled.append(obj)

    defined = symbol_names(nm, '--defined-only', [*compiled, args.aurora_import_library])
    with (args.link_report / 'unresolved.tsv').open(encoding='utf-8', newline='') as stream:
        previous = [row['symbol'] for row in csv.DictReader(stream, delimiter='	')]
    missing = sorted(set(previous) - defined)
    lines = ['_Noreturn void fe10_fixture_hit(const char *name);']
    for index, name in enumerate(missing):
        if is_data_symbol(name):
            lines.append(f'_Alignas(16) unsigned char fixture_data_{index}[4096] __asm__("{name}");')
        else:
            lines.append(f'void fixture_function_{index}(void) __asm__("{name}");')
            lines.append(f'void fixture_function_{index}(void) {{ fe10_fixture_hit("{name}"); }}')
    (report / 'fixtures.txt').write_text(NL.join(missing) + NL, encoding='utf-8')
    fixtures = report / 'fixture.c'
    fixtures.write_text(NL.join(lines) + NL, encoding='utf-8')
    fixture_obj = report / 'fixture.o'
    subprocess.run([*common, '-c', fixtures, '-o', fixture_obj], check=True)

    exe = bin_path('check-main-after-display.exe')
    response = report / 'link.rsp'
    response.write_text(NL.join(f'"{Path(item).as_posix()}"' for item in
                                   [*compiled, fixture_obj, *game_objects]) + NL, encoding='utf-8')
    subprocess.run([clang.with_name('clang++.exe'), f'--target={TARGET}', '-fuse-ld=lld', '-Wl,--no-gc-sections',
                    f'@{response}', args.aurora_import_library, '-lbcrypt', '-o', exe], check=True)

    env = os.environ.copy()
    card_dir = report / 'aurora-user'
    card_dir.mkdir(exist_ok=True)
    env['FE10_AURORA_USER_DIR'] = str(card_dir)
    env['FE10_DISC'] = str(args.disc.resolve())
    env['FE10_DOL'] = str(args.dol.resolve())
    env['FE10_FONT_FILE'] = str(NATIVE / 'fonts/Roboto-Medium.ttf')
    env['PATH'] = os.pathsep.join([
        str(args.aurora_import_library.resolve().parent), str(clang.parent),
        *(str(path.resolve()) for path in args.runtime_dir), env['PATH'],
    ])
    result = subprocess.run([exe, args.disc.resolve()], env=env, cwd=report,
                            capture_output=True, text=True, errors='replace', timeout=120)
    log = result.stdout + result.stderr
    (report / 'run.log').write_text(log, encoding='utf-8')

    table = symbol_table(nm, exe)
    image_base = int(subprocess.check_output(
        [clang.with_name('llvm-objdump.exe'), '-p', exe], text=True).split('ImageBase')[1].split()[0], 16)
    resolved = []
    for line in result.stdout.splitlines():
        if line.startswith('THREAD '):
            resolved.append(line)
        elif match := re.match(r'FRAME (\d+): 0x([0-9a-f]+)', line):
            resolved.append(f'{match[1]}: {resolve(table, image_base, int(match[2], 16))}')
    hit = re.search(r'FIXTURE HIT: (\w+)', result.stdout)
    crash = re.search(r'CRASH: (.*)', result.stdout)
    summary = {
        'exit_code': result.returncode,
        'watchdog': 'WATCHDOG' in result.stdout,
        'first_blocking_call': hit[1] if hit else None,
        'crash': crash[1] if crash else None,
        'stack': resolved,
        'fixtures': len(missing),
        'state': next((line for line in result.stdout.splitlines() if line.startswith('STATE:')), None),
    }
    (report / 'result.json').write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8')
    print('\n'.join(line for line in log.splitlines()
                    if not line.startswith(('[info]', '  ', '[warning]'))))
    print(json.dumps(summary, indent=2))
    if result.returncode not in (0, 5):
        result.check_returncode()


if __name__ == '__main__':
    main()
