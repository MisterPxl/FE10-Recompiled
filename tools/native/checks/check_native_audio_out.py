"""Build and run the probe of the sound output (native-port/windows_audio_out.c, tools/native/checks/check_native_audio_out.c).

Five runs of .local/bin/check-audio-out.exe, each with its log in the report directory:
- muted: FE10_AUDIO_DEVICE=0, 1000 blocks at once, WAV read back exactly (also in the console's byte order);
- device: the default device if there is one, 500 blocks at the AI's pace (1.5 s of a quiet 1 kHz tone);
- killed: 1000 blocks, then TerminateProcess without closing, as the bench ends;
- verify: what the header of the killed run's capture covers is read back;
- no_sdl: the device asked for, SDL3.dll's directory left out of PATH: the output must go on silently.
The probe proves the output chain (conversion, capture, queue), not that the game makes a sound."""

import argparse
import json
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
SDL = ROOT / '.local/aurora-win64/_deps/sdl3_prebuilt-src'
BLOCK_FRAMES = 96
WAV_UPDATE_FRAMES = 8000  # AUDIO_OUT_WAV_UPDATE_BYTES / 4 of windows_audio_out.c


def run(exe: Path, arguments: list[str], env: dict[str, str], log: Path) -> tuple[int, str]:
    result = subprocess.run([str(exe), *arguments], capture_output=True, text=True, errors='replace',
                            timeout=120, env=env)
    output = result.stdout + result.stderr
    log.write_text(output, encoding='utf-8')
    print(f'--- {log.stem}: exit {result.returncode}')
    print(output, end='')
    return result.returncode, output


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--clang', type=Path, required=True, help='LLVM-MinGW clang.exe')
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--sdl', type=Path, default=SDL, help='SDL3 prebuilt directory (include/, bin/SDL3.dll)')
    args = parser.parse_args()

    report = args.report.resolve()
    report.mkdir(parents=True, exist_ok=True)
    exe = bin_path('check-audio-out.exe')
    subprocess.run([
        str(args.clang), f'--target={TARGET}', '-fuse-ld=lld', '-O1', '-g', '-Wall', '-Wextra', '-I', str(NATIVE),
        '-I', str(args.sdl / 'include'), str(ROOT / 'tools/native/checks/check_native_audio_out.c'),
        str(NATIVE / 'windows_audio_out.c'), '-o', str(exe),
    ], check=True)

    base = dict(os.environ)
    for name in ('FE10_AUDIO_DEVICE', 'FE10_AUDIO_WAV'):
        base.pop(name, None)
    base['FE10_TRACE_AUDIO'] = '1'
    base['PATH'] = os.pathsep.join([str(args.sdl / 'bin'), str(args.clang.parent), base['PATH']])
    muted = base | {'FE10_AUDIO_DEVICE': '0'}

    results = {}
    code, _ = run(exe, ['run', str(report / 'muted.wav'), '1000', '0'], muted, report / 'muted.log')
    results['muted'] = code
    code, output = run(exe, ['run', str(report / 'device.wav'), '500', '1'], base, report / 'device.log')
    results['device'] = code
    results['device_state'] = next((line.split(': ', 1)[1] for line in output.splitlines()
                                    if line.startswith('DEVICE: ')), None)
    killed_blocks = 1000
    code, output = run(exe, ['kill', str(report / 'killed.wav'), str(killed_blocks)], muted, report / 'killed.log')
    results['killed'] = code if f'PUSHED {killed_blocks}' in output else 'not pushed'
    covered = killed_blocks * BLOCK_FRAMES - WAV_UPDATE_FRAMES - BLOCK_FRAMES
    code, _ = run(exe, ['verify', str(report / 'killed.wav'), str(covered)], muted, report / 'verify.log')
    results['verify_killed'] = code
    without_sdl = base | {'PATH': os.pathsep.join(entry for entry in base['PATH'].split(os.pathsep)
                                                  if entry != str(args.sdl / 'bin'))}
    code, output = run(exe, ['run', str(report / 'nosdl.wav'), '100', '0'], without_sdl, report / 'nosdl.log')
    results['no_sdl'] = code
    results['no_sdl_state'] = ('SDL3.dll not found' if 'SDL3.dll not found' in output else
                               next((line.split(': ', 1)[1] for line in output.splitlines()
                                     if line.startswith('DEVICE: ')), None))

    (report / 'result.json').write_text(json.dumps(results, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(results, indent=2))
    if any(results[name] != 0 for name in ('muted', 'device', 'killed', 'verify_killed', 'no_sdl')):
        raise SystemExit(1)


if __name__ == '__main__':
    main()
