/* Sound output of the AI's DMA blocks: an SDL3 audio stream and an optional WAV capture.
 *
 * windows_audio.c hands over each block the AI has played (fe10_audio_out_block), where the console's DMA would
 * have read it. The block is turned into host s16 stereo, left then right, and put into an SDL3 stream at
 * 32 000 Hz, which SDL converts for the device. The AI stays the clock: a block is never waited for, repeated or
 * stretched. The stream holds at most AUDIO_OUT_QUEUE_MS of sound; a block that would go past it is left out and
 * counted, and a device pull that finds the stream short is counted (the device then plays silence).
 *
 * The AI buffer's frame, as the AX mixer leaves it (see section 9.9 of docs/porting-notes.md):
 * the DSP writes each frame as two big-endian 16-bit words, right then left (Recharged, CC0:
 * src/platform/ax_frame_commands.cpp:88-91 and 255-258), and Recharged's DSP memory stores __AXOutBuffer as
 * 16-bit words in host order (NativeU16, src/platform/native_ax_module_memory.cpp:23-27; dsp_memory.cpp:155).
 * Recharged's own output (src/platform/ai.cpp:429) swaps the two channels with an SDL channel map; this module
 * swaps them itself, so that the capture holds exactly what the stream is given.
 *
 * Environment:
 * - FE10_AUDIO_DEVICE=0: no device; the capture still runs.
 * - FE10_AUDIO_WAV=<path>: the converted stream, every block taken (also those the device queue leaves out), as a
 *   32 kHz s16 stereo WAV. Its header is rewritten every AUDIO_OUT_WAV_UPDATE_BYTES of data and at the close, so
 *   that a process ended by TerminateProcess still leaves a readable file.
 * - FE10_TRACE_AUDIO: traces of the output (AUDIO OUT lines on stderr).
 *
 * SDL3.dll is loaded at run time, as windows_audio.c loads bcrypt.dll: the port's links do not name SDL, and
 * without it, without a device or when SDL fails, one line is printed and the output stays silent. In the game
 * the library is the one fe10_aurora.dll has already loaded. SDL is under the zlib license; no code is taken
 * from it, from Recharged or from Dolphin. */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "windows_audio_out.h"

#if !defined(__BYTE_ORDER__) || __BYTE_ORDER__ != __ORDER_LITTLE_ENDIAN__
#error "the stream and the WAV capture are written in host order, taken to be little-endian"
#endif

static int trace_audio(void)
{
    static int enabled = -1;
    if (enabled < 0) enabled = getenv("FE10_TRACE_AUDIO") != NULL;
    return enabled;
}
#define TRACE(...) do { if (trace_audio()) { fprintf(stderr, "AUDIO OUT " __VA_ARGS__); fflush(stderr); } } while (0)
#define REPORT(...) do { fprintf(stderr, "AUDIO OUT " __VA_ARGS__); fflush(stderr); } while (0)

enum {
    AUDIO_OUT_RATE = 32000,
    AUDIO_OUT_CHANNELS = 2,
    AUDIO_OUT_FRAME_BYTES = 4,
    AUDIO_OUT_QUEUE_MS = 60,
    AUDIO_OUT_START_MS = 20,
    AUDIO_OUT_QUEUE_BYTES = AUDIO_OUT_RATE / 1000 * AUDIO_OUT_QUEUE_MS * AUDIO_OUT_FRAME_BYTES,
    AUDIO_OUT_START_BYTES = AUDIO_OUT_RATE / 1000 * AUDIO_OUT_START_MS * AUDIO_OUT_FRAME_BYTES,
    AUDIO_OUT_WAV_UPDATE_BYTES = AUDIO_OUT_RATE / 4 * AUDIO_OUT_FRAME_BYTES,
    AUDIO_OUT_CHUNK_FRAMES = 1024,
    AUDIO_OUT_TRACE_BLOCKS = 1000,
};

/* ---- SDL3, declared here (SDL_init.h, SDL_audio.h, SDL_error.h of SDL 3.4) ---- */

enum {
    SDL_INIT_AUDIO_FLAG = 0x10,
    SDL_DEFAULT_PLAYBACK = 0xFFFFFFFFu,
    SDL_AUDIO_S16_HOST = 0x8010, /* SDL_AUDIO_S16LE */
};

typedef struct sdl_audio_stream sdl_audio_stream;
typedef struct sdl_audio_spec {
    int format;
    int channels;
    int freq;
} sdl_audio_spec;
typedef void (*sdl_stream_callback)(void *userdata, sdl_audio_stream *stream, int additional, int total);

