"""Build and run the probe of the THP decoders (tools/native/checks/check_native_thp.cpp) on a movie of the disc, then compare its
output with decodings of this script's own.

Decoders under test: Aurora's CPU THPVideoDecode and THPAudioDecode (MIT, .local/references/aurora at f77492f,
lib/dolphin/thp), the candidates for the game's fn_8032A274 and fn_8032D644, which no compiled source provides yet
(fixtures of the bench).

References, independent of Aurora:
- audio: a transcription of the SDK's own THPAudioDecode (petari's RVL_SDK/thp/THPAudio.c in the decompilation,
  plain C), which must give the same samples to the bit;
- video: a baseline JPEG decoder written from ITU-T T.81 (Huffman decoding, dequantization, the IDCT by its
  definition in double precision, rounding to the nearest). A THP image is a 4:2:0 baseline JPEG whose entropy-coded
  data carries no 0x00 after 0xFF (the SDK reads it as is, like Aurora). Aurora's AAN IDCT in single precision
  truncates where the reference rounds: the comparison measures the difference instead of asking for identity.

The movie is copied out of the disc image with dtk into a temporary directory outside the repository, with the
decoded images and sound, and the directory is deleted afterwards. The report keeps logs and figures only.
"""

import argparse
import json
import math
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import _paths  # noqa: E402,F401
from native_bin import bin_path  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
TARGET = 'x86_64-w64-windows-gnu'
AURORA = ROOT / '.local/references/aurora'
FMT = ROOT / '.local/aurora-win64/_deps/fmt-src/include'
DTK = ROOT / '.local/bin/dtk.exe'
ZIGZAG: tuple[int, ...] = (
    0, 1, 8, 16, 9, 2, 3, 10, 17, 24, 32, 25, 18, 11, 4, 5, 12, 19, 26, 33, 40, 48, 41, 34, 27, 20, 13, 6, 7, 14, 21,
    28, 35, 42, 49, 56, 57, 50, 43, 36, 29, 22, 15, 23, 30, 37, 44, 51, 58, 59, 52, 45, 38, 31, 39, 46, 53, 60, 61,
    54, 47, 55, 62, 63)


def be32(data: bytes, at: int) -> int:
    return struct.unpack_from('>I', data, at)[0]


# ---- the movie ----

def movie_layout(data: bytes) -> dict:
    """THPHeader, THPFrameCompInfo and the component infos, then the offset of each frame and of its components."""
    if data[:4] != b'THP\0':
        raise ValueError('not a THP file')
    version, frame_rate = be32(data, 4), struct.unpack_from('>f', data, 0x10)[0]
    num_frames, first_size = be32(data, 0x14), be32(data, 0x18)
    comp_info, movie_data = be32(data, 0x20), be32(data, 0x28)
    count = be32(data, comp_info)
    kinds = list(data[comp_info + 4:comp_info + 4 + count])
    info = comp_info + 20
    video = audio = None
    for kind in kinds:
        if kind == 0:
            video = dict(width=be32(data, info), height=be32(data, info + 4))
            info += 12 if version >= 0x11000 else 8
        elif kind == 1:
            audio = dict(channels=be32(data, info), frequency=be32(data, info + 4),
                         tracks=be32(data, info + 12) if version >= 0x11000 else 1)
            info += 16 if version >= 0x11000 else 12
    frames = []
    offset, size = movie_data, first_size
    for _ in range(num_frames):
        sizes = [be32(data, offset + 8 + 4 * i) for i in range(count)]
        at = offset + 8 + 4 * count
        components = {}
        for kind, length in zip(kinds, sizes):
            components[kind] = (at, length)
            at += length
        frames.append(components)
        offset, size = offset + size, be32(data, offset)
    return dict(version=version, frame_rate=frame_rate, frames=frames, video=video, audio=audio)


# ---- audio reference: the SDK's THPAudioDecode ----

