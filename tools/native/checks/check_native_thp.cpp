// Probe of the THP decoders the port would give the game's movie player: Aurora's CPU THPVideoDecode and
// THPAudioDecode (MIT, lib/dolphin/thp), linked under their SDK names. The game's DOL names are fn_8032A274,
// fn_8032D5A8 and fn_8032D644 (config/RFEE01/symbols.txt).
//
// check-native-thp.exe <movie.thp> <output directory> <frames to dump, comma-separated>
// Decodes every frame of the movie. The images of the listed frames go to frame<n>.yuv as linear planes
// (Y, then U, then V, as the decoder writes them in GX I8 tiles), and the first audio track of every frame goes to
// audio.pcm (s16 little-endian, interleaved as THPAudioDecode writes it with flag 0). check_native_thp.py compares
// both with decodings of its own.

#include <dolphin/thp.h>

#include <windows.h>

#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>

namespace {

uint32_t be32(const uint8_t* at) {
  return (uint32_t(at[0]) << 24) | (uint32_t(at[1]) << 16) | (uint32_t(at[2]) << 8) | uint32_t(at[3]);
}

std::vector<uint8_t> read_file(const char* path) {
  std::vector<uint8_t> data;
  FILE* file = std::fopen(path, "rb");
  if (!file) {
    return data;
  }
  std::fseek(file, 0, SEEK_END);
  const long size = std::ftell(file);
  std::fseek(file, 0, SEEK_SET);
  data.resize(size_t(size));
  const size_t read = std::fread(data.data(), 1, data.size(), file);
  std::fclose(file);
  data.resize(read);
  return data;
}

// The decoder's output layout (THPDec.cpp write_block): 8x4 tiles of one byte per pixel, rows of tiles.
size_t tiled_size(uint32_t width, uint32_t height) { return size_t((width + 7) / 8) * ((height + 3) / 4) * 32; }

void untile(const uint8_t* tiled, uint32_t width, uint32_t height, uint8_t* linear) {
  const size_t tiles_per_row = (width + 7) / 8;
  for (uint32_t y = 0; y < height; ++y) {
    for (uint32_t x = 0; x < width; ++x) {
      const size_t tile = size_t(y / 4) * tiles_per_row + x / 8;
      linear[size_t(y) * width + x] = tiled[tile * 32 + size_t(y & 3) * 8 + (x & 7)];
    }
  }
}

double seconds_since(const LARGE_INTEGER& start, const LARGE_INTEGER& frequency) {
  LARGE_INTEGER now;
  QueryPerformanceCounter(&now);
  return double(now.QuadPart - start.QuadPart) / double(frequency.QuadPart);
}

} // namespace

