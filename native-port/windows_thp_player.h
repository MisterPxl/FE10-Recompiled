#ifndef FE10_WINDOWS_THP_PLAYER_H
#define FE10_WINDOWS_THP_PLAYER_H

/* The movie player's state (lbl_80420420, DolphinSDK THPPlayer sample shape) in its native layout: the file is
 * Aurora's DVDFileInfo, so the player's own address still opens and reads the movie, and every pointer is eight
 * bytes. Field names are the console offsets used by the game's sources. From the header to the audio info the
 * fields keep the order of the .thp file, which the player copies in block by block; Open converts each block to
 * host order (fe10_thp_host_words) right after the copy. The movie data stays big-endian: its size words are read
 * with fe10_thp_be32, its components by the decoders, which read them big-endian themselves. */

#include "archive_entry.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef struct THPReadBuffer {
    unsigned char *ptr;
    int frameNumber;
    int isValid;
} THPReadBuffer;

typedef struct THPTextureSet {
    unsigned char *y;
    unsigned char *u;
    unsigned char *v;
    int frameNumber;
} THPTextureSet;

typedef struct THPAudioBuf {
    short *a0;      /* buffer */
    short *cur;     /* curPtr */
    unsigned int valid;
} THPAudioBuf;

typedef struct THPPlayer {
    FE10ArchiveFile file;
    char a3c[4];             /* "THP" */
    unsigned int a40;        /* version */
    int a44;                 /* bufSize */
    int a48;                 /* audioMaxSamples */
    float a4c;               /* frameRate */
    unsigned int a50;        /* numFrames */
    unsigned int a54;        /* firstFrameSize */
    int a58;                 /* movieDataSize */
    int a5c;                 /* compInfoDataOffsets */
    unsigned int a60;        /* offsetDataOffsets */
    int a64;                 /* movieDataOffsets */
    unsigned int a68;        /* finalFrameDataOffsets */
    unsigned int a6c;        /* numComponents */
    unsigned char a70[16];   /* frameComp */
    int a80;                 /* xSize */
    int a84;                 /* ySize */
    unsigned int a88;        /* videoType */
    unsigned int p8c[4];     /* sndChannels, sndFrequency, sndNumSamples, sndNumTracks */
    void *a9c;               /* thpWork */
    int a0;                  /* open */
    unsigned char a4;        /* state */
    unsigned char a5;        /* internalState */
    unsigned char a6;        /* playFlag */
    unsigned char a7;        /* audioExist */
    int a8;                  /* dvdError */
    int ac;                  /* videoError */
    int b0;                  /* onMemory */
    unsigned char *b4;       /* movieData */
    int b8;                  /* initOffset */
    int bc;                  /* initReadSize */
    int c0;                  /* initReadFrame */
    long long c8;            /* curField */
    int d0;
    unsigned int d4;
    int d8;                  /* videoDecodeCount */
    float dc;                /* curVolume */
    float e0;                /* targetVolume */
    float e4;                /* deltaVolume */
    int e8;                  /* rampCount */
    int ec;                  /* curAudioTrack */
    int f0;                  /* curVideoNumber */
    int f4;                  /* curAudioNumber */
    int f8;                  /* stereo output flag of Open */
    THPTextureSet *fc;       /* dispTextureSet */
    THPAudioBuf *buf;        /* playAudioBuffer */
    THPReadBuffer a104[10];  /* readBuffer */
    THPTextureSet a17c[3];   /* textureSet */
    THPAudioBuf a1ac[6];     /* audioBuffer */
} THPPlayer;

/* The game's C++ sources are compiled as C++98; clang takes _Static_assert there too. */
_Static_assert(__builtin_offsetof(THPPlayer, a6c) - __builtin_offsetof(THPPlayer, a3c) == 0x30,
               "the THP header block keeps the file's layout");

extern THPPlayer lbl_80420420;

/* Mode 1 of the AI callback (fn_80237428): AX's block of this interrupt and of the one before. */
extern short *fe10_thp_ax_block, *fe10_thp_ax_previous;

/* The buffer of the last AIInitDMA, the console's DMA start register at full width (windows_audio.c). */
void *fe10_ai_dma_start_buffer(void);

static inline unsigned int fe10_thp_be32(const void *address)
{
    unsigned int value;
    __builtin_memcpy(&value, address, sizeof value);
    return __builtin_bswap32(value);
}

/* A block of 32-bit fields copied from the file, converted in place. */
static inline void fe10_thp_host_words(void *block, unsigned int count)
{
    unsigned char *word = (unsigned char *)block;
    unsigned int i;
    for (i = 0; i < count; ++i, word += 4) {
        unsigned int value = fe10_thp_be32(word);
        __builtin_memcpy(word, &value, sizeof value);
    }
}

#ifdef __cplusplus
}
#endif

#endif
