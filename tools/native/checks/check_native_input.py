"""Build and run the Windows probe of the scripted input of native-port/aurora/input.c (FE10_INPUT_SCRIPT),
over a stand-in for Aurora. Bad scripts must stop the program with a message naming the line.
"""

import argparse
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import _paths  # noqa: E402,F401
from native_bin import bin_path

ROOT = Path(__file__).resolve().parents[3]
NATIVE = ROOT / 'native-port'
AURORA_INCLUDE = ROOT / '.local/references/aurora/include'
SDL_INCLUDE = ROOT / '.local/aurora-win64/_deps/sdl3_prebuilt-src/include'
TARGET = 'x86_64-w64-windows-gnu'

BAD_SCRIPTS = [
    ('at 10 wpad0 Q 2', 'unknown button'),
    ('at 10 wpad7 A', 'unknown controller'),
    ('at 1.5 wpad0 A', 'must be whole'),
    ('at 1s wpad0 A 3', 'same unit'),
    ('every 0 wpad0 A', 'period must be positive'),
    ('every 4 wpad0 A 6', 'longer than the period'),
    ('jump 3 wpad0 A', 'unknown command'),
    ('device wpad0 core;at 1 cl0 A', 'without the classic controller'),
    ('at 1 pad0 A+stick=2,0', 'bad stick'),
    ('at 1 wpad0 A 2 extra', 'expected: at'),
    ('every 9 wpad0 A 2 from 3 5', 'unexpected word'),
]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--clang', type=Path, required=True, help='LLVM-MinGW clang.exe')
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()

    report = args.report.resolve()
    report.mkdir(parents=True, exist_ok=True)
    exe = bin_path('check-input.exe')
    subprocess.run([
        args.clang, f'--target={TARGET}', '-O1', '-g', '-Wall', '-Wextra', '-fuse-ld=lld', '-DTARGET_PC=1',
        '-I', AURORA_INCLUDE, '-I', SDL_INCLUDE,
        ROOT / 'tools/native/checks/check_native_input.c', NATIVE / 'aurora/input.c', '-o', exe,
    ], check=True)

    log = []
    result = subprocess.run([exe], capture_output=True, text=True, errors='replace', timeout=60)
    log.append(result.stdout + result.stderr)
    ok = result.returncode == 0
    for script, message in BAD_SCRIPTS:
        bad = subprocess.run([exe, 'parse', script], capture_output=True, text=True, errors='replace', timeout=60)
        refused = bad.returncode != 0 and message in bad.stderr and 'probe:' in bad.stderr
        log.append(f'{"ok" if refused else "FAIL"}: refuses {script!r}: {bad.stderr.strip()}\n')
        ok = ok and refused
    good = subprocess.run([exe, 'parse', 'every 1s wpad0 A 0.2s from 2s until 9s;at 30 pad3 none 1'],
                          capture_output=True, text=True, errors='replace', timeout=60)
    accepted = good.returncode == 0 and 'parsed' in good.stdout
    log.append(f'{"ok" if accepted else "FAIL"}: accepts every/from/until and none\n')
    ok = ok and accepted
    log.append('PASS\n' if ok else 'FAILED\n')
    text = ''.join(log)
    (report / 'run.log').write_text(text, encoding='utf-8')
    print(text, end='')
    if not ok:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