int main(int argc, char** argv) {
  if (argc != 4) {
    std::fprintf(stderr, "usage: check-native-thp.exe <movie.thp> <output directory> <frames to dump>,...\n");
    return 2;
  }
  const std::vector<uint8_t> movie = read_file(argv[1]);
  const std::string out = argv[2];
  std::vector<uint32_t> frames_to_dump;
  for (const char* cursor = argv[3]; *cursor;) {
    char* end = nullptr;
    const unsigned long value = std::strtoul(cursor, &end, 10);
    if (end == cursor) {
      break;
    }
    frames_to_dump.push_back(uint32_t(value));
    cursor = *end == ',' ? end + 1 : end;
  }
  if (movie.size() < 0x30 || std::memcmp(movie.data(), "THP\0", 4) != 0) {
    std::printf("NOT A THP FILE\n");
    return 1;
  }

  const uint8_t* header = movie.data();
  const uint32_t version = be32(header + 4);
  const uint32_t num_frames = be32(header + 0x14);
  const uint32_t first_frame_size = be32(header + 0x18);
  const uint32_t comp_info = be32(header + 0x20);
  const uint32_t movie_data = be32(header + 0x28);
  const uint32_t num_components = be32(header + comp_info);
  const uint8_t* frame_comp = header + comp_info + 4;
  uint32_t width = 0, height = 0, channels = 0, frequency = 0, tracks = 1;
  size_t info = comp_info + 4 + 16;
  for (uint32_t i = 0; i < num_components; ++i) {
    if (frame_comp[i] == 0) {
      width = be32(header + info);
      height = be32(header + info + 4);
      info += version >= 0x11000 ? 12 : 8;
    } else if (frame_comp[i] == 1) {
      channels = be32(header + info);
      frequency = be32(header + info + 4);
      if (version >= 0x11000) {
        tracks = be32(header + info + 12);
      }
      info += version >= 0x11000 ? 16 : 12;
    }
  }
  std::printf("MOVIE version 0x%X frames %u components %u video %ux%u audio %u ch %u Hz %u tracks\n", version,
              num_frames, num_components, width, height, channels, frequency, tracks);
  if (width == 0 || height == 0 || !THPInit()) {
    std::printf("NO VIDEO OR THPInit FAILED\n");
    return 1;
  }

  const uint32_t chroma_width = (width + 1) / 2, chroma_height = (height + 1) / 2;
  std::vector<uint8_t> tile_y(tiled_size(width, height)), tile_u(tiled_size(chroma_width, chroma_height)),
      tile_v(tiled_size(chroma_width, chroma_height));
  std::vector<uint8_t> linear(size_t(width) * height + 2 * size_t(chroma_width) * chroma_height);
  std::vector<int16_t> pcm;
  FILE* audio = std::fopen((out + "/audio.pcm").c_str(), "wb");
  if (!audio) {
    std::printf("CANNOT WRITE %s/audio.pcm\n", out.c_str());
    return 1;
  }

  LARGE_INTEGER clock_frequency;
  QueryPerformanceFrequency(&clock_frequency);
  double video_total = 0, video_max = 0, audio_total = 0;
  uint64_t audio_samples = 0;
  size_t offset = movie_data;
  uint32_t frame_size = first_frame_size;
  int failures = 0;
  uint32_t frame = 0;
  for (; frame < num_frames; ++frame) {
    if (offset + frame_size > movie.size() || frame_size < 8 + 4 * num_components) {
      std::printf("FRAME %u: outside the file (offset 0x%zX size 0x%X)\n", frame, offset, frame_size);
      ++failures;
      break;
    }
    const uint8_t* record = movie.data() + offset;
    const uint32_t next_size = be32(record);
    size_t component = offset + 8 + 4 * num_components;
    for (uint32_t i = 0; i < num_components; ++i) {
      const uint32_t size = be32(record + 8 + 4 * i);
      if (frame_comp[i] == 0) {
        LARGE_INTEGER start;
        QueryPerformanceCounter(&start);
        const s32 result = THPVideoDecode(movie.data() + component, tile_y.data(), tile_u.data(), tile_v.data(),
                                          nullptr);
        const double spent = seconds_since(start, clock_frequency);
        video_total += spent;
        video_max = spent > video_max ? spent : video_max;
        if (result != 0) {
          std::printf("FRAME %u: THPVideoDecode returned %d\n", frame, int(result));
          ++failures;
        }
        bool dump = false;
        for (const uint32_t wanted : frames_to_dump) {
          dump = dump || wanted == frame;
        }
        if (dump) {
          untile(tile_y.data(), width, height, linear.data());
          untile(tile_u.data(), chroma_width, chroma_height, linear.data() + size_t(width) * height);
          untile(tile_v.data(), chroma_width, chroma_height,
                 linear.data() + size_t(width) * height + size_t(chroma_width) * chroma_height);
          char name[64];
          std::snprintf(name, sizeof name, "/frame%u.yuv", frame);
          FILE* file = std::fopen((out + name).c_str(), "wb");
          if (file) {
            std::fwrite(linear.data(), 1, linear.size(), file);
            std::fclose(file);
          }
        }
      } else if (frame_comp[i] == 1) {
        const uint8_t* track = movie.data() + component;
        const uint32_t samples = be32(track + 4);
        pcm.assign(size_t(samples) * 2, 0);
        LARGE_INTEGER start;
        QueryPerformanceCounter(&start);
        const u32 decoded = THPAudioDecode(pcm.data(), track, 0);
        audio_total += seconds_since(start, clock_frequency);
        if (decoded != samples) {
          std::printf("FRAME %u: THPAudioDecode returned %u samples, header says %u\n", frame, unsigned(decoded),
                      samples);
          ++failures;
        }
        audio_samples += decoded;
        std::fwrite(pcm.data(), sizeof(int16_t), size_t(decoded) * 2, audio);
      }
      component += size;
    }
    offset += frame_size;
    frame_size = next_size;
  }
  std::fclose(audio);
  std::printf("DECODED %u frames, %d failures; video %.3f ms per frame on average, %.3f ms at most; audio %llu "
              "samples, %.3f ms in all\n",
              frame, failures, frame ? video_total * 1000 / frame : 0.0, video_max * 1000,
              (unsigned long long)audio_samples, audio_total * 1000);
  std::printf("%s\n", failures ? "check_native_thp: FAILED" : "check_native_thp: ok");
  return failures ? 1 : 0;
}
