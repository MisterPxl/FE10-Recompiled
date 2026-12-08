"""Build and run the probe of the game's movie player (tools/native/checks/check_native_thp_player.cpp) on a movie of the disc,
then compare the sound it played and some of the images it showed with this script's own decodings.

The player's objects are compiled here from the native compile's overlaid tree (--sources): the player's sources
listed in PLAYER_SOURCES, and Open (fn_80236384) and Prepare (fn_80236A5C) from the fallback lot with the edits of
tools/native/overlays/native_thp_overlay.py. When that compile predates the THP overlay (its fn_thp.h does not include
windows_thp_player.h), the script applies thp_edits on top of its overlay, in the report directory.

Decoders: the bridge's when its import library exports fn_8032A274 (AURORA_ENABLE_THP), else Aurora's
lib/dolphin/thp compiled here, both with the console's quarter IDCT (columns 3 and 4 swapped, the decision of
6 December: THPDec.cpp's kBuggyQuarterIdct set to true in a generated copy).

Path exercised: Aurora's DVD (the player's own file record) -> the read thread -> the video thread (fn_8032A274) and
the audio decoding (fn_8032D644) -> the post-retrace callback, which the probe calls at 59.94 Hz; the AI callback of
mode 1 (fn_80237428) after AX's, mixing the movie's sound into AX's previous block -> windows_audio_out.c
(FE10_AUDIO_WAV capture).

Comparisons, independent of the port:
- sound: the SDK's THPAudioDecode transcribed in check_native_thp.py, frame after frame. With AX idle, the volume
  at 127 (lbl_80390B58[127] = 32768, an exact gain) and Open's stereo flag set (extra 0), the capture must be that
  sequence to the sample, after the silence before it. Blocks of silence inserted by an underrun are counted apart;
- images: the frames listed in --frames, dumped by the probe from the texture set on display (untiled from GX I8),
  against the baseline JPEG decoder of check_native_thp.py (exact IDCT, rounded). This checks the planes' order,
  size and tiling. The identity of each shown frame with its decoding is checked by the probe itself;
- the volume table lbl_80390B58 of the DOL (--dol) against the formula the overlay computes.

The movie and the dumped images go to a temporary directory outside the repository, deleted afterwards.
"""

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import wave

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import _paths  # noqa: E402,F401
from _paths import remap_moved_tool_paths  # noqa: E402
from check_native_thp import compare_plane, jpeg_decode, movie_layout, sdk_audio_decode  # noqa: E402
from native_audio_sdk_overlay import AUDIO_SDK_UNITS, write_audio_alias_object  # noqa: E402
from native_ax_mixer import compile_ax_mixer  # noqa: E402
from native_bin import bin_path  # noqa: E402
from native_compile_public import PRELUDE, source_jobs  # noqa: E402
from native_thp_overlay import NATIVE_HEADER, PLAYER_HEADER, THP_FALLBACKS, ZERO_LAYOUTS, thp_edits  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
NATIVE = ROOT / 'native-port'
TARGET = 'x86_64-w64-windows-gnu'
DTK = ROOT / '.local/bin/dtk.exe'
AURORA = ROOT / '.local/references/aurora'
FMT = ROOT / '.local/aurora-win64/_deps/fmt-src/include'
FALLBACK_LOT = ROOT / '.local/native-fallbacks/rd-rev1-windows-20261206-x64-gfx-pipe'
QUARTER_IDCT = ('constexpr bool kBuggyQuarterIdct = false;', 'constexpr bool kBuggyQuarterIdct = true;')
# The player's sources; the drawing (fn_80235B18.cpp, fn_80235A00.c) stays out: GX is not what the probe checks.
PLAYER_SOURCES: tuple[str, ...] = tuple(f'src/game/rI_801DD7D4/{name}' for name in (
    'fn_802355D4.cpp', 'fn_802356BC.cpp', 'fn_8023580C.cpp', 'fn_80236218.cpp', 'fn_80236738.c', 'fn_80236E18.cpp',
    'fn_802373BC.cpp', 'fn_80237A80.cpp', 'fn_80237B78.cpp', 'fn_80237CF8.cpp', 'fn_80226BF0.cpp',
)) + tuple(f'src/game/auto/80230000/{name}' for name in (
    'fn_802357E4.c', 'fn_80236334.c', 'fn_8023662C.c', 'fn_80236978.c', 'fn_80236D3C.c', 'fn_80237428.c',
    'fn_80237B3C.c', 'fn_80237C68.c', 'fn_80237C9C.c', 'fn_80237CB0.c', 'fn_80237CE4.c', 'fn_80237DE8.c',
    'fn_80238170.c', 'fn_80238184.c',
))
NATIVE_SOURCES: tuple[str, ...] = (
    'windows_audio.c', 'windows_audio_out.c', 'windows_threads.c', 'windows_os.c', 'windows_native_memory.c',
    'windows_arenas.c', 'memory_ranges.c', 'pointer_slots.c', 'windows_boot.c', 'windows_mtx.c', 'windows_msl.c',
)
DEPS = ROOT / '.local/aurora-win64/_deps'
# fe10_aurora.dll's own DLLs (tools/native/scripts/run_native_bench.ps1).
RUNTIME_DIRS: tuple[Path, ...] = (DEPS / 'dawn_prebuilt-src/bin', DEPS / 'nod_prebuilt-src/bin',
                                  DEPS / 'sdl3_prebuilt-src/bin', DEPS / 'png-build', DEPS / 'zlib-build')
