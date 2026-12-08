"""Build and run the probe of the whole sound path with real sounds of the disc (check_native_nw4r_sound.cpp),
then compare each capture with an independent decoding of the same sound.

Path exercised: nw4r::snd (the nw4r objects of a native compile, SoundArchivePlayer approximation included)
-> the SDK's AX -> the port's DSP (windows_audio.c) -> Recharged's AX mixer (native-port/ax_mixer) -> the AI block
-> windows_audio_out.c (FE10_AUDIO_WAV capture, and the device with --device). The sound archive and the stream
files are read from the disc image through Aurora's DVD (fe10_aurora.dll).

The cases are registered next to the reader of their reference (register_case): a wave sound of the archive at
32 kHz (resampling ratio 1), wave sounds at 22050 and 44100 Hz (resampled by the mixer's four-tap filter), and
stream sounds (.brstm read by nw4r's StrmPlayer on its task thread), from the start and from a block boundary.

References: the script copies the archive, and a stream's file, out of the disc with dtk into a temporary
directory outside the repository (deleted afterwards), finds the sound by its own parse (BRSAR sound table, group,
RWSD and wave info; or RSTM HEAD, channel table, ADPC and DATA blocks) and decodes its DSP-ADPCM samples. Each
capture is then compared twice:
- (a) mixer model: the same integer arithmetic as Recharged's mixer (its four-tap filter rows, resampling loop,
  envelope and volume products), applied to the script's decoding with the ratio and volumes read in the voice's
  parameter block. It proves the wiring, not the fidelity to the console (the console's filter ROM is absent);
- (b) ideal model: the decoding resampled by a long band-limited interpolator, with nw4r's gain. At ratio 1 this is
  the sample itself, two samples late (the filter's delay).
"""

import argparse
import json
import math
import operator
import os
from collections.abc import Callable
from dataclasses import dataclass, field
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
from native_audio_sdk_overlay import AUDIO_SDK_UNITS, write_audio_alias_object  # noqa: E402
from native_ax_mixer import compile_ax_mixer  # noqa: E402
from native_bin import bin_path  # noqa: E402
from native_link_public import nw4r_native_flags  # noqa: E402
from native_nw4r_aliases import nw4r_aliases  # noqa: E402
from native_nw4r_overlay import is_nw4r_unit  # noqa: E402
from native_nw4r_sap_approximation import SAP_SOURCE  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
NATIVE = ROOT / 'native-port'
TARGET = 'x86_64-w64-windows-gnu'
DTK = ROOT / '.local/bin/dtk.exe'
ARCHIVE_PATH = 'Sound/sound_us.brsar'  # the game's archive (string of the DOL)
NATIVE_SOURCES: tuple[str, ...] = (
    'windows_audio.c', 'windows_audio_out.c', 'windows_threads.c', 'windows_os.c', 'windows_native_memory.c',
    'windows_arenas.c', 'memory_ranges.c', 'pointer_slots.c', 'windows_boot.c', 'windows_mtx.c',
)
SAMPLE_RATE = 32000
AX_FRAME = 96
# nw4r ramps vL/vR from 0 over the voice's first frame (AxVoice::SyncAxVoice) and the envelope from its initial
# value: the first frames are not compared.
SKIP_SAMPLES = 4 * AX_FRAME
# The mixer model takes the voice's parameters the probe reads at its tenth frame (ObserveVoices). A stream's
# track volume still rises from 0 in its fifth frame (StrmSound::InitParam, MoveValue over one update).
MIXER_SKIP_SAMPLES = 10 * AX_FRAME


# ---- build ----

def link(clang: Path, objects: list[Path], libraries: list[str], exe: Path, log: Path) -> tuple[int, list[str]]:
    response = log.with_suffix('.rsp')
    response.write_text(''.join(f'"{path.as_posix()}"\n' for path in objects), encoding='utf-8')
    result = subprocess.run([str(clang.with_name('clang++.exe')), f'--target={TARGET}', '-fuse-ld=lld',
                             '-Wl,--no-demangle,--error-limit=0', f'@{response}', *libraries, '-o', str(exe)],
                            capture_output=True, text=True, errors='replace')
    log.write_text(result.stdout + result.stderr, encoding='utf-8')
    return result.returncode, sorted(set(re.findall(r'undefined symbol: (\S+)', result.stdout + result.stderr)))


def write_fixtures(clang: Path, names: list[str], report: Path) -> Path:
    """Each symbol that nothing in the probe defines stops the probe with its name when reached."""
    lines = ['int printf(const char *, ...);', 'int fflush(void *);', '_Noreturn void exit(int);',
             'static _Noreturn void hit(const char *name) { printf("FIXTURE HIT: %s\\n", name); fflush(0); exit(3); }']
    for index, name in enumerate(names):
        if name.startswith(('lbl_', '_ZTV', '_ZTI', '_ZTS')):
            lines.append(f'_Alignas(16) unsigned char fixture_data_{index}[4096] __asm__("{name}");')
        else:
            lines.append(f'void fixture_function_{index}(void) __asm__("{name}");')
            lines.append(f'void fixture_function_{index}(void) {{ hit("{name}"); }}')
    source = report / 'fixtures.c'
    source.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    obj = report / 'fixtures.o'
    subprocess.run([str(clang), f'--target={TARGET}', '-c', str(source), '-o', str(obj)], check=True)
    (report / 'fixtures.txt').write_text(''.join(f'{name}\n' for name in names), encoding='utf-8')
    return obj


