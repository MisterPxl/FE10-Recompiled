/* Probe of the game's movie player (lbl_80420420, the DolphinSDK THPPlayer sample shape) on a movie of the disc:
 * the player's own objects, compiled for x64 with tools/native/overlays/native_thp_overlay.py, run in AI mode 1 (AX active, as the
 * game's fn_800D1818 asks with fn_80236218(1)) and play the whole movie.
 *
 * Sequence of the game's movie procs (rK_800CF8BC/fn_800D2560.cpp): Init(1), Open(name, onMemory 0, extra 0),
 * BufferSize, SetBuffer, Prepare(frame 0, no loop, track 0), Play; then the post-retrace callback the player hands to
 * VISetPostRetraceCallback (fn_8032F774, defined here: graphics' VI has none yet) is called at 59.94 Hz from the
 * main thread, which also releases the game threads between fields (read, video and audio threads); after each
 * field the probe calls DrawDone (fn_802373BC) as the movie proc's drawing does. At the end: Stop, Close, Quit.
 *
 * Checks of the probe itself:
 * - each texture set shown (lbl_80420420.fc after a retrace) holds the planes of its frame: the probe decodes that
 *   frame of its own copy of the movie with the same decoder (fn_8032A274) and compares the bytes;
 * - shown frame numbers increase by one, every frame of the movie is shown, the player reaches state 3 (played);
 * - no frame was dropped by the AX mixer, and the frames given to the decoder decoded without error.
 * The sound is checked by check_native_thp_player.py: the FE10_AUDIO_WAV capture against its own decoding.
 *
 * Arguments: <movie path on the disc> <local copy of the movie> <frame dump directory> <frames to dump, comma list>
 *            <time limit in ms>. */
#include "windows_thp_player.h"

#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

extern "C" {
bool fe10_aurora_start(const char *disc, bool headless);
void fe10_os_safe_point(void);
void fe10_os_idle_yield(void);
void fe10_os_host_wait_begin(void);
void fe10_os_host_wait_end(void);
void AIInit(void *stack);
void AXInit(void);
void AIStopDMA(void);
void fe10_audio_out_close(void);
unsigned long long fe10_audio_dsp_frames(void);
extern unsigned long long fe10_audio_frames_mixed, fe10_audio_frames_unmixed;
const char *fe10_ax_mixer_error(void);
void *__stdcall GetCurrentProcess(void);
int __stdcall TerminateProcess(void *process, unsigned int code);
void __stdcall Sleep(unsigned long ms);
int __stdcall QueryPerformanceCounter(long long *count);
int __stdcall QueryPerformanceFrequency(long long *frequency);
unsigned int fe10_mem2_arena_lo(void) __asm__("OSGetMEM2ArenaLo");
unsigned int fe10_mem2_arena_hi(void) __asm__("OSGetMEM2ArenaHi");
void *fe10_native_archive_decode(unsigned int address);

/* The player (game names of the DolphinSDK sample's functions). */
int fn_80236218(int audioSystem);                          /* THPPlayerInit */
int fn_80236384(const char *name, int onMemory, int extra); /* THPPlayerOpen */
unsigned int fn_80236680(void);                            /* THPPlayerCalcNeedMemory */
int fn_80236738(unsigned char *buffer);                    /* THPPlayerSetBuffer */
int fn_80236A5C(int frame, int flags, int audioTrack);     /* THPPlayerPrepare */
int fn_80236CDC(void);                                     /* THPPlayerPlay */
unsigned char fn_802373AC(void);                           /* THPPlayerGetState */
void fn_80236D3C(void);                                    /* THPPlayerStop */
int fn_8023662C(void);                                     /* THPPlayerClose */
void fn_80236334(void);                                    /* THPPlayerQuit */
void fn_802373BC(void);                                    /* THPPlayerDrawDone */
int fn_8032A274(const void *file, void *y, void *u, void *v, void *work); /* THPVideoDecode */

/* VISetPostRetraceCallback: the probe is the video interface. */
typedef void (*RetraceCallback)(void);
static RetraceCallback retraceCallback;
void *fn_8032F774(void *callback)
{
    RetraceCallback previous = retraceCallback;
    retraceCallback = (RetraceCallback)callback;
    return (void *)previous;
}

#ifdef FE10_THP_LOCAL_DECODERS
/* Aurora's decoders (lib/dolphin/thp) compiled into the probe, under the game's names. */
int THPInit(void);
int THPVideoDecode(const void *file, void *tileY, void *tileU, void *tileV, void *work);
unsigned int THPAudioDecode(short *buffer, const unsigned char *audioFrame, int flag);
int fn_8032D5A8(void) { return THPInit(); }
int fn_8032A274(const void *file, void *y, void *u, void *v, void *work) { return THPVideoDecode(file, y, u, v, work); }
unsigned int fn_8032D644(short *buffer, const unsigned char *frame, int flag)
{
    return THPAudioDecode(buffer, frame, flag);
}
#endif
}