const uint32_t fe10_audio_out_sdl_mirror[7] = {
    SDL_INIT_AUDIO_FLAG, SDL_DEFAULT_PLAYBACK, SDL_AUDIO_S16_HOST, sizeof(sdl_audio_spec),
    offsetof(sdl_audio_spec, format), offsetof(sdl_audio_spec, channels), offsetof(sdl_audio_spec, freq),
};

typedef struct sdl_api {
    bool (*init_subsystem)(uint32_t flags);
    void (*quit_subsystem)(uint32_t flags);
    uint32_t (*was_init)(uint32_t flags);
    sdl_audio_stream *(*open_stream)(uint32_t device, const sdl_audio_spec *spec, sdl_stream_callback callback,
                                     void *userdata);
    bool (*put)(sdl_audio_stream *stream, const void *data, int length);
    int (*queued)(sdl_audio_stream *stream);
    bool (*resume)(sdl_audio_stream *stream);
    void (*destroy)(sdl_audio_stream *stream);
    const char *(*error)(void);
} sdl_api;

typedef struct sdl_import {
    const char *name;
    size_t slot;
} sdl_import;

static const sdl_import sdl_imports[] = {
    {"SDL_InitSubSystem", offsetof(sdl_api, init_subsystem)},
    {"SDL_QuitSubSystem", offsetof(sdl_api, quit_subsystem)},
    {"SDL_WasInit", offsetof(sdl_api, was_init)},
    {"SDL_OpenAudioDeviceStream", offsetof(sdl_api, open_stream)},
    {"SDL_PutAudioStreamData", offsetof(sdl_api, put)},
    {"SDL_GetAudioStreamQueued", offsetof(sdl_api, queued)},
    {"SDL_ResumeAudioStreamDevice", offsetof(sdl_api, resume)},
    {"SDL_DestroyAudioStream", offsetof(sdl_api, destroy)},
    {"SDL_GetError", offsetof(sdl_api, error)},
};

static sdl_api sdl;
static HMODULE sdl_library;

static int load_sdl(void)
{
    if (sdl_library) return 1;
    HMODULE library = LoadLibraryW(L"SDL3.dll");
    if (!library) {
        REPORT("SDL3.dll not found (error %lu): no sound\n", (unsigned long)GetLastError());
        return 0;
    }
    sdl_api api;
    for (size_t i = 0; i < sizeof sdl_imports / sizeof sdl_imports[0]; ++i) {
        FARPROC address = GetProcAddress(library, sdl_imports[i].name);
        if (!address) {
            REPORT("SDL3.dll has no %s: no sound\n", sdl_imports[i].name);
            FreeLibrary(library);
            return 0;
        }
        memcpy((char *)&api + sdl_imports[i].slot, &address, sizeof address);
    }
    sdl = api;
    sdl_library = library;
    return 1;
}

/* ---- state ---- */

static SRWLOCK lock = SRWLOCK_INIT;
static int opened, exit_registered;
static fe10_audio_out_layout layout = {0, 1};

static sdl_audio_stream *stream;
static int audio_subsystem, device_started;
static fe10_audio_out_stats stats;
static volatile LONG64 starved_pulls, starved_bytes;

static FILE *wav;
static uint64_t wav_bytes, wav_header_bytes;

/* SDL's thread asks for `additional` bytes more than the stream holds: the device will play that much silence. */
static void on_device_pull(void *userdata, sdl_audio_stream *pulled, int additional, int total)
{
    (void)userdata, (void)pulled, (void)total;
    if (additional <= 0) return;
    InterlockedIncrement64(&starved_pulls);
    InterlockedExchangeAdd64(&starved_bytes, additional);
}

static void open_device(void)
{
    const char *setting = getenv("FE10_AUDIO_DEVICE");
    if (setting && strcmp(setting, "0") == 0) {
        TRACE("device disabled (FE10_AUDIO_DEVICE=0)\n");
        return;
    }
    if (!load_sdl()) return;
    if (!sdl.init_subsystem(SDL_INIT_AUDIO_FLAG)) {
        REPORT("SDL audio not available (%s): no sound\n", sdl.error());
        return;
    }
    const sdl_audio_spec spec = {SDL_AUDIO_S16_HOST, AUDIO_OUT_CHANNELS, AUDIO_OUT_RATE};
    stream = sdl.open_stream(SDL_DEFAULT_PLAYBACK, &spec, on_device_pull, NULL);
    if (!stream) {
        REPORT("no audio device (%s): no sound\n", sdl.error());
        sdl.quit_subsystem(SDL_INIT_AUDIO_FLAG);
        return;
    }
    audio_subsystem = 1;
    device_started = 0;
    TRACE("device stream open: 32000 Hz s16 stereo, queue bound %d ms, start at %d ms\n", AUDIO_OUT_QUEUE_MS,
          AUDIO_OUT_START_MS);
}