def sdk_audio_decode(data: bytes, at: int) -> list[int]:
    """THPAudio.c with flag 0: the first channel of the record at the odd indices, the second (or a copy of the first)
    at the even ones."""
    offset_next, samples = be32(data, at), be32(data, at + 4)
    lcoef = [struct.unpack_from('>hh', data, at + 8 + 4 * i) for i in range(8)]
    rcoef = [struct.unpack_from('>hh', data, at + 40 + 4 * i) for i in range(8)]
    lyn1, lyn2, ryn1, ryn2 = struct.unpack_from('>hhhh', data, at + 72)
    left = at + 80

    def channel(start: int, coef: list[tuple[int, int]], yn1: int, yn2: int) -> list[int]:
        out = []
        cursor = start
        predictor, scale = (data[cursor] & 0x70) >> 4, data[cursor] & 0xF
        cursor += 1
        nibbles = 2
        for _ in range(samples):
            if not nibbles & 0xF:
                predictor, scale = (data[cursor] & 0x70) >> 4, data[cursor] & 0xF
                cursor += 1
                nibbles += 2
            if nibbles & 1:
                sample = data[cursor] & 0xF
                cursor += 1
            else:
                sample = data[cursor] >> 4
            sample = sample - 16 if sample >= 8 else sample
            nibbles += 1
            yn = coef[predictor][1] * yn2 + coef[predictor][0] * yn1 + ((sample << scale) << 11)
            yn = (yn << 5) + 0x8000
            yn = max(-2147483648, min(2147483647, yn))
            value = yn >> 16
            out.append(value)
            yn2, yn1 = yn1, value
        return out

    first = channel(left, lcoef, lyn1, lyn2)
    second = first if offset_next == 0 else channel(left + offset_next, rcoef, ryn1, ryn2)
    interleaved = [0] * (2 * samples)
    interleaved[1::2] = first
    interleaved[0::2] = second
    return interleaved


# ---- video reference: baseline JPEG from T.81 ----