THPPlayer lbl_80420420;
/* "THP", the magic Open compares (a string of the DOL's .rodata). */
extern "C" char lbl_80372750[4] = "THP";

namespace {

int failures;
#define CHECK(c, ...)                                                                                              \
    do {                                                                                                           \
        if (!(c)) {                                                                                                \
            ++failures;                                                                                            \
            printf("FAIL %s:%d: ", __FILE__, __LINE__);                                                            \
            printf(__VA_ARGS__);                                                                                   \
            printf("\n");                                                                                          \
        }                                                                                                          \
    } while (0)

unsigned int Be32(const unsigned char *pData) { return fe10_thp_be32(pData); }

/* Bytes of a plane in the decoder's GX I8 tiles. */
unsigned int TiledSize(unsigned int width, unsigned int height) { return (width + 7) / 8 * ((height + 3) / 4) * 32; }

/* The movie as read by the probe: the offset and size of each frame's video component. */
struct Movie {
    unsigned char *data;
    long size;
    unsigned int frames;
    unsigned int components;
    unsigned char kinds[16];
    unsigned int width;
    unsigned int height;
    long *videoOffsets;
};

bool ReadMovie(const char *path, Movie &rMovie)
{
    FILE *const file = fopen(path, "rb");
    if (file == NULL) return false;
    fseek(file, 0, SEEK_END);
    rMovie.size = ftell(file);
    fseek(file, 0, SEEK_SET);
    rMovie.data = static_cast<unsigned char *>(malloc(static_cast<size_t>(rMovie.size)));
    const size_t read = fread(rMovie.data, 1, static_cast<size_t>(rMovie.size), file);
    fclose(file);
    if (read != static_cast<size_t>(rMovie.size) || memcmp(rMovie.data, "THP", 4) != 0) return false;
    const unsigned char *const pData = rMovie.data;
    rMovie.frames = Be32(pData + 0x14);
    const unsigned int compInfo = Be32(pData + 0x20);
    rMovie.components = Be32(pData + compInfo);
    if (rMovie.components > 16) return false;
    memcpy(rMovie.kinds, pData + compInfo + 4, 16);
    unsigned int info = compInfo + 20;
    for (unsigned int i = 0; i < rMovie.components; ++i) {
        if (rMovie.kinds[i] == 0) {
            rMovie.width = Be32(pData + info);
            rMovie.height = Be32(pData + info + 4);
            info += 12;
        } else if (rMovie.kinds[i] == 1) {
            info += 16;
        }
    }
    rMovie.videoOffsets = static_cast<long *>(calloc(rMovie.frames, sizeof(long)));
    unsigned int offset = Be32(pData + 0x28);
    unsigned int size = Be32(pData + 0x18);
    for (unsigned int frame = 0; frame < rMovie.frames; ++frame) {
        unsigned int at = offset + 8 + 4 * rMovie.components;
        for (unsigned int i = 0; i < rMovie.components; ++i) {
            if (rMovie.kinds[i] == 0) rMovie.videoOffsets[frame] = at;
            at += Be32(pData + offset + 8 + 4 * i);
        }
        const unsigned int next = Be32(pData + offset);
        offset += size;
        size = next;
    }
    return true;
}

long long Now()
{
    long long counter;
    QueryPerformanceCounter(&counter);
    return counter;
}

/* The probe's buffers in the MEM2 arena, where the game's heap gives the player its memory. */
unsigned char *TakeArena(unsigned int bytes)
{
    const unsigned int low = (fe10_mem2_arena_lo() + 31u) & ~31u;
    if (bytes > fe10_mem2_arena_hi() - low) return NULL;
    return static_cast<unsigned char *>(fe10_native_archive_decode(low));
}

struct Shown {
    int lastFrame;
    unsigned int count;
    unsigned int mismatches;
    unsigned int outOfOrder;
    unsigned int decodeErrors;
};

/* One plane as the decoder writes it (GX I8: 8x4 tiles, rows of tiles), written out as linear rows. */
void WriteUntiled(FILE *pFile, const unsigned char *pTiled, unsigned int width, unsigned int height)
{
    const unsigned int tilesPerRow = (width + 7) / 8;
    for (unsigned int y = 0; y < height; ++y) {
        for (unsigned int x = 0; x < width; ++x) {
            const unsigned int tile = (y / 4) * tilesPerRow + x / 8;
            fputc(pTiled[tile * 32 + (y & 3) * 8 + (x & 7)], pFile);
        }
    }
}

void DumpPlanes(const char *directory, int frame, const THPTextureSet &rSet, unsigned int width, unsigned int height)
{
    char path[1024];
    snprintf(path, sizeof path, "%s/frame%d.yuv", directory, frame);
    FILE *const file = fopen(path, "wb");
    if (file == NULL) return;
    WriteUntiled(file, rSet.y, width, height);
    WriteUntiled(file, rSet.u, (width + 1) / 2, (height + 1) / 2);
    WriteUntiled(file, rSet.v, (width + 1) / 2, (height + 1) / 2);
    fclose(file);
}

bool Listed(const char *list, int frame)
{
    char buffer[512];
    snprintf(buffer, sizeof buffer, ",%s,", list);
    char item[32];
    snprintf(item, sizeof item, ",%d,", frame);
    return strstr(buffer, item) != NULL;
}

/* The texture set on display after a retrace, checked against the probe's own decoding of its frame. */
void Observe(const Movie &rMovie, Shown &rShown, unsigned char *pScratch[3], const char *dumpDirectory,
             const char *dumpList)
{
    const THPTextureSet *const pSet = lbl_80420420.fc;
    if (pSet == NULL || pSet->frameNumber == rShown.lastFrame) return;
    const int frame = static_cast<int>((pSet->frameNumber + lbl_80420420.c0) % lbl_80420420.a50);
    if (rShown.count != 0 && pSet->frameNumber != rShown.lastFrame + 1) {
        ++rShown.outOfOrder;
        printf("shown frame %d after %d\n", pSet->frameNumber, rShown.lastFrame);
    }
    rShown.lastFrame = pSet->frameNumber;
    ++rShown.count;
    const unsigned int luma = TiledSize(rMovie.width, rMovie.height);
    const unsigned int chroma = TiledSize((rMovie.width + 1) / 2, (rMovie.height + 1) / 2);
    if (fn_8032A274(rMovie.data + rMovie.videoOffsets[frame], pScratch[0], pScratch[1], pScratch[2],
                    lbl_80420420.a9c) != 0) {
        ++rShown.decodeErrors;
    }
    if (memcmp(pSet->y, pScratch[0], luma) != 0 || memcmp(pSet->u, pScratch[1], chroma) != 0
        || memcmp(pSet->v, pScratch[2], chroma) != 0) {
        if (rShown.mismatches < 5) printf("frame %d: the shown planes differ from its decoding\n", frame);
        ++rShown.mismatches;
    }
    if (Listed(dumpList, frame)) DumpPlanes(dumpDirectory, frame, *pSet, rMovie.width, rMovie.height);
}

} // namespace