/* Aurora's shutdown may have quit SDL before the process's exit handlers run; its streams are then gone. */
static void close_device(void)
{
    if (stream && sdl.was_init(SDL_INIT_AUDIO_FLAG)) sdl.destroy(stream);
    stream = NULL;
    if (audio_subsystem && sdl.was_init(SDL_INIT_AUDIO_FLAG)) sdl.quit_subsystem(SDL_INIT_AUDIO_FLAG);
    audio_subsystem = 0;
    device_started = 0;
}

static void put_le16(unsigned char *at, uint16_t value)
{
    at[0] = (unsigned char)value;
    at[1] = (unsigned char)(value >> 8);
}

static void put_le32(unsigned char *at, uint32_t value)
{
    put_le16(at, (uint16_t)value);
    put_le16(at + 2, (uint16_t)(value >> 16));
}

static void write_wav_header(void)
{
    unsigned char header[44];
    uint32_t data = (uint32_t)wav_bytes;
    memcpy(header, "RIFF", 4);
    put_le32(header + 4, 36 + data);
    memcpy(header + 8, "WAVEfmt ", 8);
    put_le32(header + 16, 16);
    put_le16(header + 20, 1); /* PCM */
    put_le16(header + 22, AUDIO_OUT_CHANNELS);
    put_le32(header + 24, AUDIO_OUT_RATE);
    put_le32(header + 28, AUDIO_OUT_RATE * AUDIO_OUT_FRAME_BYTES);
    put_le16(header + 32, AUDIO_OUT_FRAME_BYTES);
    put_le16(header + 34, 16);
    memcpy(header + 36, "data", 4);
    put_le32(header + 40, data);
    if (fseek(wav, 0, SEEK_SET) != 0 || fwrite(header, 1, sizeof header, wav) != sizeof header ||
        fseek(wav, 0, SEEK_END) != 0 || fflush(wav) != 0)
        REPORT("WAV header not written\n");
    wav_header_bytes = wav_bytes;
}

static void open_wav(void)
{
    const wchar_t *path = _wgetenv(L"FE10_AUDIO_WAV");
    if (!path || !*path) return;
    wav = _wfopen(path, L"wb");
    if (!wav) {
        REPORT("WAV capture %ls not opened\n", path);
        return;
    }
    wav_bytes = 0;
    write_wav_header();
    TRACE("WAV capture %ls\n", path);
}

static void close_wav(void)
{
    if (!wav) return;
    write_wav_header();
    fclose(wav);
    wav = NULL;
    TRACE("WAV capture closed: %llu frames\n", (unsigned long long)(wav_bytes / AUDIO_OUT_FRAME_BYTES));
}

static void write_wav(const int16_t *frames, uint32_t count)
{
    uint32_t bytes = count * AUDIO_OUT_FRAME_BYTES;
    if (wav_bytes + bytes > UINT32_MAX - 36) {
        REPORT("WAV capture full (4 GiB): stopped\n");
        close_wav();
        return;
    }
    if (fwrite(frames, 1, bytes, wav) != bytes) {
        REPORT("WAV capture write failed: stopped\n");
        close_wav();
        return;
    }
    wav_bytes += bytes;
    stats.wav_frames += count;
    if (wav_bytes - wav_header_bytes >= AUDIO_OUT_WAV_UPDATE_BYTES) write_wav_header();
}

static void close_locked(void)
{
    close_device();
    close_wav();
    opened = 0;
}

static void close_at_exit(void)
{
    fe10_audio_out_close();
}

static void open_locked(void)
{
    opened = 1;
    memset(&stats, 0, sizeof stats);
    InterlockedExchange64(&starved_pulls, 0);
    InterlockedExchange64(&starved_bytes, 0);
    open_device();
    open_wav();
    if (!exit_registered) exit_registered = atexit(close_at_exit) == 0;
}

/* ---- blocks ---- */

static uint16_t load16(const unsigned char *at)
{
    if (layout.big_endian) return (uint16_t)(at[0] << 8 | at[1]);
    uint16_t value;
    memcpy(&value, at, sizeof value);
    return value;
}

