"""Build and run the Windows probe of the audio stage: the SDK's AX, AXFX and DSP objects of a native compile
(native_compile_public.py --native-port) on native-port/windows_audio.c, the AX mixer (native-port/ax_mixer), the
physical address space (windows_native_memory.c on the arena window of windows_arenas.c), windows_threads.c and
windows_os.c.

The probe is compiled with the flags of the AX unit in the tree's compile_commands.json and the compile's overlay,
so that it sees the SDK headers as the objects were built (AXVPB.userContext at host width)."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import _paths  # noqa: E402,F401
from native_audio_sdk_overlay import AUDIO_SDK_UNITS  # noqa: E402
from native_ax_mixer import compile_ax_mixer  # noqa: E402

from native_bin import bin_path

ROOT = Path(__file__).resolve().parents[3]
NATIVE = ROOT / 'native-port'
TARGET = 'x86_64-w64-windows-gnu'


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--clang', type=Path, required=True, help='LLVM-MinGW clang.exe')
    parser.add_argument('--sources', type=Path, required=True, help='native compile directory (summary.json)')
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--dol', type=Path, help='original RFEE01 revision 1 main.dol: the AX microcode and tables '
                        'are then read from it and checked')
    args = parser.parse_args()

    sources = args.sources.resolve()
    summary = json.loads((sources / 'summary.json').read_text(encoding='utf-8'))
    tree = Path(summary['tree'])
    # The MEM units (heaps of nw4r's SoundHeap, built with the audio SDK) need the OS mutexes of the game's
    # objects; the probe exercises AI/AX/AXFX/DSP only and leaves them out.
    objects = [sources / 'objects' / TARGET / (unit + '.obj') for unit in AUDIO_SDK_UNITS if '/MEM/' not in unit]
    missing = [str(path) for path in objects if not path.is_file()]
    if missing:
        raise SystemExit(f'audio SDK objects missing: {missing}')
    entries = json.loads((tree / 'compile_commands.json').read_text(encoding='utf-8'))
    unit = next(e for e in entries if Path(e['file']).resolve() == (tree / AUDIO_SDK_UNITS[0]).resolve())
    flags = [a for a in unit['arguments'][1:-4] if not a.startswith(('--target=', '--language=', '--std='))]

    report = args.report.resolve()
    report.mkdir(parents=True, exist_ok=True)
    probe = report / 'check_native_audio.o'
    subprocess.run([args.clang, f'--target={TARGET}', *flags, '-DTARGET_PC=1', '-ivfsoverlay',
                    sources / 'native-overlay.json', '-Wno-everything', '-O1', '-g', '-c',
                    ROOT / 'tools/native/checks/check_native_audio.c', '-o', probe], cwd=tree, check=True)
    mixer = compile_ax_mixer(args.clang, TARGET, report / 'ax_mixer')
    exe = bin_path('check-audio.exe')
    native_sources = [NATIVE / name for name in ('windows_audio.c', 'windows_threads.c', 'windows_os.c',
                                                 'windows_native_memory.c', 'windows_arenas.c', 'memory_ranges.c',
                                                 'pointer_slots.c')]
    support = []
    for source in native_sources:
        obj = report / (source.stem + '.o')
        subprocess.run([args.clang, f'--target={TARGET}', '-O1', '-g', '-Wall', '-Wextra', '-DTARGET_PC=1',
                        '-I', NATIVE, '-c', source, '-o', obj], check=True)
        support.append(obj)
    subprocess.run([args.clang.with_name('clang++.exe'), f'--target={TARGET}', '-fuse-ld=lld', '-g',
                    probe, *support, *mixer, *objects, '-o', exe], check=True)
    env = dict(os.environ)
    env['PATH'] = os.pathsep.join([str(args.clang.resolve().parent), env['PATH']])  # libc++ of the mixer
    env.pop('FE10_DOL', None)
    env.pop('FE10_AUDIO_STRICT', None)
    if args.dol:
        env['FE10_DOL'] = str(args.dol.resolve())
    result = subprocess.run([exe], capture_output=True, text=True, errors='replace', timeout=120, env=env)
    log = result.stdout + result.stderr
    (report / 'run.log').write_text(log, encoding='utf-8')
    print(log, end='')
    result.check_returncode()
    # The threads case again, alone and strict: a frame the mixer refuses stops the program.
    strict_env = dict(env, FE10_AUDIO_STRICT='1')
    strict = subprocess.run([exe, 'threads'], capture_output=True, text=True, errors='replace', timeout=120,
                            env=strict_env)
    strict_log = strict.stdout + strict.stderr
    (report / 'run-threads-strict.log').write_text(strict_log, encoding='utf-8')
    print(strict_log, end='')
    strict.check_returncode()


if __name__ == '__main__':
    main()
