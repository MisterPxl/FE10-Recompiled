/* Sound output of the AI's DMA blocks (windows_audio_out.c). */
#ifndef FE10_WINDOWS_AUDIO_OUT_H
#define FE10_WINDOWS_AUDIO_OUT_H

#include <stdint.h>

/* How the buffer given to AIInitDMA holds one stereo frame: two 16-bit samples. */
typedef struct fe10_audio_out_layout {
    int big_endian;  /* 1: as the console's memory holds them; 0: in host order */
    int right_first; /* 1: right sample, then left (the DSP's order) */
} fe10_audio_out_layout;

typedef struct fe10_audio_out_stats {
    uint64_t blocks;          /* AI blocks taken */
    uint64_t frames;          /* stereo frames converted */
    uint64_t device_frames;   /* frames put into the SDL stream */
    uint64_t dropped_blocks;  /* blocks left out of the stream: it already held the latency bound */
    uint64_t starved_pulls;   /* device pulls that found the stream short */
    uint64_t starved_bytes;   /* bytes those pulls missed, played as silence */
    uint64_t wav_frames;      /* frames written to the capture */
    uint32_t max_queued_bytes;
    int device_open;
    int wav_open;
} fe10_audio_out_stats;

/* One AI block of `length` bytes, 32 kHz stereo, taken when the AI has played it. */
void fe10_audio_out_block(const void *block, uint32_t length);
void fe10_audio_out_set_layout(fe10_audio_out_layout layout);
void fe10_audio_out_get_stats(fe10_audio_out_stats *stats);
/* Finishes the capture and closes the device; the next block opens them again from the environment. */
void fe10_audio_out_close(void);

/* SDL3 values the module declares itself (it loads SDL3.dll at run time), checked by
 * tools/native/checks/check_native_audio_out.c against SDL's headers: SDL_INIT_AUDIO, SDL_AUDIO_DEVICE_DEFAULT_PLAYBACK,
 * SDL_AUDIO_S16, sizeof(SDL_AudioSpec) and the offsets of its format, channels and freq. */
extern const uint32_t fe10_audio_out_sdl_mirror[7];

#endif