def build(clang: Path, sources: Path, import_library: Path, report: Path) -> Path:
    summary = json.loads((sources / 'summary.json').read_text(encoding='utf-8'))
    tree = Path(summary['tree'])
    objects_root = sources / 'objects' / TARGET
    compiled = sorted(objects_root.rglob('*.obj'))
    nw4r = [path for path in compiled
            if is_nw4r_unit(path.relative_to(objects_root).as_posix().removesuffix('.obj'))
            or path.name == Path(SAP_SOURCE).name + '.obj']
    sdk = [objects_root / (unit + '.obj') for unit in AUDIO_SDK_UNITS]
    missing = [str(path) for path in sdk if not path.is_file()]
    if missing or not nw4r:
        raise SystemExit(f'objects missing from {sources}: {missing or "nw4r"}')

    probe = report / 'check_native_nw4r_sound.obj'
    subprocess.run([str(clang), *nw4r_native_flags(sources, tree), '-Wno-everything', '-O1', '-g', '-c',
                    str(ROOT / 'tools/native/checks/check_native_nw4r_sound.cpp'), '-o', str(probe)], check=True, cwd=tree)
    native = []
    for name in NATIVE_SOURCES:
        obj = report / (Path(name).stem + '.o')
        subprocess.run([str(clang), f'--target={TARGET}', '-O1', '-g', '-DTARGET_PC=1', '-I', str(NATIVE), '-c',
                        str(NATIVE / name), '-o', str(obj)], check=True)
        native.append(obj)
    mixer = compile_ax_mixer(clang, TARGET, report / 'ax_mixer')
    everything = [probe, *native, *mixer, *nw4r, *sdk]
    # What nw4r and the SDK call by their SDK names and the port defines under the game's (OSCreateThread is
    # fn_8031FC48 in windows_threads.c): the link's own aliases.
    aliases = nw4r_aliases(tree, clang, nw4r, [*nw4r, *sdk], everything, report)
    alias_object = report / 'audio-aliases.obj'
    write_audio_alias_object(tree / 'config/RFEE01/units.json', clang, TARGET, alias_object, aliases)
    everything.append(alias_object)

    exe = bin_path('check-nw4r-sound.exe')
    libraries = [import_library.resolve().as_posix()]
    status, undefined = link(clang, everything, libraries, exe, report / 'link-first.log')
    fixtures: list[str] = []
    if status:
        if not undefined:
            raise SystemExit(f'probe link failed: {report / "link-first.log"}')
        fixtures = undefined
        everything.append(write_fixtures(clang, fixtures, report))
        status, undefined = link(clang, everything, libraries, exe, report / 'link.log')
        if status:
            raise SystemExit(f'probe link failed with fixtures: {report / "link.log"}')
    print(f'probe linked: {len(nw4r)} nw4r objects, {len(sdk)} SDK objects, {len(fixtures)} fixtures')
    return exe


# ---- reading the files ----

def u16(data: bytes, at: int) -> int:
    return struct.unpack_from('>H', data, at)[0]


def s16(data: bytes, at: int) -> int:
    return struct.unpack_from('>h', data, at)[0]


def u32(data: bytes, at: int) -> int:
    return struct.unpack_from('>I', data, at)[0]


def f32(data: bytes, at: int) -> float:
    return struct.unpack_from('>f', data, at)[0]


def data_ref(data: bytes, at: int, base: int) -> int:
    """Util::DataRef of a file: (u8 kind, u8 type, u16, u32 value); kind 1 is an offset from `base`."""
    if data[at] != 1:
        raise ValueError(f'data reference at 0x{at:X} is of kind {data[at]}, not an offset')
    return base + u32(data, at + 4)


def table_items(data: bytes, at: int, base: int) -> list[int]:
    return [data_ref(data, at + 4 + 8 * i, base) for i in range(u32(data, at))]


def adpcm_info(data: bytes, at: int) -> dict:
    """AdpcmInfo (snd_Types.h): 16 coefficients, gain, pred/scale, yn1, yn2, then the loop context."""
    return dict(coefficients=[(s16(data, at + 4 * i), s16(data, at + 4 * i + 2)) for i in range(8)],
                gain=u16(data, at + 0x20), pred_scale=u16(data, at + 0x22), yn1=s16(data, at + 0x24),
                yn2=s16(data, at + 0x26))


class SoundArchive:
    """The parts of a BRSAR the probe's sounds need (snd_SoundArchiveFile.h)."""

    def __init__(self, data: bytes) -> None:
        if data[:4] != b'RSAR':
            raise ValueError('not a sound archive')
        self.data = data
        symbols, info_block = u32(data, 0x10), u32(data, 0x18)
        self.info, self.strings_base = info_block + 8, symbols + 8
        self.string_table = self.strings_base + u32(data, self.strings_base)
        self.sounds = table_items(data, data_ref(data, self.info, self.info), self.info)
        self.files = table_items(data, data_ref(data, self.info + 0x18, self.info), self.info)
        self.groups = table_items(data, data_ref(data, self.info + 0x20, self.info), self.info)

    def label(self, string_id: int) -> str:
        if string_id == 0xFFFFFFFF:
            return ''
        at = self.strings_base + u32(self.data, self.string_table + 4 + 4 * string_id)
        return self.data[at:self.data.index(b'\0', at)].decode('ascii')

    def sound(self, label: str) -> tuple[int, int]:
        return next((i, at) for i, at in enumerate(self.sounds) if self.label(u32(self.data, at)) == label)

    def group(self, label: str) -> tuple[int, int]:
        return next((i, at) for i, at in enumerate(self.groups) if self.label(u32(self.data, at)) == label)

    def external_file(self, file_id: int) -> tuple[str, int]:
        info = self.files[file_id]
        path = data_ref(self.data, info + 0xC, self.info)
        return self.data[path:self.data.index(b'\0', path)].decode('ascii'), u32(self.data, info)


