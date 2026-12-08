/* Probe of the sound output (native-port/windows_audio_out.c): known AI blocks go through the module, then the WAV
 * capture is read back and checked sample by sample. Built and run by check_native_audio_out.py, with SDL3's
 * headers for the check of the module's SDL declarations.
 *
 *   check-audio-out.exe run <wav> <blocks> <paced>  blocks of the real AI layout (host order, right then left),
 *                                                   then a few in the console's byte order to <wav>.be.wav
 *   check-audio-out.exe kill <wav> <blocks>         the same blocks, then TerminateProcess without closing
 *   check-audio-out.exe verify <wav> <min_frames>   what the header of a capture left that way covers
 *
 * The left channel is a 1 kHz sine; the right one is its opposite plus a ramp of period 251 frames (prime to the
 * 96 frames of a block), so that a swap of channels, of bytes or a lost or repeated block changes the values. */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>

#include <SDL3/SDL_audio.h>
#include <SDL3/SDL_init.h>

#include <math.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "windows_audio_out.h"

enum {
    RATE = 32000,
    BLOCK_BYTES = 384,
    BLOCK_FRAMES = BLOCK_BYTES / 4,
    BE_BLOCKS = 50,
    QUEUE_BYTES = RATE / 1000 * 60 * 4, /* AUDIO_OUT_QUEUE_MS of windows_audio_out.c */
};

static int failures;
#define CHECK(c, ...) do { if (!(c)) { ++failures; printf("FAIL %s:%d: ", __FILE__, __LINE__); printf(__VA_ARGS__); printf("\n"); } } while (0)

static int16_t sine[32];

static void make_signal(void)
{
    for (int i = 0; i < 32; ++i) sine[i] = (int16_t)lround(2000.0 * sin(2.0 * 3.14159265358979323846 * i / 32.0));
}

static int16_t left_of(uint64_t frame) { return sine[frame % 32]; }
static int16_t right_of(uint64_t frame) { return (int16_t)(-left_of(frame) + (int)(frame % 251) - 125); }

static void put16(unsigned char *at, int16_t value, int big_endian)
{
    uint16_t bits = (uint16_t)value;
    if (big_endian) {
        at[0] = (unsigned char)(bits >> 8);
        at[1] = (unsigned char)bits;
    } else {
        memcpy(at, &bits, sizeof bits);
    }
}

static void make_block(unsigned char *block, uint64_t first, int big_endian)
{
    for (uint32_t i = 0; i < BLOCK_FRAMES; ++i) {
        put16(block + 4 * i, right_of(first + i), big_endian);
        put16(block + 4 * i + 2, left_of(first + i), big_endian);
    }
}

static int64_t ticks(void)
{
    LARGE_INTEGER counter;
    QueryPerformanceCounter(&counter);
    return counter.QuadPart;
}

/* At the AI's pace when `paced`: block k goes out 3 ms after block k - 1, measured from the first. */
static void push_blocks(uint64_t blocks, int paced, int big_endian)
{
    static unsigned char block[BLOCK_BYTES] __attribute__((aligned(32)));
    LARGE_INTEGER frequency;
    QueryPerformanceFrequency(&frequency);
    int64_t start = ticks();
    for (uint64_t k = 0; k < blocks; ++k) {
        if (paced) {
            int64_t due = start + (int64_t)k * BLOCK_FRAMES * frequency.QuadPart / RATE;
            while (ticks() < due) Sleep(0);
        }
        make_block(block, k * BLOCK_FRAMES, big_endian);
        fe10_audio_out_block(block, BLOCK_BYTES);
    }
}

static uint32_t le16(const unsigned char *at) { return (uint32_t)at[0] | (uint32_t)at[1] << 8; }
static uint32_t le32(const unsigned char *at) { return le16(at) | le16(at + 2) << 16; }

/* Checks a capture: the header, then each frame it covers against the signal. `exact`: the header was finished at
 * the close and covers the whole file, `frames` frames; otherwise it covers at least `frames` and at most the file. */