VOLUME_TABLE = 0x80390B58
# With the console's quarter IDCT, c07's frames 30 to 120 are 50.0 to 51.9 dB from the exact decoding, at most 11
# levels apart (check_native_thp.py --retail-idct, report thp-20261206-snd-6); Aurora's own IDCT alone gives 51 dB.
RETAIL_PSNR_DB = 45.0
SAMPLE_RATE = 32000


def run(command: list[str], log: Path, cwd: Path | None = None) -> None:
    result = subprocess.run(command, cwd=cwd, capture_output=True, text=True, errors='replace')
    if result.returncode:
        log.write_text(' '.join(command) + '\n' + result.stdout + result.stderr, encoding='utf-8')
        raise SystemExit(f'build step failed, see {log}')


# ---- the player's sources ----

def overlaid_tree(sources: Path, tree: Path, report: Path) -> tuple[Path, bool]:
    """The VFS overlay to compile with: the compile's own, or that one with thp_edits applied on top."""
    base = sources / 'native-overlay.json'
    overlay = json.loads(base.read_text(encoding='utf-8'))
    rows = {row['name'].lower(): row for row in overlay['roots']}

    def current(relative: Path) -> str:
        row = rows.get((tree / relative).as_posix().lower())
        return Path(row['external-contents'] if row else tree / relative).read_text(encoding='utf-8')

    if NATIVE_HEADER in current(PLAYER_HEADER):
        return base, False
    texts: dict[Path, str] = {}

    def edit(relative: Path, old: str, new: str) -> None:
        text = texts.get(relative)
        if text is None:
            text = current(relative)
        if old not in text:
            raise SystemExit(f'thp_edits: {relative} lacks {old[:60]!r}')
        texts[relative] = text.replace(old, new)

    thp_edits(edit)
    folder = report / 'thp-overlay'
    for relative, text in texts.items():
        path = folder / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8', newline='\n')
        name = (tree / relative).as_posix()
        rows[name.lower()] = {'type': 'file', 'name': name, 'external-contents': path.as_posix()}
    overlay['roots'] = list(rows.values())
    vfs = report / 'thp-overlay.json'
    vfs.write_text(json.dumps(overlay), encoding='utf-8')
    return vfs, True


def overlay_flags(vfs: Path) -> list[str]:
    return ['-ivfsoverlay', str(vfs), '-include', str(NATIVE / 'memory_ranges.h'), '-I', str(NATIVE),
            '-DFE10_NATIVE_POINTER_SLOTS']


def compile_player(clang: Path, tree: Path, vfs: Path, report: Path) -> list[Path]:
    entries = json.loads((tree / 'compile_commands.json').read_text(encoding='utf-8'))
    jobs = {job.source: job for job in source_jobs(tree, entries, TARGET, all_sources=True)}
    objects = []
    for relative in PLAYER_SOURCES:
        obj = report / 'player' / (relative.replace('/', '_') + '.obj')
        obj.parent.mkdir(parents=True, exist_ok=True)
        run([str(clang), *jobs[relative].flags, '-DFE10_NONMATCHING', '-include', str(PRELUDE), '-DTARGET_PC=1',
             *overlay_flags(vfs), '-O1', '-g', '-Wno-everything', '-c', str(tree / relative), '-o', str(obj)],
            obj.with_suffix('.log'), tree)
        objects.append(obj)
    return objects