def jpeg_decode(data: bytes, start: int, end: int) -> tuple[int, int, list[bytearray]]:
    """Returns width, height and the Y, Cb and Cr planes (Cb and Cr at half size) of the image in data[start:end]."""
    quant: dict[int, list[int]] = {}
    huffman: dict[tuple[int, int], dict[tuple[int, int], int]] = {}
    components: list[dict] = []
    width = height = restart = 0
    at = start
    while True:
        if data[at] != 0xFF:
            raise ValueError(f'no marker at 0x{at:X}')
        marker = data[at + 1]
        at += 2
        if marker == 0xD8:
            continue
        length = struct.unpack_from('>H', data, at)[0]
        segment = data[at + 2:at + length]
        at += length
        if marker == 0xDB:
            pos = 0
            while pos < len(segment):
                table = segment[pos] & 15
                quant[table] = list(segment[pos + 1:pos + 65])
                pos += 65
        elif marker == 0xC4:
            pos = 0
            while pos < len(segment):
                kind, table = segment[pos] >> 4, segment[pos] & 15
                counts = segment[pos + 1:pos + 17]
                symbols = segment[pos + 17:pos + 17 + sum(counts)]
                codes, code, index = {}, 0, 0
                for bits, number in enumerate(counts, 1):
                    for _ in range(number):
                        codes[(bits, code)] = symbols[index]
                        code += 1
                        index += 1
                    code <<= 1
                huffman[(kind, table)] = codes
                pos += 17 + sum(counts)
        elif marker == 0xC0:
            height, width = struct.unpack_from('>HH', segment, 1)
            for i in range(segment[5]):
                components.append(dict(sampling=segment[7 + 3 * i], quant=segment[8 + 3 * i]))
        elif marker == 0xDD:
            restart = struct.unpack_from('>H', segment, 0)[0]
        elif marker == 0xDA:
            for i in range(segment[0]):
                components[i]['dc'] = segment[2 + 2 * i] >> 4
                components[i]['ac'] = segment[2 + 2 * i] & 15
            break
        elif not (0xE0 <= marker <= 0xEF or marker == 0xFE):
            raise ValueError(f'marker 0x{marker:02X} not handled')
    if [c['sampling'] for c in components] != [0x22, 0x11, 0x11]:
        raise ValueError('not 4:2:0')

    bits = ''.join(f'{byte:08b}' for byte in data[at:end])
    position = 0

    def huffman_symbol(codes: dict[tuple[int, int], int]) -> int:
        nonlocal position
        code = 0
        for length in range(1, 17):
            code = (code << 1) | (bits[position] == '1')
            position += 1
            symbol = codes.get((length, code))
            if symbol is not None:
                return symbol
        raise ValueError('bad Huffman code')

    def receive_extend(size: int) -> int:
        nonlocal position
        if size == 0:
            return 0
        value = int(bits[position:position + size], 2)
        position += size
        return value - (1 << size) + 1 if value < 1 << (size - 1) else value

    basis = [[(math.sqrt(0.5) if u == 0 else 1.0) * 0.5 * math.cos((2 * x + 1) * u * math.pi / 16) for u in range(8)]
             for x in range(8)]

    def block(component: dict) -> list[int]:
        coefficients = [0.0] * 64
        component['pred'] += receive_extend(huffman_symbol(huffman[(0, component['dc'])]))
        table = quant[component['quant']]
        coefficients[0] = component['pred'] * table[0]
        k = 1
        while k < 64:
            symbol = huffman_symbol(huffman[(1, component['ac'])])
            run, size = symbol >> 4, symbol & 15
            if size == 0:
                if run == 15:
                    k += 16
                    continue
                break
            k += run
            coefficients[ZIGZAG[k]] = receive_extend(size) * table[k]
            k += 1
        rows = [[sum(basis[x][u] * coefficients[v * 8 + u] for u in range(8)) for x in range(8)] for v in range(8)]
        out = [0] * 64
        for y in range(8):
            for x in range(8):
                value = sum(basis[y][v] * rows[v][x] for v in range(8)) + 128
                out[y * 8 + x] = max(0, min(255, int(math.floor(value + 0.5))))
        return out

    chroma_width, chroma_height = (width + 1) // 2, (height + 1) // 2
    planes = [bytearray(width * height), bytearray(chroma_width * chroma_height),
              bytearray(chroma_width * chroma_height)]
    sizes = [(width, height), (chroma_width, chroma_height), (chroma_width, chroma_height)]

    def put(plane: int, x0: int, y0: int, pixels: list[int]) -> None:
        w, h = sizes[plane]
        for y in range(8):
            if y0 + y >= h:
                break
            for x in range(8):
                if x0 + x < w:
                    planes[plane][(y0 + y) * w + x0 + x] = pixels[y * 8 + x]

    for component in components:
        component['pred'] = 0
    count = 0
    for mcu_y in range((height + 15) // 16):
        for mcu_x in range((width + 15) // 16):
            for dy, dx in ((0, 0), (0, 8), (8, 0), (8, 8)):
                put(0, mcu_x * 16 + dx, mcu_y * 16 + dy, block(components[0]))
            put(1, mcu_x * 8, mcu_y * 8, block(components[1]))
            put(2, mcu_x * 8, mcu_y * 8, block(components[2]))
            count += 1
            if restart and count == restart:
                position = (position + 7) & ~7
                count = 0
                for component in components:
                    component['pred'] = 0
    return width, height, planes


def compare_plane(probe: bytes, reference: bytearray) -> dict:
    differences = [a - b for a, b in zip(probe, reference)]
    squared = sum(d * d for d in differences) / len(differences)
    mean = sum(reference) / len(reference)
    deviation = math.sqrt(sum((v - mean) ** 2 for v in reference) / len(reference))
    return dict(psnr_db=10 * math.log10(255 * 255 / squared) if squared else None,
                max_abs_difference=max(abs(d) for d in differences),
                mean_difference=sum(differences) / len(differences),
                reference_mean=mean, reference_deviation=deviation)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--clang', type=Path, required=True, help='LLVM-MinGW clang.exe')
    parser.add_argument('--disc', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--movie', default='Movie/c07.thp', help='path under files/ on the disc')
    parser.add_argument('--frames', default='0,60,120',
                        help='comma-separated frames whose images are compared with the reference decoder')
    parser.add_argument('--retail-idct', action='store_true',
                        help="decode with the console's quarter IDCT (THPDec.cpp's kBuggyQuarterIdct set to true in a "
                             'copy); the image figures are then reported, not checked')
    args = parser.parse_args()

    report = args.report.resolve()
    report.mkdir(parents=True, exist_ok=True)
    exe = bin_path('check-native-thp-retail.exe' if args.retail_idct else 'check-native-thp.exe')
    decoder = AURORA / 'lib/dolphin/thp/THPDec.cpp'
    if args.retail_idct:
        switch = ('constexpr bool kBuggyQuarterIdct = false;', 'constexpr bool kBuggyQuarterIdct = true;')
        code = decoder.read_text(encoding='utf-8')
        if switch[0] not in code:
            raise SystemExit('THPDec.cpp: the quarter IDCT switch is not where expected')
        decoder = report / 'THPDec.cpp'
        decoder.write_text(code.replace(*switch), encoding='utf-8', newline='\n')
    build = subprocess.run([
        str(args.clang.with_name('clang++.exe')), f'--target={TARGET}', '-fuse-ld=lld', '-std=c++20', '-O2', '-g',
        '-DFMT_HEADER_ONLY', '-DTARGET_PC=1', '-I', str(AURORA / 'include'), '-I', str(FMT),
        '-I', str(AURORA / 'lib/dolphin/thp'), str(ROOT / 'tools/native/checks/check_native_thp.cpp'),
        str(decoder), str(AURORA / 'lib/dolphin/thp/THPAudio.cpp'), '-o', str(exe),
    ], capture_output=True, text=True, errors='replace')
    (report / 'build.log').write_text(build.stdout + build.stderr, encoding='utf-8')
    if build.returncode:
        print(build.stdout + build.stderr)
        raise SystemExit('probe build failed')

    temporary = Path(tempfile.mkdtemp(prefix='fe10-thp-'))
    try:
        disc = args.disc.resolve()
        subprocess.run([str(DTK), 'vfs', 'cp', '-q', f'{disc.name}:files/{args.movie}', f'{temporary.as_posix()}/'],
                       cwd=disc.parent, check=True)
        movie_path = temporary / Path(args.movie).name
        data = movie_path.read_bytes()
        layout = movie_layout(data)
        env = dict(os.environ)
        env['PATH'] = os.pathsep.join([str(args.clang.parent), env['PATH']])
        wanted = [frame for frame in map(int, args.frames.split(',')) if frame < len(layout['frames'])]
        run = subprocess.run([str(exe), str(movie_path), str(temporary), ','.join(map(str, wanted))],
                             capture_output=True,
                             text=True, errors='replace', timeout=600, env=env)
        (report / 'run.log').write_text(run.stdout + run.stderr, encoding='utf-8')
        print(run.stdout + run.stderr, end='')
        checks = {'probe': run.returncode == 0 and 'check_native_thp: ok' in run.stdout}

        audio = None
        if layout['audio']:
            probe_pcm = (temporary / 'audio.pcm').read_bytes()
            probe_samples = struct.unpack(f'<{len(probe_pcm) // 2}h', probe_pcm)
            reference: list[int] = []
            for components in layout['frames']:
                reference += sdk_audio_decode(data, components[1][0])
            mismatches = [i for i, (a, b) in enumerate(zip(probe_samples, reference)) if a != b]
            audio = dict(samples=len(reference) // 2, probe_samples=len(probe_samples) // 2,
                         mismatches=len(mismatches), first_mismatch=mismatches[0] if mismatches else None,
                         peak=max(map(abs, reference)) if reference else 0)
            checks['audio_identical'] = len(probe_samples) == len(reference) and not mismatches
            checks['audio_not_silent'] = audio['peak'] > 0

        images = []
        for frame in wanted:
            start, length = layout['frames'][frame][0]
            width, height, planes = jpeg_decode(data, start, start + length)
            probe = (temporary / f'frame{frame}.yuv').read_bytes()
            luma = width * height
            chroma = len(planes[1])
            result = {name: compare_plane(probe[begin:begin + len(plane)], plane)
                      for name, plane, begin in (('y', planes[0], 0), ('u', planes[1], luma),
                                                 ('v', planes[2], luma + chroma))}
            images.append(dict(frame=frame, width=width, height=height, planes=result))
            for name, plane in result.items() if not args.retail_idct else ():
                # Tolerances, argued in docs/porting-notes.md (section 9.8): the truncation alone puts
                # half the pixels one level under the rounded exact IDCT (about 51 dB); the single-precision AAN
                # IDCT may add one level more.
                checks[f'frame{frame}_{name}_psnr'] = (plane['psnr_db'] or math.inf) >= 45
                checks[f'frame{frame}_{name}_max'] = plane['max_abs_difference'] <= 2
        # A movie may open and close on black: at least one compared image must have content.
        checks['an_image_not_flat'] = any(image['planes']['y']['reference_deviation'] >= 4 for image in images)
    finally:
        shutil.rmtree(temporary, ignore_errors=True)

    summary = dict(movie=args.movie, version=hex(layout['version']), frame_rate=layout['frame_rate'],
                   frames=len(layout['frames']), video=layout['video'], audio_info=layout['audio'], audio=audio,
                   images=images, checks=checks)
    (report / 'comparison.json').write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(summary, indent=2))
    failed = [name for name, ok in checks.items() if not ok]
    print('check_native_thp.py: ' + ('ok' if not failed else 'FAILED ' + ', '.join(failed)))
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