static void verify_wav(const wchar_t *path, uint64_t frames, int exact)
{
    FILE *file = _wfopen(path, L"rb");
    CHECK(file != NULL, "%ls not readable", path);
    if (!file) return;
    fseek(file, 0, SEEK_END);
    long size = ftell(file);
    fseek(file, 0, SEEK_SET);
    unsigned char *bytes = malloc(size > 0 ? (size_t)size : 1);
    size_t read = bytes ? fread(bytes, 1, (size_t)size, file) : 0;
    fclose(file);
    CHECK(size >= 44 && read == (size_t)size, "%ls: %ld bytes, %zu read", path, size, read);
    if (size < 44 || read != (size_t)size) {
        free(bytes);
        return;
    }
    uint32_t data = le32(bytes + 40);
    CHECK(memcmp(bytes, "RIFF", 4) == 0 && memcmp(bytes + 8, "WAVEfmt ", 8) == 0 && memcmp(bytes + 36, "data", 4) == 0,
          "not a RIFF WAVE with fmt and data chunks");
    CHECK(le32(bytes + 4) == 36 + data, "RIFF size %u for %u data bytes", le32(bytes + 4), data);
    CHECK(le32(bytes + 16) == 16 && le16(bytes + 20) == 1 && le16(bytes + 22) == 2 && le32(bytes + 24) == RATE &&
              le32(bytes + 28) == RATE * 4 && le16(bytes + 32) == 4 && le16(bytes + 34) == 16,
          "fmt: size %u, format %u, %u channels, %u Hz, %u bytes/s, align %u, %u bits", le32(bytes + 16),
          le16(bytes + 20), le16(bytes + 22), le32(bytes + 24), le32(bytes + 28), le16(bytes + 32), le16(bytes + 34));
    CHECK(data % 4 == 0 && 44 + (uint64_t)data <= (uint64_t)size, "%u data bytes in a file of %ld", data, size);
    if (exact) {
        CHECK(data == frames * 4 && (uint64_t)size == 44 + frames * 4, "%u data bytes, file %ld, %llu frames expected",
              data, size, (unsigned long long)frames);
    } else {
        CHECK(data >= frames * 4, "header covers %u frames, at least %llu expected", data / 4, (unsigned long long)frames);
    }
    uint64_t covered = 44 + (uint64_t)data <= (uint64_t)size ? data / 4 : 0;
    uint64_t wrong = 0, first_wrong = 0;
    for (uint64_t k = 0; k < covered; ++k) {
        int16_t left = (int16_t)le16(bytes + 44 + 4 * k), right = (int16_t)le16(bytes + 44 + 4 * k + 2);
        if (left != left_of(k) || right != right_of(k)) {
            if (!wrong++) first_wrong = k;
        }
    }
    CHECK(wrong == 0, "%llu of %llu frames differ, first at %llu", (unsigned long long)wrong,
          (unsigned long long)covered, (unsigned long long)first_wrong);
    if (covered > 8) {
        printf("%ls: %llu frames, %u Hz, 16-bit stereo; frame 8 left %d right %d (expected %d %d); %llu wrong\n", path,
               (unsigned long long)covered, le32(bytes + 24), (int16_t)le16(bytes + 44 + 32),
               (int16_t)le16(bytes + 44 + 34), left_of(8), right_of(8), (unsigned long long)wrong);
    }
    free(bytes);
}

static void check_sdl_mirror(void)
{
    const uint32_t real[7] = {
        SDL_INIT_AUDIO, SDL_AUDIO_DEVICE_DEFAULT_PLAYBACK, SDL_AUDIO_S16, sizeof(SDL_AudioSpec),
        offsetof(SDL_AudioSpec, format), offsetof(SDL_AudioSpec, channels), offsetof(SDL_AudioSpec, freq),
    };
    for (int i = 0; i < 7; ++i)
        CHECK(fe10_audio_out_sdl_mirror[i] == real[i], "SDL mirror %d: module 0x%X, SDL headers 0x%X", i,
              fe10_audio_out_sdl_mirror[i], real[i]);
}

static void print_stats(const char *when, const fe10_audio_out_stats *stats)
{
    printf("%s: %llu blocks, %llu frames; device %s, %llu frames put, %llu blocks left out, max queued %u bytes, "
           "%llu starved pulls (%llu bytes); WAV %s, %llu frames\n",
           when, (unsigned long long)stats->blocks, (unsigned long long)stats->frames,
           stats->device_open ? "open" : "none", (unsigned long long)stats->device_frames,
           (unsigned long long)stats->dropped_blocks, stats->max_queued_bytes,
           (unsigned long long)stats->starved_pulls, (unsigned long long)stats->starved_bytes,
           stats->wav_open ? "open" : "none", (unsigned long long)stats->wav_frames);
}