static void convert(const unsigned char *block, uint32_t count, int16_t *out)
{
    const int left = layout.right_first ? 2 : 0;
    for (uint32_t i = 0; i < count; ++i) {
        const unsigned char *frame = block + (size_t)i * AUDIO_OUT_FRAME_BYTES;
        out[2 * i] = (int16_t)load16(frame + left);
        out[2 * i + 1] = (int16_t)load16(frame + (2 - left));
    }
}

/* Whether the stream takes a block of `bytes`; starts the device once it holds AUDIO_OUT_START_MS. */
static int device_takes(uint32_t bytes)
{
    int queued = sdl.queued(stream);
    if (queued < 0) queued = 0;
    if ((uint64_t)queued + bytes > AUDIO_OUT_QUEUE_BYTES) {
        if (stats.dropped_blocks++ == 0 || trace_audio())
            REPORT("device queue full (%d bytes): block left out, %llu so far\n", queued,
                   (unsigned long long)stats.dropped_blocks);
        return 0;
    }
    uint32_t after = (uint32_t)queued + bytes;
    if (after > stats.max_queued_bytes) stats.max_queued_bytes = after;
    return 1;
}

static void device_put(const int16_t *frames, uint32_t count)
{
    if (!sdl.put(stream, frames, (int)(count * AUDIO_OUT_FRAME_BYTES))) {
        REPORT("SDL stream rejected a block (%s): no sound from now on\n", sdl.error());
        close_device();
        return;
    }
    stats.device_frames += count;
}

static void start_device_when_ready(void)
{
    if (device_started || sdl.queued(stream) < AUDIO_OUT_START_BYTES) return;
    if (!sdl.resume(stream)) {
        REPORT("audio device not started (%s): no sound\n", sdl.error());
        close_device();
        return;
    }
    device_started = 1;
    TRACE("device started after %llu blocks\n", (unsigned long long)stats.blocks);
}

static void trace_progress(void)
{
    if (!trace_audio() || stats.blocks % AUDIO_OUT_TRACE_BLOCKS) return;
    TRACE("%llu blocks, %llu frames; device %llu frames, queued %d, %llu left out, %lld starved pulls (%lld bytes); "
          "WAV %llu frames\n",
          (unsigned long long)stats.blocks, (unsigned long long)stats.frames,
          (unsigned long long)stats.device_frames, stream ? sdl.queued(stream) : -1,
          (unsigned long long)stats.dropped_blocks, (long long)starved_pulls, (long long)starved_bytes,
          (unsigned long long)stats.wav_frames);
}

void fe10_audio_out_block(const void *block, uint32_t length)
{
    if (!block || length < AUDIO_OUT_FRAME_BYTES) return;
    AcquireSRWLockExclusive(&lock);
    if (!opened) open_locked();
    uint32_t count = length / AUDIO_OUT_FRAME_BYTES;
    int to_device = stream && device_takes(count * AUDIO_OUT_FRAME_BYTES);
    static int16_t chunk[2 * AUDIO_OUT_CHUNK_FRAMES];
    for (uint32_t done = 0; done < count;) {
        uint32_t frames = count - done < AUDIO_OUT_CHUNK_FRAMES ? count - done : AUDIO_OUT_CHUNK_FRAMES;
        convert((const unsigned char *)block + (size_t)done * AUDIO_OUT_FRAME_BYTES, frames, chunk);
        if (wav) write_wav(chunk, frames);
        if (to_device && stream) device_put(chunk, frames);
        done += frames;
    }
    if (stream) start_device_when_ready();
    ++stats.blocks;
    stats.frames += count;
    trace_progress();
    ReleaseSRWLockExclusive(&lock);
}

void fe10_audio_out_set_layout(fe10_audio_out_layout next)
{
    AcquireSRWLockExclusive(&lock);
    layout = next;
    ReleaseSRWLockExclusive(&lock);
}

void fe10_audio_out_get_stats(fe10_audio_out_stats *out)
{
    AcquireSRWLockExclusive(&lock);
    *out = stats;
    out->starved_pulls = (uint64_t)starved_pulls;
    out->starved_bytes = (uint64_t)starved_bytes;
    out->device_open = stream != NULL;
    out->wav_open = wav != NULL;
    ReleaseSRWLockExclusive(&lock);
}

void fe10_audio_out_close(void)
{
    AcquireSRWLockExclusive(&lock);
    if (opened) {
        TRACE("close: %llu blocks, %llu left out, %lld starved pulls\n", (unsigned long long)stats.blocks,
              (unsigned long long)stats.dropped_blocks, (long long)starved_pulls);
        close_locked();
    }
    ReleaseSRWLockExclusive(&lock);
}