def compile_fallbacks(vfs: Path, tree: Path, report: Path) -> list[Path]:
    """Open and Prepare from the lot's staged sources. A lot made with thp_fallback_sources() has them already
    edited (an overlaid entry); otherwise the edits are applied here."""
    manifest = {entry['name']: entry for entry in
                json.loads((FALLBACK_LOT / 'manifest.json').read_text(encoding='utf-8'))}
    objects = []
    for name, adapt in THP_FALLBACKS.items():
        entry = manifest[name]
        source = Path(entry['source'])
        text = source.read_text(encoding='utf-8')
        if not entry.get('native_port_overlay'):
            text = adapt(text)
        staged = report / 'fallbacks' / (name + source.suffix)
        staged.parent.mkdir(parents=True, exist_ok=True)
        staged.write_text(text, encoding='utf-8', newline='\n')
        command = remap_moved_tool_paths(entry['command'])
        at = command.index('-c')
        flags = [flag for i, flag in enumerate(command[:at]) if flag != '-ivfsoverlay'
                 and (i == 0 or command[i - 1] != '-ivfsoverlay')]
        obj = staged.with_suffix('.obj')
        run([*flags, *overlay_flags(vfs), '-O1', '-g', '-Wno-everything', '-c', str(staged), '-o', str(obj)],
            staged.with_suffix('.log'), tree)
        objects.append(obj)
    return objects


def bridge_has_decoders(clang: Path, import_library: Path) -> bool:
    names = subprocess.run([str(clang.with_name('llvm-nm.exe')), str(import_library)], capture_output=True,
                           text=True, errors='replace').stdout
    return re.search(r'\bfn_8032A274\b', names) is not None


def compile_decoders(clang: Path, report: Path) -> list[Path]:
    """Aurora's THP decoders with the console's quarter IDCT."""
    folder = report / 'aurora-thp'
    folder.mkdir(parents=True, exist_ok=True)
    code = (AURORA / 'lib/dolphin/thp/THPDec.cpp').read_text(encoding='utf-8')
    if QUARTER_IDCT[0] not in code:
        raise SystemExit('THPDec.cpp: the quarter IDCT switch is not where expected')
    (folder / 'THPDec.cpp').write_text(code.replace(*QUARTER_IDCT), encoding='utf-8', newline='\n')
    objects = []
    for source in (folder / 'THPDec.cpp', AURORA / 'lib/dolphin/thp/THPAudio.cpp'):
        obj = folder / (source.stem + '.obj')
        run([str(clang.with_name('clang++.exe')), f'--target={TARGET}', '-std=c++20', '-O2', '-g', '-DFMT_HEADER_ONLY',
             '-DTARGET_PC=1', '-I', str(AURORA / 'include'), '-I', str(FMT), '-I', str(AURORA / 'lib/dolphin/thp'),
             '-c', str(source), '-o', str(obj)], obj.with_suffix('.log'))
        objects.append(obj)
    return objects


def label_sizes(labels: Path | None) -> dict[str, int]:
    if labels is None or not labels.is_file():
        return {}
    sizes = {}
    for line in labels.read_text(encoding='utf-8').splitlines()[1:]:
        fields = line.split('\t')
        if len(fields) > 3 and fields[3].isdigit():
            sizes[fields[0]] = int(fields[3])
    return sizes


def write_fixtures(clang: Path, names: list[str], sizes: dict[str, int], report: Path) -> Path:
    """Each function that nothing in the probe defines stops it with its name when reached; each label gets
    zeroed storage of its size in the link's generated labels (4096 bytes when unknown)."""
    lines = ['int printf(const char *, ...);', 'int fflush(void *);', '_Noreturn void exit(int);',
             'static _Noreturn void hit(const char *name) { printf("FIXTURE HIT: %s\\n", name); fflush(0); exit(3); }']
    for index, name in enumerate(names):
        if name.startswith(('lbl_', '_ZTV', '_ZTI', '_ZTS')):
            lines.append(f'_Alignas(32) unsigned char fixture_data_{index}[{max(sizes.get(name, 4096), 8)}] '
                         f'__asm__("{name}");')
        else:
            lines.append(f'void fixture_function_{index}(void) __asm__("{name}");')
            lines.append(f'void fixture_function_{index}(void) {{ hit("{name}"); }}')
    source = report / 'fixtures.c'
    source.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    obj = report / 'fixtures.o'
    subprocess.run([str(clang), f'--target={TARGET}', '-c', str(source), '-o', str(obj)], check=True)
    (report / 'fixtures.txt').write_text(''.join(f'{name}\n' for name in names), encoding='utf-8')
    return obj


