"""Build and run the Windows probe of the archive manager's unloading (native-port/windows_resource.h)
against the port's lists and heaps, then check that tools/native/fallbacks/native_resource_fallbacks.py still applies to
the workshop sources of a fallback lot and that the native versions compile as C and C++."""

import argparse
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import _paths  # noqa: E402,F401
from native_bin import bin_path
from native_resource_fallbacks import NATIVE_BODIES, resource_fallback_source

ROOT: Path = Path(__file__).resolve().parents[3]
NATIVE: Path = ROOT / 'native-port'
TARGET: str = 'x86_64-w64-windows-gnu'
DEFAULT_LOT: Path = ROOT / '.local/native-fallbacks/rd-rev1-windows-20261206-x64-gfx-pipe'


def check_sources(clang: Path, lot: Path, report: Path) -> list[str]:
    """Each workshop source still has the expected signature, and its native branch compiles alone."""
    lines: list[str] = []
    for name in NATIVE_BODIES:
        sources: list[Path] = [path for path in (lot / 'src').rglob(f'{name}.*')
                               if 'native' not in path.relative_to(lot / 'src').parts]
        if len(sources) != 1:
            raise SystemExit(f'{name}: expected one workshop source in {lot}, found {len(sources)}')
        source: Path = sources[0]
        text: str = resource_fallback_source(name, source.read_text(encoding='utf-8'))
        native: str = text.split('#else\n', 1)[0]
        patched: Path = report / f'{name}{source.suffix}'
        patched.write_text(native + '#endif\n', encoding='utf-8', newline='\n')
        language: str = 'c++' if source.suffix == '.cpp' else 'c'
        subprocess.run([str(clang), f'--target={TARGET}', '-x', language, '-fsyntax-only', '-Wall', '-Wextra',
                        '-DTARGET_PC=1', '-I', str(NATIVE), str(patched)], check=True)
        lines.append(f'{name}: workshop source edited and native branch compiled as {language}')
    return lines


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--clang', type=Path, required=True, help='LLVM-MinGW clang.exe')
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--lot', type=Path, default=DEFAULT_LOT, help='fallback lot whose sources are checked')
    args = parser.parse_args()

    report: Path = args.report.resolve()
    report.mkdir(parents=True, exist_ok=True)
    exe: Path = bin_path('check-resource.exe')
    subprocess.run([
        str(args.clang), f'--target={TARGET}', '-fuse-ld=lld', '-O1', '-g', '-Wall', '-Wextra',
        '-DTARGET_PC=1', '-I', str(NATIVE), str(ROOT / 'tools/native/checks/check_native_resource.c'),
        str(NATIVE / 'windows_arenas.c'), str(NATIVE / 'memory_ranges.c'), str(NATIVE / 'pointer_slots.c'),
        str(NATIVE / 'windows_os.c'), '-o', str(exe),
    ], check=True)
    result = subprocess.run([str(exe)], capture_output=True, text=True, errors='replace', timeout=120)
    log: str = result.stdout + result.stderr
    if result.returncode == 0:
        log += '\n'.join(check_sources(args.clang, args.lot.resolve(), report)) + '\n'
    (report / 'run.log').write_text(log, encoding='utf-8')
    print(log, end='')
    sys.exit(result.returncode)


if __name__ == '__main__':
    main()