static void check_counts(const fe10_audio_out_stats *stats, uint64_t blocks)
{
    const char *device = getenv("FE10_AUDIO_DEVICE");
    int disabled = device && strcmp(device, "0") == 0;
    CHECK(stats->blocks == blocks && stats->frames == blocks * BLOCK_FRAMES && stats->wav_frames == stats->frames,
          "%llu blocks, %llu frames, %llu in the WAV", (unsigned long long)stats->blocks,
          (unsigned long long)stats->frames, (unsigned long long)stats->wav_frames);
    CHECK(stats->wav_open, "WAV capture not open");
    if (disabled) {
        CHECK(!stats->device_open && stats->device_frames == 0 && stats->dropped_blocks == 0,
              "device used although FE10_AUDIO_DEVICE=0");
    } else if (stats->device_open) {
        CHECK(stats->device_frames + stats->dropped_blocks * BLOCK_FRAMES == stats->frames,
              "%llu frames put and %llu blocks left out for %llu frames", (unsigned long long)stats->device_frames,
              (unsigned long long)stats->dropped_blocks, (unsigned long long)stats->frames);
        CHECK(stats->max_queued_bytes <= QUEUE_BYTES, "%u bytes queued, bound %d", stats->max_queued_bytes,
              QUEUE_BYTES);
    }
    printf("DEVICE: %s\n", disabled ? "disabled" : stats->device_open ? "open" : "none");
}

static wchar_t *wide(const char *text)
{
    int count = MultiByteToWideChar(CP_ACP, 0, text, -1, NULL, 0);
    wchar_t *out = malloc(((size_t)count + 8) * sizeof *out);
    MultiByteToWideChar(CP_ACP, 0, text, -1, out, count);
    return out;
}

int main(int argc, char **argv)
{
    setvbuf(stdout, NULL, _IONBF, 0);
    make_signal();
    check_sdl_mirror();
    if (argc != 4 && argc != 5) {
        printf("usage: run <wav> <blocks> <paced> | kill <wav> <blocks> | verify <wav> <min_frames>\n");
        return 2;
    }
    wchar_t *path = wide(argv[2]);
    uint64_t count = strtoull(argv[3], NULL, 10);

    if (strcmp(argv[1], "verify") == 0) {
        verify_wav(path, count, 0);
    } else if (strcmp(argv[1], "kill") == 0) {
        _wputenv_s(L"FE10_AUDIO_WAV", path);
        push_blocks(count, 0, 0);
        fe10_audio_out_stats stats;
        fe10_audio_out_get_stats(&stats);
        print_stats("before TerminateProcess", &stats);
        printf("PUSHED %llu\n", (unsigned long long)count);
        fflush(stdout);
        TerminateProcess(GetCurrentProcess(), failures ? 1 : 0);
    } else if (strcmp(argv[1], "run") == 0 && argc == 5) {
        int paced = atoi(argv[4]);
        _wputenv_s(L"FE10_AUDIO_WAV", path);
        push_blocks(count, paced, 0);
        fe10_audio_out_stats stats;
        fe10_audio_out_get_stats(&stats);
        print_stats("host-order blocks", &stats);
        check_counts(&stats, count);
        if (paced && stats.device_open) Sleep(150); /* the queue plays out */
        fe10_audio_out_close();
        fe10_audio_out_get_stats(&stats);
        CHECK(!stats.device_open && !stats.wav_open, "still open after fe10_audio_out_close");
        verify_wav(path, count * BLOCK_FRAMES, 1);

        size_t length = wcslen(path);
        wcscpy(path + length, L".be.wav");
        _wputenv_s(L"FE10_AUDIO_WAV", path);
        fe10_audio_out_set_layout((fe10_audio_out_layout){1, 1});
        push_blocks(BE_BLOCKS, paced, 1);
        fe10_audio_out_get_stats(&stats);
        print_stats("console-order blocks", &stats);
        check_counts(&stats, BE_BLOCKS);
        fe10_audio_out_close();
        fe10_audio_out_set_layout((fe10_audio_out_layout){0, 1});
        verify_wav(path, BE_BLOCKS * BLOCK_FRAMES, 1);
    } else {
        printf("unknown mode %s\n", argv[1]);
        return 2;
    }
    if (failures) printf("FAILED: %d\n", failures);
    else printf("OK\n");
    return failures ? 1 : 0;
}