def link(clang: Path, objects: list[Path], libraries: list[str], exe: Path, log: Path) -> tuple[int, list[str], str]:
    response = log.with_suffix('.rsp')
    response.write_text(''.join(f'"{path.as_posix()}"\n' for path in objects), encoding='utf-8')
    result = subprocess.run([str(clang.with_name('clang++.exe')), f'--target={TARGET}', '-fuse-ld=lld',
                             '-Wl,--no-demangle,--error-limit=0', f'@{response}', *libraries, '-o', str(exe)],
                            capture_output=True, text=True, errors='replace')
    output = result.stdout + result.stderr
    log.write_text(output, encoding='utf-8')
    return result.returncode, sorted(set(re.findall(r'undefined symbol: (\S+)', output))), output


def build(clang: Path, sources: Path, import_library: Path, labels: Path | None, report: Path) -> tuple[Path, dict]:
    summary = json.loads((sources / 'summary.json').read_text(encoding='utf-8'))
    tree = Path(summary['tree'])
    vfs, edited_here = overlaid_tree(sources, tree, report)
    player = compile_player(clang, tree, vfs, report)
    fallbacks = compile_fallbacks(vfs, tree, report)
    local_decoders = not bridge_has_decoders(clang, import_library)
    decoders = compile_decoders(clang, report) if local_decoders else []

    probe = report / 'check_native_thp_player.obj'
    run([str(clang.with_name('clang++.exe')), f'--target={TARGET}', '-std=gnu++17', '-O1', '-g', '-DTARGET_PC=1',
         '-I', str(NATIVE), *(['-DFE10_THP_LOCAL_DECODERS'] if local_decoders else []), '-c',
         str(ROOT / 'tools/native/checks/check_native_thp_player.cpp'), '-o', str(probe)], report / 'probe-compile.log')
    native = []
    for name in NATIVE_SOURCES:
        obj = report / 'native' / (Path(name).stem + '.o')
        obj.parent.mkdir(parents=True, exist_ok=True)
        run([str(clang), f'--target={TARGET}', '-O1', '-g', '-DTARGET_PC=1', '-I', str(NATIVE), '-c',
             str(NATIVE / name), '-o', str(obj)], obj.with_suffix('.log'))
        native.append(obj)
    objects_root = sources / 'objects' / TARGET
    sdk = [objects_root / (unit + '.obj') for unit in AUDIO_SDK_UNITS]
    missing = [str(path) for path in sdk if not path.is_file()]
    if missing:
        raise SystemExit(f'audio SDK objects missing from {sources}: {missing}')
    mixer = compile_ax_mixer(clang, TARGET, report / 'ax_mixer')
    everything = [probe, *player, *fallbacks, *decoders, *native, *mixer, *sdk]
    aliases = report / 'audio-aliases.obj'
    write_audio_alias_object(tree / 'config/RFEE01/units.json', clang, TARGET, aliases)
    everything.append(aliases)

    exe = bin_path('check-native-thp-player.exe')
    libraries = [import_library.resolve().as_posix()]
    status, undefined, output = link(clang, everything, libraries, exe, report / 'link-first.log')
    fixtures: list[str] = []
    if status:
        if not undefined:
            raise SystemExit(f'probe link failed: {report / "link-first.log"}\n{output[-3000:]}')
        fixtures = undefined
        everything.append(write_fixtures(clang, fixtures, label_sizes(labels), report))
        status, undefined, output = link(clang, everything, libraries, exe, report / 'link.log')
        if status:
            raise SystemExit(f'probe link failed with fixtures: {report / "link.log"}\n{output[-3000:]}')
    facts = dict(thp_edits_applied_by_probe=edited_here, decoders='probe' if local_decoders else 'bridge',
                 fixtures=len(fixtures), player_objects=len(player), fallback_objects=len(fallbacks))
    print(f'probe linked: {facts}')
    return exe, facts


# ---- comparisons ----

def dol_bytes(dol: bytes, address: int, size: int) -> bytes:
    """The bytes at `address` in a DOL (7 text and 11 data sections: offsets, addresses and sizes)."""
    offsets = struct.unpack_from('>18I', dol, 0)
    addresses = struct.unpack_from('>18I', dol, 0x48)
    sizes = struct.unpack_from('>18I', dol, 0x90)
    for offset, start, length in zip(offsets, addresses, sizes):
        if start <= address and address + size <= start + length:
            return dol[offset + address - start:offset + address - start + size]
    raise ValueError(f'0x{address:08X} is in no section of the DOL')