def read_wave_sound(archive: SoundArchive, group_label: str, sound_label: str) -> dict:
    """The wave of a wave sound, as nw4r finds it (snd_SoundArchiveFile.h, snd_WsdFile.h, snd_WaveFile.h)."""
    data, info = archive.data, archive.info
    sound_id, sound = archive.sound(sound_label)
    group_id, group = archive.group(group_label)
    if data[sound + 0x16] != 3:
        raise ValueError(f'{sound_label} is not a wave sound')
    file_id = u32(data, sound + 4)
    item = next(at for at in table_items(data, data_ref(data, group + 0x20, info), info) if u32(data, at) == file_id)
    rwsd = u32(data, group + 0x10) + u32(data, item + 4)
    wave_data = u32(data, group + 0x18) + u32(data, item + 0xC)
    if data[rwsd:rwsd + 4] != b'RWSD' or u16(data, rwsd + 6) != 0x0102:
        raise ValueError('the sound file is not an RWSD 1.2')
    wave_sound_info = data_ref(data, sound + 0x18, info)
    sub_number = struct.unpack_from('>i', data, wave_sound_info)[0]
    data_block = rwsd + u32(data, rwsd + 0x10)
    wave_block = rwsd + u32(data, rwsd + 0x18)
    block_base = data_block + 8
    wsd = data_ref(data, data_block + 0xC + 8 * sub_number, block_base)
    wsd_info = data_ref(data, wsd, block_base)
    notes = data_ref(data, wsd + 0x10, block_base)
    if u32(data, notes) != 1:
        raise ValueError('the probe expects one note')
    note = data_ref(data, notes + 4, block_base)
    wave_info = wave_block + u32(data, wave_block + 0xC + 4 * struct.unpack_from('>i', data, note)[0])
    channels = data[wave_info + 2]
    loop_end = u32(data, wave_info + 0xC)
    samples = loop_end // 16 * 14 + loop_end % 16 - 2 + 1
    channel_table = wave_info + u32(data, wave_info + 0x10)
    channel_data = []
    for channel in range(channels):
        channel_info = wave_info + u32(data, channel_table + 4 * channel)
        start = wave_data + u32(data, wave_info + 0x14) + u32(data, channel_info)
        channel_data.append(dict(adpcm_info(data, wave_info + u32(data, channel_info + 4)),
                                 bytes=data[start:start + (samples + 13) // 14 * 8]))
    return dict(
        sound_id=sound_id, group_id=group_id, sound_volume=data[sound + 0x14], pan_mode=data[sound + 0x28],
        pan_curve=data[sound + 0x29], wsd_pitch=f32(data, wsd_info), wsd_pan=data[wsd_info + 4],
        fx_send=list(data[wsd_info + 6:wsd_info + 9]), main_send=data[wsd_info + 9],
        attack=data[note + 4], decay=data[note + 5], sustain=data[note + 6], release=data[note + 7],
        hold=data[note + 8], original_key=data[note + 0xC], note_volume=data[note + 0xD], note_pan=data[note + 0xE],
        note_pitch=f32(data, note + 0x10), format=data[wave_info], loop=data[wave_info + 1], channels=channels,
        sample_rate=(data[wave_info + 3] << 16) + u16(data, wave_info + 4), samples=samples, channel_data=channel_data)


def read_stream_sound(archive: SoundArchive, sound_label: str) -> dict:
    """A stream sound of the archive (StrmSoundInfo of version 1.4) and its external file."""
    data, info = archive.data, archive.info
    sound_id, sound = archive.sound(sound_label)
    if data[sound + 0x16] != 2:
        raise ValueError(f'{sound_label} is not a stream sound')
    strm_info = data_ref(data, sound + 0x18, info)
    path, size = archive.external_file(u32(data, sound + 4))
    return dict(sound_id=sound_id, sound_volume=data[sound + 0x14], pan_mode=data[sound + 0x28],
                pan_curve=data[sound + 0x29], start_position=u32(data, strm_info),
                alloc_channels=u16(data, strm_info + 4), alloc_tracks=u16(data, strm_info + 6), path=path,
                file_size=size)


def read_rstm(data: bytes, first_block: int) -> dict:
    """An RSTM file (snd_StrmFile.h): the HEAD block's three references (data info, track table, channel table),
    each channel's AdpcmInfo, the ADPC block's per-block histories and the DATA blocks, interleaved by channel.
    The channel bytes are gathered from `first_block` on, at the offsets StrmPlayer::UpdateLoadingBlockIndex and
    LoadStreamData read them."""
    if data[:4] != b'RSTM' or u16(data, 4) != 0xFEFF:
        raise ValueError('not a big-endian RSTM file')
    head, adpc = u32(data, 0x10), u32(data, 0x18)
    if data[head:head + 4] != b'HEAD' or data[adpc:adpc + 4] != b'ADPC':
        raise ValueError('RSTM blocks not where the header says')
    base = head + 8
    strm = data_ref(data, head + 0x8, base)
    track_table = data_ref(data, head + 0x10, base)
    channel_table = data_ref(data, head + 0x18, base)
    names = ('format', 'loop', 'channels', 'rate24', 'rate', 'block_header_offset', 'loop_start', 'loop_end',
             'data_offset', 'blocks', 'block_size', 'block_samples', 'last_block_size', 'last_block_samples',
             'last_block_padded_size', 'adpcm_interval', 'adpcm_data_size')
    info = dict(zip(names, struct.unpack_from('>BBBBHHIIIIIIIIIII', data, strm)))
    info['sample_rate'] = (info.pop('rate24') << 16) + info.pop('rate')
    track_type = data[track_table + 1]
    track = data_ref(data, track_table + 4, base)
    info['track'] = (dict(volume=127, pan=64, channels=data[track]) if track_type == 0 else
                     dict(volume=data[track], pan=data[track + 1], channels=data[track + 8]))
    info['track_type'] = track_type
    if data[channel_table] != info['channels']:
        raise ValueError('channel table and data info disagree')
    channels = info['channels']
    channel_data = []
    stride = info['block_header_offset'] + info['block_size'] * channels
    for channel in range(channels):
        channel_info = data_ref(data, channel_table + 4 + 8 * channel, base)
        adpcm = adpcm_info(data, data_ref(data, channel_info, base))
        if first_block:
            history = adpc + 8 + (first_block * channels + channel) * 4
            adpcm['yn1'], adpcm['yn2'] = s16(data, history), s16(data, history + 2)
        payload = bytearray()
        for block in range(first_block, info['blocks']):
            size = info['block_size'] if block < info['blocks'] - 1 else info['last_block_padded_size']
            at = info['data_offset'] + block * stride + info['block_header_offset'] + channel * size
            payload += data[at:at + size]
        channel_data.append(dict(adpcm, bytes=bytes(payload)))
    info['samples'] = (info['blocks'] - 1 - first_block) * info['block_samples'] + info['last_block_samples']
    info['adpc_histories'] = {
        block: [(s16(data, adpc + 8 + (block * channels + c) * 4), s16(data, adpc + 10 + (block * channels + c) * 4))
                for c in range(channels)] for block in range(info['blocks'])}
    return dict(info, channel_data=channel_data)


def decode_adpcm(channel: dict, samples: int) -> list[int]:
    """DSP-ADPCM: 8-byte frames, a predictor/scale byte then 14 nibbles; Q11 coefficients, rounding, 16-bit
    saturation."""
    out: list[int] = []
    history1, history2 = channel['yn1'], channel['yn2']
    data = channel['bytes']
    for frame in range(0, len(data), 8):
        header = data[frame]
        c1, c2 = channel['coefficients'][header >> 4]
        scale = 1 << (header & 15)
        for i in range(14):
            if len(out) == samples:
                return out
            byte = data[frame + 1 + i // 2]
            nibble = byte >> 4 if i % 2 == 0 else byte & 15
            residual = nibble - 16 if nibble >= 8 else nibble
            value = (residual * scale * 2048 + c1 * history1 + c2 * history2 + 1024) >> 11
            value = max(-32768, min(32767, value))
            history2, history1 = history1, value
            out.append(value)
    return out


class DiscFiles:
    """Files copied out of the disc image by dtk into one temporary directory, each once."""

    def __init__(self, disc: Path, into: Path) -> None:
        self.disc = disc
        self.into = into

    def read(self, path: str) -> bytes:
        target = self.into / path
        if not target.is_file():
            target.parent.mkdir(parents=True, exist_ok=True)
            subprocess.run([str(DTK), 'vfs', 'cp', '-q', f'{self.disc.name}:files/{path}',
                            f'{target.parent.as_posix()}/'], cwd=self.disc.parent, check=True)
        return target.read_bytes()


# ---- the mixer's arithmetic (model a) ----

def native_filter_rows() -> list[list[list[int]]]:
    """NativeWindowedSinc4TapV1 (native-port/ax_mixer/platform/ax_native_filter.cpp), designed the same way:
    three banks of 128 phases, a sinc of cutoff (bank + 2) / 8 windowed by sinc(d / 2), rounded to Q15, then the
    DC residual given to the closest tap with headroom (ties to the higher index)."""
    def sinc(value: float) -> float:
        return 1.0 if value == 0 else math.sin(math.pi * value) / (math.pi * value)

    def llround(value: float) -> int:
        whole = math.floor(abs(value))
        whole += 1 if abs(value) - whole >= 0.5 else 0
        return int(math.copysign(whole, value))

    banks: list[list[list[int]]] = []
    for bank in range(3):
        rows: list[list[int]] = []
        for phase in range(128):
            cutoff = (bank + 2) / 8
            center = 1.0 + phase / 128
            weights = [2 * cutoff * sinc(2 * cutoff * (tap - center)) * sinc((tap - center) / 2) for tap in range(4)]
            total = 0.0
            for weight in weights:
                total += weight
            row = [max(-32768, min(32767, llround(weight * 32768 / total))) for weight in weights]
            residual = 32768 - sum(row)
            while residual:
                selected, closest = 4, math.inf
                for tap in range(4):
                    if (residual > 0 and row[tap] == 32767) or (residual < 0 and row[tap] == -32768):
                        continue
                    if abs(tap - center) <= closest:
                        selected, closest = tap, abs(tap - center)
                step = 1 if residual > 0 else -1
                row[selected] += step
                residual -= step
            rows.append(row)
        banks.append(rows)
    if banks[2][0] != [0, 32767, 1, 0]:
        raise AssertionError(f'filter design differs from the mixer\'s: bank 2 phase 0 is {banks[2][0]}')
    return banks


def saturate(value: int) -> int:
    return max(-32768, min(32767, value))


def mixer_model(samples: list[int], ratio: int, bank: int, envelope: int, volumes: tuple[int, int],
                rows: list[list[list[int]]]) -> tuple[list[int], list[int]]:
    """The voice's output from its first AX frame on, by the mixer's own arithmetic (ax_active_voice.cpp):
    per output sample, the 16.16 position advances by `ratio` and its integer part pushes that many decoded samples
    into a four-sample history; the row of the fraction's top 7 bits gives four doubled products, floored by 2^16
    and saturated. Then the envelope (unsigned Q15) and each side's volume (unsigned Q15), floored. The main bus of
    one voice reaches the AI unchanged (master gain 0x8000, ax_frame_commands.cpp). After the last sample the
    rest of that frame runs on zeros and the voice stops (the end IRQ of the microcode)."""
    history = [0, 0, 0, 0]
    fraction = 0
    consumed = 0
    ended = False
    left: list[int] = []
    right: list[int] = []
    taps_of = rows[bank]
    while not ended:
        for _ in range(AX_FRAME):
            position = fraction + ratio
            fraction = position & 0xFFFF
            for _ in range(position >> 16):
                sample = 0
                if consumed < len(samples):
                    sample = samples[consumed]
                    consumed += 1
                    ended = consumed == len(samples)
                history = [history[1], history[2], history[3], sample]
            taps = taps_of[fraction >> 9]
            resampled = saturate((history[0] * taps[0] + history[1] * taps[1] + history[2] * taps[2]
                                  + history[3] * taps[3]) * 2 // 65536)
            enveloped = saturate(resampled * envelope // 32768)
            left.append(enveloped * volumes[0] // 32768)
            right.append(enveloped * volumes[1] // 32768)
    return left, right


# ---- the ideal interpolation (model b) ----

def bessel_i0(x: float) -> float:
    total, term, k = 1.0, 1.0, 1
    while term > 1e-17 * total:
        term *= (x / (2 * k)) ** 2
        total += term
        k += 1
    return total


IDEAL_HALF_WIDTH = 64
IDEAL_PHASES = 1024
IDEAL_BETA = 9.0


def ideal_resample(samples: list[int], ratio: int, count: int) -> list[float]:
    """samples evaluated at t_k = (k + 1) ratio / 2^16 - 3, the position the mixer's filter interpolates for output
    k (its centre is between its second and third history samples, 1 + fraction past the oldest), by a Kaiser-
    windowed sinc (beta 9, 64 samples each side) cut at the output's Nyquist frequency or the input's, whichever is
    lower. The fraction is rounded to 1/1024 of a sample (timing error under 4.9e-4 sample). At ratio 1 every t_k is
    an integer and the result is the sample itself."""
    step = ratio / 65536
    margin = IDEAL_HALF_WIDTH + 4
    padded = [0] * margin + samples + [0] * margin

    def at(index: int) -> int:
        return padded[index + margin] if 0 <= index + margin < len(padded) else 0

    if ratio == 0x10000:
        return [float(at(k - 2)) for k in range(count)]
    cutoff = 0.5 * min(1.0, 1.0 / step)
    norm = bessel_i0(IDEAL_BETA)
    kernels: list[list[float]] = []
    for phase in range(IDEAL_PHASES + 1):
        frac = phase / IDEAL_PHASES
        row = []
        for j in range(-IDEAL_HALF_WIDTH + 1, IDEAL_HALF_WIDTH + 1):
            d = frac - j
            ratio_d = d / IDEAL_HALF_WIDTH
            window = bessel_i0(IDEAL_BETA * math.sqrt(1 - ratio_d * ratio_d)) / norm if abs(ratio_d) < 1 else 0.0
            arg = 2 * cutoff * d
            row.append(2 * cutoff * (1.0 if arg == 0 else math.sin(math.pi * arg) / (math.pi * arg)) * window)
        kernels.append(row)
    out: list[float] = []
    width = 2 * IDEAL_HALF_WIDTH
    for k in range(count):
        t = (k + 1) * step - 3
        whole = math.floor(t)
        phase = round((t - whole) * IDEAL_PHASES)
        if phase == IDEAL_PHASES:
            whole, phase = whole + 1, 0
        first = whole - IDEAL_HALF_WIDTH + 1
        if 0 <= first + margin and first + margin + width <= len(padded):
            window_samples = padded[first + margin:first + margin + width]
        else:
            window_samples = [at(first + j) for j in range(width)]
        out.append(sum(map(operator.mul, kernels[phase], window_samples)))
    return out


LOW_PASS_HALF_WIDTH = 160
# Transition band of that low-pass at 32 kHz: (A - 8) / (2.285 * 2 pi * 320 taps) cycles per sample with A = 90 dB.
LOW_PASS_TRANSITION_HZ = 570


def low_pass(signal: list[float], cutoff: float, half_width: int = LOW_PASS_HALF_WIDTH) -> list[float]:
    """Kaiser-windowed sinc low-pass (beta 9) at `cutoff` cycles per sample, zero phase."""
    norm = bessel_i0(IDEAL_BETA)
    taps = []
    for j in range(-half_width, half_width + 1):
        r = j / (half_width + 1)
        window = bessel_i0(IDEAL_BETA * math.sqrt(1 - r * r)) / norm
        arg = 2 * cutoff * j
        taps.append(2 * cutoff * (1.0 if arg == 0 else math.sin(math.pi * arg) / (math.pi * arg)) * window)
    total = sum(taps)
    taps = [t / total for t in taps]
    padded = [0.0] * half_width + signal + [0.0] * half_width
    width = len(taps)
    return [sum(map(operator.mul, taps, padded[i:i + width])) for i in range(len(signal))]


def filter_deviation(row_bank: list[list[int]], frequency: float) -> float:
    """Worst relative error of the four-tap filter on a sinusoid of `frequency` (cycles per input sample) against
    the exact value at the position interpolated: over the 128 rows, and over the true fraction inside each row's
    1/128 (the mixer takes the row of the fraction's top 7 bits, a truncation)."""
    worst = 0.0
    for phase, taps in enumerate(row_bank):
        for late in (0.0, 0.5 / 128, 1.0 / 128):
            position = 1.0 + phase / 128 + late
            response = sum(t / 32768 * complex(math.cos(2 * math.pi * frequency * (i - position)),
                                                -math.sin(2 * math.pi * frequency * (i - position)))
                           for i, t in enumerate(taps))
            worst = max(worst, abs(response - 1))
    return worst


def flat_band_edge(row_bank: list[list[int]], input_rate: int, tolerance: float) -> int:
    """The highest frequency, in Hz and by steps of 100, below which filter_deviation stays within `tolerance`."""
    edge = 0
    for hz in range(100, min(SAMPLE_RATE, input_rate) // 2, 100):
        if filter_deviation(row_bank, hz / input_rate) > tolerance:
            break
        edge = hz
    return edge


# ---- comparison ----

def read_capture(path: Path) -> tuple[list[int], list[int]]:
    with wave.open(str(path), 'rb') as stream:
        if (stream.getnchannels(), stream.getsampwidth(), stream.getframerate()) != (2, 2, SAMPLE_RATE):
            raise ValueError('capture is not 32 kHz s16 stereo')
        frames = stream.readframes(stream.getnframes())
    values = struct.unpack(f'<{len(frames) // 2}h', frames)
    return list(values[0::2]), list(values[1::2])


def parse_fields(line: str | None) -> dict[str, int]:
    if not line:
        return {}
    return {key: int(value, 0) for key, value in re.findall(r'(\w+)=(-?(?:0x[0-9A-Fa-f]+|\d+))\b', line)}


def find_voice_start(left: list[int], model: list[int]) -> int | None:
    """The capture's AX frame boundary where the model fits best, from up to 64 frames before the first non-zero
    output (a sound may begin with silence), over the 8192 outputs that follow it."""
    first = next((i for i, v in enumerate(left) if v), None)
    model_first = next((i for i, v in enumerate(model) if v), None)
    if first is None or model_first is None:
        return None
    candidates = range(max(0, (first - model_first - 64 * AX_FRAME) // AX_FRAME * AX_FRAME), first + 1, AX_FRAME)

    def residual(start: int) -> float:
        total = 0
        for k in range(max(SKIP_SAMPLES, first - start), min(len(model), first - start + 8192)):
            total += abs((left[start + k] if start + k < len(left) else 0) - model[k])
        return total

    return min(candidates, key=residual)


def compare_mixer_model(left: list[int], right: list[int], start: int, model: tuple[list[int], list[int]]) -> dict:
    out: dict = dict(compared_samples=len(model[0]) - MIXER_SKIP_SAMPLES, skip=MIXER_SKIP_SAMPLES)
    for name, channel, expected in (('left', left, model[0]), ('right', right, model[1])):
        errors = [(channel[start + k] if start + k < len(channel) else math.inf) - expected[k]
                  for k in range(MIXER_SKIP_SAMPLES, len(expected))]
        finite = all(math.isfinite(e) for e in errors)
        out[name] = dict(max_abs_error=max(abs(e) for e in errors),
                         rms_error=math.sqrt(sum(e * e for e in errors) / len(errors)) if finite else math.inf,
                         exact_samples=sum(1 for e in errors if e == 0))
    return out


def compare_ideal(left: list[int], right: list[int], start: int, ideal: list[float], model_gain: float,
                  end: int, low_band: float | None) -> dict:
    """capture[start + k] against model_gain * ideal[k], for SKIP_SAMPLES <= k < end. Also: the least-squares gain,
    the error relative to the signal, the correlation and, when `low_band` is given (cycles per output sample), the
    relative error of both low-passed there."""
    out: dict = dict(model_gain=model_gain, compared_samples=end - SKIP_SAMPLES)
    reference = ideal[SKIP_SAMPLES:end]
    band = slice(LOW_PASS_HALF_WIDTH, len(reference) - LOW_PASS_HALF_WIDTH)
    low_signal = low_pass([model_gain * x for x in reference], low_band) if low_band is not None else []
    low_sig = math.sqrt(sum(s * s for s in low_signal[band]) / max(1, len(low_signal[band])))
    for name, channel in (('left', left), ('right', right)):
        captured = [channel[start + k] if start + k < len(channel) else 0 for k in range(SKIP_SAMPLES, end)]
        fitted = sum(map(operator.mul, captured, reference)) / max(1e-9, sum(x * x for x in reference))
        errors = [c - model_gain * x for c, x in zip(captured, reference)]
        signal = math.sqrt(sum((model_gain * x) ** 2 for x in reference) / len(reference))
        rms = math.sqrt(sum(e * e for e in errors) / len(errors))
        mean_c, mean_r = sum(captured) / len(captured), sum(reference) / len(reference)
        covariance = sum((c - mean_c) * (x - mean_r) for c, x in zip(captured, reference))
        spread = math.sqrt(sum((c - mean_c) ** 2 for c in captured) * sum((x - mean_r) ** 2 for x in reference))
        result = dict(fitted_gain=fitted, max_abs_error=max(abs(e) for e in errors), rms_error=rms,
                      signal_rms=signal, relative_error=rms / signal if signal else math.inf,
                      snr_db=20 * math.log10(signal / rms) if 0 < rms and signal else None,
                      correlation=covariance / spread if spread else 0.0, peak=max(abs(c) for c in captured))
        if low_band is not None:
            low_errors = low_pass(errors, low_band)
            low_rms = math.sqrt(sum(e * e for e in low_errors[band]) / max(1, len(low_errors[band])))
            result['low_band_hz'] = low_band * SAMPLE_RATE
            result['low_band_relative_error'] = low_rms / low_sig if low_sig else math.inf
            result['low_band_signal_fraction'] = low_sig / signal if signal else 0.0
        out[name] = result
    return out


def f32_round(value: float) -> float:
    return struct.unpack('<f', struct.pack('<f', value))[0]


def nw4r_ratio(sample_rate: int) -> tuple[int, int]:
    """AxVoice::SetSrc (initial) and SetSrcType(SRC_4TAP_AUTO) at pitch 1: the f32 ratio rate / 32000, truncated
    to 16.16, and the bank 0 (8K) above 4/3, 1 (12K) above 1, else 2 (16K)."""
    ratio = f32_round(f32_round(float(sample_rate)) / f32_round(32000.0))
    bank = 0 if ratio > f32_round(4.0 / 3.0) else 1 if ratio > 1.0 else 2
    return int(f32_round(65536 * ratio)), bank


# ---- the cases ----

@dataclass(frozen=True)
class Reference:
    """A mono sound decoded by the script, what its file says, and whether the gain model of compare holds."""
    samples: list[int]
    sample_rate: int
    facts: dict
    fits_model: bool
    extra_checks: dict[str, bool] = field(default_factory=dict)


@dataclass(frozen=True)
class ProbeCase:
    name: str
    group: str  # '-': no group to load
    sound: str
    play_ms: int
    reference: Callable[[SoundArchive, DiscFiles, str], Reference]  # (archive, disc files, probe output)
    start_offset: int = 0
    description: str = ''


CASES: dict[str, ProbeCase] = {}


def register_case(case: ProbeCase) -> None:
    if case.name in CASES:
        raise ValueError(f'probe case {case.name} registered twice')
    CASES[case.name] = case


def wave_sound_reference(group: str, sound: str) -> Callable[[SoundArchive, DiscFiles, str], Reference]:
    def read(archive: SoundArchive, files: DiscFiles, output: str) -> Reference:
        facts = read_wave_sound(archive, group, sound)
        channel_data = facts.pop('channel_data')
        facts['adpcm_gain'] = [channel['gain'] for channel in channel_data]
        # The model: one channel, centred, every volume at the top, envelope flat, no loop.
        fits = (facts['channels'] == 1 and facts['format'] == 2 and facts['wsd_pitch'] == 1.0
                and facts['note_pitch'] == 1.0 and facts['loop'] == 0 and facts['sound_volume'] == 127
                and facts['note_volume'] == 127 and facts['wsd_pan'] == 64 and facts['note_pan'] == 64
                and facts['pan_curve'] == 0 and facts['fx_send'] == [0, 0, 0] and facts['main_send'] == 127
                and facts['attack'] == 127 and facts['sustain'] == 127 and facts['hold'] == 0)
        return Reference(decode_adpcm(channel_data[0], facts['samples']), facts['sample_rate'], facts, fits)
    return read


register_case(ProbeCase(
    'save-ok', 'GROUP_STATIC', 'SE1_SYS_SAVE_OK1', 3500, wave_sound_reference('GROUP_STATIC', 'SE1_SYS_SAVE_OK1'),
    description='RWSD wave sound at 32 kHz: resampling ratio 1'))
register_case(ProbeCase(
    'resample-22k', 'GROUP_BMP_MAGIC_THUNDER1', 'SE1_BMP_MAGIC_THUNDER1_1', 2500,
    wave_sound_reference('GROUP_BMP_MAGIC_THUNDER1', 'SE1_BMP_MAGIC_THUNDER1_1'),
    description='RWSD wave sound at 22050 Hz: upsampled by the 16K bank'))
register_case(ProbeCase(
    'resample-44k', 'GROUP_BTL_MAGS_OU1_BALL', 'SE1_BTL_MAGS_OU1_BALL', 2500,
    wave_sound_reference('GROUP_BTL_MAGS_OU1_BALL', 'SE1_BTL_MAGS_OU1_BALL'),
    description='RWSD wave sound at 44100 Hz: downsampled by the 8K bank'))


def stream_sound_reference(sound: str, start_offset: int) -> Callable[[SoundArchive, DiscFiles, str], Reference]:
    def read(archive: SoundArchive, files: DiscFiles, output: str) -> Reference:
        facts = read_stream_sound(archive, sound)
        # SoundArchive::OpenExtStreamImpl: a relative path follows the archive's directory.
        path = facts['path']
        rstm_path = path.lstrip('/') if path.startswith('/') else f'{Path(ARCHIVE_PATH).parent.as_posix()}/{path}'
        block_samples = read_rstm(files.read(rstm_path), 0)['block_samples']
        first_block = start_offset // block_samples
        stream = read_rstm(files.read(rstm_path), first_block)
        channel_data = stream.pop('channel_data')
        adpc = stream.pop('adpc_histories')
        facts.update(stream, rstm=rstm_path, first_block=first_block,
                     adpcm_gain=[channel['gain'] for channel in channel_data])
        fits = (stream['channels'] == 1 and stream['format'] == 2 and stream['loop'] == 0
                and facts['sound_volume'] == 127 and facts['pan_curve'] == 0 and stream['track']['volume'] == 127
                and stream['track']['pan'] == 64 and start_offset % block_samples == 0
                and facts['start_position'] == 0)
        # nw4r's StrmFileLoader::ReadAdpcBlockData, run by the probe on the same file, against the ADPC block.
        extra: dict[str, bool] = {}
        line = parse_fields(next((l for l in output.splitlines() if l.startswith('ADPC ')), None))
        if line:
            block = line['block']
            expected = adpc[block]
            facts['adpc_block'] = dict(block=block, read_by_nw4r=[(line.get(f'yn1_{c}'), line.get(f'yn2_{c}'))
                                                                   for c in range(len(expected))],
                                       in_file=expected)
            extra['adpc_histories_as_in_file'] = all(
                (line.get(f'yn1_{c}'), line.get(f'yn2_{c}')) == pair for c, pair in enumerate(expected))
            extra['adpc_histories_not_zero'] = any(pair != (0, 0) for pair in expected)
        else:
            extra['adpc_histories_as_in_file'] = False
        info = parse_fields(next((l for l in output.splitlines() if l.startswith('STRMINFO ')), None))
        extra['strm_info_as_in_file'] = (info.get('rate') == stream['sample_rate']
                                         and info.get('channels') == stream['channels']
                                         and info.get('blocks') == stream['blocks']
                                         and info.get('blockSamples') == block_samples)
        return Reference(decode_adpcm(channel_data[0], stream['samples']), stream['sample_rate'], facts, fits, extra)
    return read


register_case(ProbeCase(
    'strm-voice', '-', 'STRM_VOICE_GMAP4_02_02_01_US', 5500,
    stream_sound_reference('STRM_VOICE_GMAP4_02_02_01_US', 0),
    description='stream sound of the archive (mono .brstm at 32 kHz, 10 blocks, more than the 5-block ring)'))
register_case(ProbeCase(
    'strm-voice-offset', '-', 'STRM_VOICE_GMAP4_02_02_01_US', 4500,
    stream_sound_reference('STRM_VOICE_GMAP4_02_02_01_US', 3 * 14336), start_offset=3 * 14336,
    description='the same stream started at its fourth block (StartInfo sample offset, ADPC histories)'))


# Thresholds (docs/porting-notes.md, section 9.9).
UNIT_RATIO_GAIN = 0.01        # fitted gain against nw4r's, at ratio 1
UNIT_RATIO_MAX_LSB = 8        # any sample, at ratio 1
UNIT_RATIO_RMS_LSB = 2
MIXER_MAX_LSB = 1             # model (a): the mixer's own arithmetic
MIXER_RMS_LSB = 0.5
# Model (b) with resampling. FILTER_TOLERANCE bounds filter_deviation in the band compared; the error allowed there
# doubles it for the low-pass's transition band and the ideal interpolator's own error. The whole band is only
# checked for gross faults (wrong ratio, a sample off): the four-tap filter cuts the top of it by design.
FILTER_TOLERANCE = 0.01
RESAMPLED_LOW_BAND_ERROR = 2 * FILTER_TOLERANCE
RESAMPLED_MIN_CORRELATION = 0.95


def check_case(reference: Reference, output: str, capture: Path) -> tuple[dict, dict[str, bool]]:
    voice = parse_fields(next((l for l in output.splitlines() if l.startswith('VOICE ')), None))
    checks: dict[str, bool] = {'sound_fits_model': reference.fits_model, **reference.extra_checks}
    expected_ratio, expected_bank = nw4r_ratio(reference.sample_rate)
    result: dict = dict(voice=voice, expected_ratio=expected_ratio, expected_bank=expected_bank)
    checks['voice_seen'] = bool(voice)
    if voice:
        checks['voice_ratio'] = voice['ratio'] == expected_ratio
        checks['voice_bank'] = voice['srcSelect'] == 0 and voice['coefSelect'] == expected_bank
        checks['voice_adpcm_gain_zero'] = voice['gain'] == 0
    stream = parse_fields(next((l for l in output.splitlines() if l.startswith('STREAM ')), None))
    if stream and voice:
        # Nibble addresses of the voice inside the stream buffer of SoundArchivePlayer::Setup.
        low, high = 2 * stream['buffer'], 2 * (stream['buffer'] + stream['bytes'])
        checks['voice_in_stream_buffer'] = low <= voice['current'] < high and low <= voice['end'] < high
    checks['capture'] = capture.is_file()
    if not capture.is_file() or not voice:
        return result, checks
    left, right = read_capture(capture)
    rows = native_filter_rows()
    model = mixer_model(reference.samples, voice['ratio'], voice['coefSelect'], voice['ve'],
                        (voice['vL'], voice['vR']), rows)
    start = find_voice_start(left, model[0])
    checks['capture_not_silent'] = start is not None
    if start is None:
        return result, checks
    result.update(captured_frames=len(left), voice_start=start, first_nonzero=next(i for i, v in enumerate(left) if v),
                  silent_before=all(v == 0 for v in left[:start] + right[:start]),
                  silent_after=all(v == 0 for v in left[start + len(model[0]):] + right[start + len(model[0]):]))
    checks['silent_before'] = result['silent_before']
    checks['silent_after'] = result['silent_after']

    mixer = compare_mixer_model(left, right, start, model)
    result['mixer_model'] = mixer
    for name in ('left', 'right'):
        checks[f'mixer_{name}_max_error'] = mixer[name]['max_abs_error'] <= MIXER_MAX_LSB
        checks[f'mixer_{name}_rms_error'] = mixer[name]['rms_error'] <= MIXER_RMS_LSB

    model_gain = 1.0 / math.sqrt(2.0)
    unit_ratio = voice['ratio'] == 0x10000
    if unit_ratio:
        # The end of the comparison: two AX frames after the wave, as the first version of this probe did.
        end = len(reference.samples) + 2 + 2 * AX_FRAME
    else:
        # A stable window: up to the last output whose interpolation still lies inside the wave.
        end = int((len(reference.samples) - 4) * 65536 / voice['ratio']) - 2
    ideal = ideal_resample(reference.samples, voice['ratio'], end)
    low_band = None
    if not unit_ratio:
        bank_rows = rows[voice['coefSelect']]
        edge = flat_band_edge(bank_rows, reference.sample_rate, FILTER_TOLERANCE)
        # The low-pass's transition band ends at the edge.
        low_band = max(100, edge - LOW_PASS_TRANSITION_HZ // 2) / SAMPLE_RATE
        result['filter'] = dict(
            bank=voice['coefSelect'], input_rate=reference.sample_rate, flat_band_edge_hz=edge,
            low_pass_cutoff_hz=low_band * SAMPLE_RATE,
            deviation={hz: filter_deviation(bank_rows, hz / reference.sample_rate)
                       for hz in (500, 1000, 2000, 4000, 8000) if hz < reference.sample_rate / 2})
    resampled = compare_ideal(left, right, start, ideal, model_gain, end, low_band)
    result['ideal_model'] = resampled
    for name in ('left', 'right'):
        channel = resampled[name]
        if unit_ratio:
            checks[f'ideal_{name}_gain'] = abs(channel['fitted_gain'] / model_gain - 1) <= UNIT_RATIO_GAIN
            checks[f'ideal_{name}_max_error'] = channel['max_abs_error'] <= UNIT_RATIO_MAX_LSB
            checks[f'ideal_{name}_rms_error'] = channel['rms_error'] <= UNIT_RATIO_RMS_LSB
        else:
            checks[f'ideal_{name}_low_band'] = channel['low_band_relative_error'] <= RESAMPLED_LOW_BAND_ERROR
            checks[f'ideal_{name}_correlation'] = channel['correlation'] >= RESAMPLED_MIN_CORRELATION
    return result, checks


def run_case(case: ProbeCase, exe: Path, env_base: dict[str, str], report: Path, files: DiscFiles,
             archive: SoundArchive) -> bool:
    folder = report / case.name
    folder.mkdir(parents=True, exist_ok=True)
    capture = folder / 'capture.wav'
    capture.unlink(missing_ok=True)
    env = dict(env_base, FE10_AUDIO_WAV=str(capture))
    user = folder / 'aurora-user'
    user.mkdir(exist_ok=True)
    env['FE10_AURORA_USER_DIR'] = str(user)
    args = [str(exe), ARCHIVE_PATH, case.group, case.sound, str(case.play_ms), str(case.start_offset)]
    result = subprocess.run(args, env=env, cwd=folder, capture_output=True, text=True, errors='replace', timeout=180)
    log = result.stdout + result.stderr
    (folder / 'run.log').write_text(log, encoding='utf-8')
    print(f'== {case.name}: {case.description}')
    print('\n'.join(line for line in log.splitlines() if not line.startswith(('[info]', '[warning]', '  '))))
    probe_ok = result.returncode == 0 and 'check_native_nw4r_sound: ok' in result.stdout
    reference = case.reference(archive, files, result.stdout)
    comparison, checks = check_case(reference, result.stdout, capture)
    checks = {'probe': probe_ok, **checks}
    summary = dict(case=case.name, description=case.description, sound=reference.facts,
                   reference_samples=len(reference.samples), reference_peak=max(map(abs, reference.samples)),
                   comparison=comparison, checks=checks, exit_code=result.returncode, capture=str(capture))
    (folder / 'comparison.json').write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8')
    shown = {key: comparison.get(key) for key in ('voice', 'voice_start', 'mixer_model', 'ideal_model',
                                                   'filter')}
    print(json.dumps(dict(shown, checks=checks), indent=2))
    failed = [name for name, ok in checks.items() if not ok]
    print(f'{case.name}: ' + ('ok' if not failed else 'FAILED ' + ', '.join(failed)))
    return not failed


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--sources', type=Path, required=True, help='native compile directory (summary.json)')
    parser.add_argument('--aurora-import-library', type=Path, required=True)
    parser.add_argument('--runtime-dir', type=Path, action='append', default=[])
    parser.add_argument('--disc', type=Path, required=True)
    parser.add_argument('--dol', type=Path, help='RFEE01 revision 1 main.dol (AX microcode and tables)')
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--case', action='append', choices=sorted(CASES), help='default: every case')
    parser.add_argument('--device', action='store_true', help='also play through the default output device')
    parser.add_argument('--skip-build', action='store_true')
    args = parser.parse_args()

    sources = args.sources.resolve()
    summary = json.loads((sources / 'summary.json').read_text(encoding='utf-8'))
    clang = Path(summary['runs'][0]['command'][0])
    report = args.report.resolve()
    report.mkdir(parents=True, exist_ok=True)
    exe = bin_path('check-nw4r-sound.exe') if args.skip_build else build(clang, sources, args.aurora_import_library,
                                                                          report)
    env = dict(os.environ)
    env['FE10_DISC'] = str(args.disc.resolve())
    env['FE10_AUDIO_STRICT'] = '1'
    env['FE10_AUDIO_DEVICE'] = '1' if args.device else '0'
    env.pop('FE10_DOL', None)
    if args.dol:
        env['FE10_DOL'] = str(args.dol.resolve())
    env['PATH'] = os.pathsep.join([str(args.aurora_import_library.resolve().parent), str(clang.parent),
                                   *(str(path.resolve()) for path in args.runtime_dir), env['PATH']])

    selected = [CASES[name] for name in (args.case or CASES)]
    temporary = Path(tempfile.mkdtemp(prefix='fe10-nw4r-sound-'))
    outcomes: dict[str, bool] = {}
    try:
        files = DiscFiles(args.disc.resolve(), temporary)
        archive = SoundArchive(files.read(ARCHIVE_PATH))
        for case in selected:
            outcomes[case.name] = run_case(case, exe, env, report, files, archive)
    finally:
        shutil.rmtree(temporary, ignore_errors=True)
    (report / 'summary.json').write_text(json.dumps(outcomes, indent=2) + '\n', encoding='utf-8')
    failed = [name for name, ok in outcomes.items() if not ok]
    print('check_native_nw4r_sound.py: ' + ('ok' if not failed else 'FAILED ' + ', '.join(failed)))
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
