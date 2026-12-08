"""Build and run the Windows probe of native-port/windows_nand.c, the NAND file system of the saves, on a
fresh NAND root under the report directory, and of native-port/windows_card.c, the empty memory card slots.
"""

import argparse
from pathlib import Path
import shutil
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
    nand = report / 'nand'
    if nand.exists():
        shutil.rmtree(nand)
    exe = bin_path('check-nand.exe')
    subprocess.run([
        args.clang, f'--target={TARGET}', '-O1', '-g', '-Wall', '-Wextra', '-fuse-ld=lld',
        ROOT / 'tools/native/checks/check_native_nand.c', NATIVE / 'windows_nand.c', NATIVE / 'windows_card.c', '-o', exe,
    ], check=True)
    result = subprocess.run([exe, str(nand)], capture_output=True, text=True, errors='replace', timeout=60)
    text = result.stdout + result.stderr + ('PASS\n' if result.returncode == 0 else 'FAILED\n')
    (report / 'run.log').write_text(text, encoding='utf-8')
    print(text, end='')
    if result.returncode != 0:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