def check_volume_table(dol: Path) -> tuple[dict, bool]:
    table = struct.unpack('>128H', dol_bytes(dol.read_bytes(), VOLUME_TABLE, 256))
    formula = tuple(32768 * i * i // 16129 for i in range(128))
    differing = [i for i in range(128) if table[i] != formula[i]]
    return dict(entries=128, differing=differing, table_127=table[127]), not differing


def read_capture(path: Path) -> list[tuple[int, int]]:
    with wave.open(str(path), 'rb') as stream:
        if (stream.getnchannels(), stream.getsampwidth(), stream.getframerate()) != (2, 2, SAMPLE_RATE):
            raise ValueError('capture is not 32 kHz s16 stereo')
        frames = stream.readframes(stream.getnframes())
    values = struct.unpack(f'<{len(frames) // 2}h', frames)
    return list(zip(values[0::2], values[1::2]))


def compare_sound(capture: list[tuple[int, int]], reference: list[tuple[int, int]]) -> dict:
    """The capture walked against the reference from the first non-silent pair of each: equal pairs advance both,
    a silent pair of the capture where the reference is not silent is an underrun (only the capture advances),
    anything else a mismatch."""
    first_capture = next((i for i, pair in enumerate(capture) if pair != (0, 0)), None)
    first_reference = next((i for i, pair in enumerate(reference) if pair != (0, 0)), None)
    if first_capture is None or first_reference is None:
        return dict(capture_pairs=len(capture), silent=True)
    i, j = first_capture - min(first_capture, first_reference), first_reference - min(first_capture, first_reference)
    start = i
    silent_inserted = mismatches = 0
    first_mismatch = None
    while i < len(capture) and j < len(reference):
        if capture[i] == reference[j]:
            i += 1
            j += 1
        elif capture[i] == (0, 0):
            silent_inserted += 1
            i += 1
        else:
            if first_mismatch is None:
                first_mismatch = dict(capture_pair=i, reference_pair=j, capture=capture[i], reference=reference[j])
            mismatches += 1
            i += 1
            j += 1
    return dict(capture_pairs=len(capture), reference_pairs=len(reference), movie_starts_at_pair=start,
                movie_starts_at_ms=start * 1000 / SAMPLE_RATE, reference_pairs_played=j,
                silent_pairs_inserted=silent_inserted, mismatches=mismatches, first_mismatch=first_mismatch,
                peak=max(max(abs(a), abs(b)) for a, b in reference))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--sources', type=Path, required=True, help='native compile directory (summary.json)')
    parser.add_argument('--aurora-import-library', type=Path, required=True)
    parser.add_argument('--disc', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--dol', type=Path, help='RFEE01 revision 1 main.dol (volume table, AX tables)')
    parser.add_argument('--labels', type=Path, help="a native link's generated-labels.tsv (fixture sizes)")
    parser.add_argument('--movie', default='Movie/c07.thp', help='path under files/ on the disc')
    parser.add_argument('--frames', default='0,75,152', help='frames dumped and compared with the JPEG reference')
    parser.add_argument('--limit-ms', type=int, default=30000)
    parser.add_argument('--device', action='store_true', help='also play through the default output device')
    parser.add_argument('--runtime-dir', type=Path, action='append',
                        help="directories of fe10_aurora.dll's DLLs (default: Aurora's build dependencies)")
    args = parser.parse_args()

    sources = args.sources.resolve()
    summary = json.loads((sources / 'summary.json').read_text(encoding='utf-8'))
    clang = Path(summary['runs'][0]['command'][0])
    report = args.report.resolve()
    report.mkdir(parents=True, exist_ok=True)
    exe, facts = build(clang, sources, args.aurora_import_library, args.labels, report)

    checks: dict[str, bool] = {}
    result: dict = dict(build=facts, movie=args.movie)
    if args.dol:
        result['volume_table'], checks['volume_table_as_in_dol'] = check_volume_table(args.dol.resolve())

    temporary = Path(tempfile.mkdtemp(prefix='fe10-thp-player-'))
    try:
        disc = args.disc.resolve()
        subprocess.run([str(DTK), 'vfs', 'cp', '-q', f'{disc.name}:files/{args.movie}', f'{temporary.as_posix()}/'],
                       cwd=disc.parent, check=True)
        movie_path = temporary / Path(args.movie).name
        data = movie_path.read_bytes()
        layout = movie_layout(data)
        capture = report / 'capture.wav'
        capture.unlink(missing_ok=True)
        user = report / 'aurora-user'
        user.mkdir(exist_ok=True)
        env = dict(os.environ, FE10_DISC=str(disc), FE10_AUDIO_WAV=str(capture), FE10_AUDIO_STRICT='1',
                   FE10_AUDIO_DEVICE='1' if args.device else '0', FE10_AURORA_USER_DIR=str(user))
        env.pop('FE10_DOL', None)
        if args.dol:
            env['FE10_DOL'] = str(args.dol.resolve())
        env['PATH'] = os.pathsep.join([str(args.aurora_import_library.resolve().parent), str(clang.parent),
                                       *(str(path.resolve()) for path in args.runtime_dir or RUNTIME_DIRS),
                                       env['PATH']])
        wanted = [frame for frame in map(int, args.frames.split(',')) if frame < len(layout['frames'])]
        completed = subprocess.run([str(exe), args.movie, str(movie_path), temporary.as_posix(),
                                    ','.join(map(str, wanted)), str(args.limit_ms)],
                                   env=env, cwd=report, capture_output=True, text=True, errors='replace',
                                   timeout=args.limit_ms // 1000 + 120)
        log = completed.stdout + completed.stderr
        (report / 'run.log').write_text(log, encoding='utf-8')
        print('\n'.join(line for line in log.splitlines() if not line.startswith(('[info]', '  '))))
        checks['probe'] = completed.returncode == 0 and 'check_native_thp_player: ok' in completed.stdout
        result['exit_code'] = completed.returncode
        size = re.search(r'^PLAYER sizeof=(\d+)', completed.stdout, re.M)
        result['player_size'] = int(size[1]) if size else None
        checks['player_size_as_declared'] = result['player_size'] == ZERO_LAYOUTS['lbl_80420420']
        if args.labels:
            # The storage the game's link gives the player, from the same generated labels.
            result['player_link_storage'] = label_sizes(args.labels).get('lbl_80420420')
            checks['player_fits_link_storage'] = (result['player_link_storage'] or 0) >= (result['player_size'] or 1 << 30)

        if layout['audio']:
            reference: list[int] = []
            for components in layout['frames']:
                reference += sdk_audio_decode(data, components[1][0])
            # THPAudioDecode leaves each frame right then left, as the AI buffer holds it; the capture is left
            # then right (windows_audio_out.c).
            pairs = list(zip(reference[1::2], reference[0::2]))
            checks['capture'] = capture.is_file()
            if capture.is_file():
                sound = compare_sound(read_capture(capture), pairs)
                result['sound'] = sound
                checks['sound_not_silent'] = not sound.get('silent')
                if not sound.get('silent'):
                    checks['sound_identical'] = sound['mismatches'] == 0
                    checks['sound_complete'] = sound['reference_pairs_played'] == len(pairs)
                    checks['sound_no_underrun'] = sound['silent_pairs_inserted'] == 0

        images = []
        for frame in wanted:
            dump = temporary / f'frame{frame}.yuv'
            checks[f'frame{frame}_dumped'] = dump.is_file()
            if not dump.is_file():
                continue
            start, length = layout['frames'][frame][0]
            width, height, planes = jpeg_decode(data, start, start + length)
            shown = dump.read_bytes()
            luma, chroma = width * height, len(planes[1])
            compared = {name: compare_plane(shown[begin:begin + len(plane)], plane)
                        for name, plane, begin in (('y', planes[0], 0), ('u', planes[1], luma),
                                                   ('v', planes[2], luma + chroma))}
            images.append(dict(frame=frame, planes=compared))
            for name, plane in compared.items():
                checks[f'frame{frame}_{name}_psnr'] = (plane['psnr_db'] or float('inf')) >= RETAIL_PSNR_DB
        result['images'] = images
    finally:
        shutil.rmtree(temporary, ignore_errors=True)

    result['checks'] = checks
    (report / 'comparison.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({key: result[key] for key in result if key not in ('build',)}, indent=2))
    failed = [name for name, ok in checks.items() if not ok]
    print('check_native_thp_player.py: ' + ('ok' if not failed else 'FAILED ' + ', '.join(failed)))
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
