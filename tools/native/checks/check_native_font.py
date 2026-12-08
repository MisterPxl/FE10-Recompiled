"""Build and run the Windows probe of the system font stand-in in native-port/windows_font.c."""

import argparse
import os
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import _paths  # noqa: E402,F401
from native_bin import bin_path

ROOT = Path(__file__).resolve().parents[3]
NATIVE = ROOT / 'native-port'
TARGET = 'x86_64-w64-windows-gnu'


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--clang', type=Path, required=True, help='LLVM-MinGW clang.exe')
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()

    report = args.report.resolve()
    report.mkdir(parents=True, exist_ok=True)
    exe = bin_path('check-font.exe')
    subprocess.run([
        args.clang, f'--target={TARGET}', '-fuse-ld=lld', '-O1', '-g', '-Wall', '-Wextra',
        '-DTARGET_PC=1', '-I', NATIVE, ROOT / 'tools/native/checks/check_native_font.c',
        NATIVE / 'windows_font.c', NATIVE / 'windows_os.c', '-o', exe,
    ], check=True)
    env = os.environ.copy()
    env['FE10_FONT_FILE'] = str(NATIVE / 'fonts/Roboto-Medium.ttf')
    result = subprocess.run([exe], capture_output=True, text=True, errors='replace', timeout=120, env=env)
    log = result.stdout + result.stderr
    (report / 'run.log').write_text(log, encoding='utf-8')
    print(log, end='')
    result.check_returncode()


if __name__ == '__main__':
    main()
