"""Build and run the Windows probe of the TPL palettes in native-port/windows_tpl.c and of the console-sized
GX texture objects in native-port/aurora/texture.c, over a stand-in for Aurora.

With --disc, every .tpl file of the disc is copied out with dtk into the report directory (not into the
repository) and bound by the probe, which compares the result with the bytes of the file.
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
TARGET = 'x86_64-w64-windows-gnu'
DTK = ROOT / '.tools/decomp-toolchains/dtk/dtk.exe'


def extract_tpl_files(disc: Path, out: Path) -> list[Path]:
    # dtk reads "<image>:<path>"; a drive letter would be taken for that separator, so it runs beside the image.
    image = f'{disc.name}:files'
    listing = subprocess.run([DTK, 'vfs', 'ls', '-s', '-r', image], cwd=disc.parent, check=True,
                             capture_output=True, text=True, encoding='utf-8').stdout
    names = sorted(line.strip() for line in listing.splitlines() if line.strip().lower().endswith('.tpl'))
    by_directory: dict[str, list[str]] = {}
    for name in names:
        by_directory.setdefault(str(Path(name).parent), []).append(name)
    for directory, members in by_directory.items():
        target = out / directory
        target.mkdir(parents=True, exist_ok=True)
        for start in range(0, len(members), 100):
            sources = [f'{image}/{name}' for name in members[start:start + 100]]
            subprocess.run([DTK, 'vfs', 'cp', '-q', *sources, f'{target}/'], cwd=disc.parent, check=True)
    return [out / name for name in names]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--clang', type=Path, required=True, help='LLVM-MinGW clang.exe')
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--disc', type=Path, help='Disc image whose .tpl files are bound and compared')
    args = parser.parse_args()

    report = args.report.resolve()
    report.mkdir(parents=True, exist_ok=True)
    exe = bin_path('check-tpl.exe')
    flags = [f'--target={TARGET}', '-O1', '-g', '-Wall', '-Wextra', '-DTARGET_PC=1']
    # windows_tpl.c imports GXInitTexObj and GXInitTexObjLOD from the bridge, which exports texture.c's
    # functions under those names; the stand-in for Aurora keeps Aurora's own.
    tpl_object = report / 'windows_tpl.o'
    subprocess.run([args.clang, *flags, '-I', NATIVE, '-DGXInitTexObj=fn_80305A40', '-DGXInitTexObjLOD=fn_80305C94',
                    '-c', NATIVE / 'windows_tpl.c', '-o', tpl_object], check=True)
    subprocess.run([
        args.clang, *flags, '-fuse-ld=lld', '-I', AURORA_INCLUDE, '-I', ROOT / 'tools/native/checks',
        ROOT / 'tools/native/checks/check_native_tpl.c', ROOT / 'tools/native/checks/check_native_tpl_aurora.c', NATIVE / 'aurora/texture.c',
        tpl_object, '-o', exe,
    ], check=True)
    command = [exe]
    if args.disc:
        files = extract_tpl_files(args.disc.resolve(), report / 'disc-tpl')
        listing = report / 'disc-tpl.txt'
        listing.write_text(''.join(f'{path}\n' for path in files), encoding='utf-8')
        command.append(listing)
    result = subprocess.run(command, capture_output=True, text=True, errors='replace', timeout=300)
    log = result.stdout + result.stderr
    (report / 'run.log').write_text(log, encoding='utf-8')
    print(log, end='')
    result.check_returncode()


if __name__ == '__main__':
    main()