int main(int argc, char **argv)
{
    if (argc < 6) {
        printf("usage: %s <movie on disc> <local copy> <dump directory> <dump frames> <limit ms>\n", argv[0]);
        return 2;
    }
    const char *const discPath = argv[1];
    const char *const dumpDirectory = argv[3];
    const char *const dumpList = argv[4];
    const long long limitMs = atoll(argv[5]);
    Movie movie = {};
    CHECK(ReadMovie(argv[2], movie), "cannot read the movie copy %s", argv[2]);
    CHECK(fe10_aurora_start(getenv("FE10_DISC"), true), "Aurora could not mount FE10_DISC");
    if (failures) goto done;

    {
        /* fn_8024CF54 starts the AI and the AX before any movie: fn_80236218(1) refuses without AX's callback. */
        AIInit(NULL);
        AXInit();
        printf("PLAYER sizeof=%u\n", static_cast<unsigned>(sizeof(THPPlayer)));
        CHECK(fn_80236218(1) != 0, "THPPlayerInit(1) failed");
        CHECK(fn_80236384(discPath, 0, 0) != 0, "THPPlayerOpen(%s) failed", discPath);
        if (failures) goto done;
        printf("OPEN version=0x%X frames=%u rate=%.4f size=%dx%d videoType=%u audio=%u channels=%u frequency=%u "
               "tracks=%u bufSize=%d audioMax=%d stereoFlag=%d\n",
               lbl_80420420.a40, lbl_80420420.a50, lbl_80420420.a4c, lbl_80420420.a80, lbl_80420420.a84,
               lbl_80420420.a88, lbl_80420420.a7, lbl_80420420.p8c[0], lbl_80420420.p8c[1], lbl_80420420.p8c[3],
               lbl_80420420.a44, lbl_80420420.a48, lbl_80420420.f8);
        CHECK(lbl_80420420.a50 == movie.frames && static_cast<unsigned>(lbl_80420420.a80) == movie.width
                  && static_cast<unsigned>(lbl_80420420.a84) == movie.height,
              "the player's header differs from the file's");

        const unsigned int need = fn_80236680();
        const unsigned int luma = TiledSize(movie.width, movie.height);
        const unsigned int chroma = TiledSize((movie.width + 1) / 2, (movie.height + 1) / 2);
        unsigned char *const pBuffer = TakeArena(((need + 31u) & ~31u) + luma + 2 * chroma);
        CHECK(pBuffer != NULL, "no arena for %u bytes", need);
        if (failures) goto done;
        unsigned char *pScratch[3] = {pBuffer + ((need + 31u) & ~31u), NULL, NULL};
        pScratch[1] = pScratch[0] + luma;
        pScratch[2] = pScratch[1] + chroma;
        printf("BUFFER %u bytes\n", need);
        CHECK(fn_80236738(pBuffer) != 0, "THPPlayerSetBuffer failed");
        CHECK(fn_80236A5C(0, 0, 0) != 0, "THPPlayerPrepare failed (dvdError %d, videoError %d)", lbl_80420420.a8,
              lbl_80420420.ac);
        CHECK(retraceCallback != NULL, "Prepare set no post-retrace callback");
        if (failures) goto done;
        printf("PREPARED state=%u internal=%u\n", fn_802373AC(), lbl_80420420.a5);
        CHECK(fn_80236CDC() != 0, "THPPlayerPlay failed");

        const unsigned long long mixedBefore = fe10_audio_frames_mixed;
        const unsigned long long unmixedBefore = fe10_audio_frames_unmixed;
        const unsigned long long dspBefore = fe10_audio_dsp_frames();
        long long frequency;
        QueryPerformanceFrequency(&frequency);
        const long long start = Now();
        long long fields = 0;
        long long endedAt = -1;
        Shown shown = {-1, 0, 0, 0, 0};
        for (;;) {
            fe10_os_host_wait_begin();
            Sleep(1);
            fe10_os_host_wait_end();
            fe10_os_safe_point();
            fe10_os_idle_yield();
            const long long elapsed = Now() - start;
            /* NTSC: 60000 / 1001 fields a second. */
            const long long due = elapsed * 60000 / (1001 * frequency);
            while (fields < due) {
                if (retraceCallback) retraceCallback();
                ++fields;
                Observe(movie, shown, pScratch, dumpDirectory, dumpList);
                /* The movie proc's drawing ends with DrawDone, which gives the sets shown before back. */
                fn_802373BC();
            }
            const long long ms = elapsed * 1000 / frequency;
            if (fn_802373AC() == 3 && endedAt < 0) endedAt = ms;
            /* The sound queued behind the last image plays out in the next half second. */
            if ((endedAt >= 0 && ms - endedAt > 500) || ms > limitMs) break;
        }
        const long long ms = (Now() - start) * 1000 / frequency;
        printf("PLAYED state=%u after %lld ms (%lld fields), ended at %lld ms; shown %u frames, %u out of order, "
               "%u differing, %u decode errors; video decodes %d, audio buffers %d; dvdError %d videoError %d\n",
               fn_802373AC(), ms, fields, endedAt, shown.count, shown.outOfOrder, shown.mismatches,
               shown.decodeErrors, lbl_80420420.d8, lbl_80420420.f4, lbl_80420420.a8, lbl_80420420.ac);
        const unsigned long long unmixed = fe10_audio_frames_unmixed - unmixedBefore;
        printf("AUDIO dsp_frames=%llu mixed=%llu unmixed=%llu (%s)\n", fe10_audio_dsp_frames() - dspBefore,
               fe10_audio_frames_mixed - mixedBefore, unmixed, unmixed ? fe10_ax_mixer_error() : "");
        CHECK(endedAt >= 0, "the player did not reach state 3 within %lld ms", limitMs);
        CHECK(shown.count == movie.frames, "%u frames shown of %u", shown.count, movie.frames);
        CHECK(shown.outOfOrder == 0, "%u frames shown out of order", shown.outOfOrder);
        CHECK(shown.mismatches == 0, "%u shown frames differ from their decoding", shown.mismatches);
        CHECK(shown.decodeErrors == 0, "%u frames did not decode", shown.decodeErrors);
        CHECK(lbl_80420420.a8 == 0 && lbl_80420420.ac == 0, "player errors: dvd %d video %d", lbl_80420420.a8,
              lbl_80420420.ac);
        CHECK(unmixed == 0, "%llu AX frames not mixed", unmixed);

        fn_80236D3C();
        CHECK(fn_8023662C() != 0, "THPPlayerClose failed");
        fn_80236334();
    }

done:
    AIStopDMA();
    fe10_audio_out_close();
    printf(failures ? "check_native_thp_player: %d failure(s)\n" : "check_native_thp_player: ok\n", failures);
    fflush(NULL);
    /* The player's and AX's threads and Aurora are still running: leave as check_native_nw4r_sound does. */
    TerminateProcess(GetCurrentProcess(), failures ? 1u : 0u);
    return failures ? 1 : 0;
}
