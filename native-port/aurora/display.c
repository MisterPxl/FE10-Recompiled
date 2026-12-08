#include <aurora/aurora.h>
#include <aurora/dvd.h>
#include <aurora/event.h>
#include <SDL3/SDL_timer.h>
#include <dolphin/card.h>
#include <dolphin/gx/GXFrameBuffer.h>
#include <dolphin/vi.h>

#include "../os_clock.h"
#include "../archive_entry.h"
#include <stddef.h>

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

void fe10_gx_close_primitive(void);

static bool started;
static bool windowed;
static bool frame_open;
static u16 copy_source_height;

struct vi_state {
    uint64_t epoch;
    uint64_t period;
    uint64_t first_retrace;
    uint64_t latch_at;
    void *requested;
    void *next;
    void *current;
    bool black;
};

static struct vi_state vi;
static const uint64_t ntsc_period = UINT64_C(1001000000000) / 60000;
static const uint64_t pal_period = UINT64_C(1000000000) / 50;

struct display_alarm {
    uint64_t deadline;
    void (*handler)(void);
};

_Static_assert(sizeof(struct display_alarm) <= 0x30, "DisplayInit alarm storage");
static void *pending_alarm;

static uint64_t retrace_at(uint64_t now)
{
    return vi.period ? vi.first_retrace + (now - vi.epoch) / vi.period : 0;
}

static void latch_framebuffer(uint64_t retrace)
{
    if (vi.latch_at && retrace >= vi.latch_at) {
        vi.current = vi.next;
        vi.latch_at = 0;
    }
}

/* FE10_WINDOW=1 opens a window even where the caller asked for none (the bench and its probes start headless). */
bool fe10_aurora_start(const char *disc, bool headless)
{
    if (started)
        return true;
    if (!disc || !*disc)
        return false;
    const char *window = getenv("FE10_WINDOW");
    if (window && *window && strcmp(window, "0") != 0)
        headless = false;
    windowed = !headless;

    const AuroraConfig config = {
        .appName = "FE10",
        .userPath = getenv("FE10_AURORA_USER_DIR"),
        .allowCpuAdapter = headless,
        .emulateXfb = true,
        .logLevel = LOG_INFO,
        .gxProcessingMode = GX_PROCESSING_INLINE,
        .surface.type = headless ? AURORA_SURFACE_HEADLESS : AURORA_SURFACE_SDL_MANAGED,
    };
    char name[] = "FE10";
    char *argv[] = {name, NULL};
    aurora_initialize(1, argv, &config);
    if (!aurora_dvd_open(disc)) {
        aurora_shutdown();
        return false;
    }

    started = true;
    return true;
}

void fe10_aurora_stop(void)
{
    if (started) {
        aurora_dvd_close();
        aurora_shutdown();
        vi = (struct vi_state){0};
        copy_source_height = 0;
        pending_alarm = NULL;
        frame_open = false;
        windowed = false;
        started = false;
    }
}

/* A game frame runs from fn_8023550C (viewport) to fn_802355D4 (copy to the XFB, then GXDrawDone), and Aurora
 * draws only between aurora_begin_frame and aurora_end_frame. When the game falls behind, main skips
 * fn_802355D4: the next frame then closes the open one, which presents the previous XFB again, as the console
 * keeps showing it. */
bool fe10_aurora_frame_begin(void)
{
    if (frame_open) {
        fe10_gx_close_primitive();
        aurora_end_frame();
    }
    /* A window needs its events taken, or the system takes it for hung. The game has no way out of its own:
     * closing the window ends the process here, without the orderly stop. */
    if (windowed)
        for (const AuroraEvent *event = aurora_update(); event && event->type != AURORA_NONE; ++event)
            if (event->type == AURORA_EXIT) {
                fflush(stdout);
                _Exit(0);
            }
    frame_open = aurora_begin_frame();
    return frame_open;
}

void fe10_aurora_frame_end(void)
{
    if (frame_open) {
        fe10_gx_close_primitive();
        aurora_end_frame();
        frame_open = false;
    }
}

/* The archive manager keeps its file records in this layout and hands them to Aurora's DVD. */
_Static_assert(sizeof(FE10ArchiveFile) == sizeof(DVDFileInfo), "archive file record size");
_Static_assert(offsetof(FE10ArchiveFile, user) == offsetof(DVDFileInfo, cb.userData), "archive user pointer");
_Static_assert(offsetof(FE10ArchiveFile, start) == offsetof(DVDFileInfo, startAddr), "archive start");
_Static_assert(offsetof(FE10ArchiveFile, length) == offsetof(DVDFileInfo, length), "archive length");
_Static_assert(offsetof(FE10ArchiveFile, callback) == offsetof(DVDFileInfo, callback), "archive callback");
_Static_assert(offsetof(FE10ArchiveFile, handle) == offsetof(DVDFileInfo, auroraHandle), "archive handle");

/* The console moves a read in whole 32-byte units (the SDK requires the length to be a multiple of 32),
 * so a read that ends the file reports the rounded length. Aurora reports the bytes of the file. The
 * archive manager adds this value to its position and reads again until it reaches the rounded size, so
 * the shorter count made it ask for 32 bytes past the end of the file forever. The rest of the unit is
 * zero here; the console delivers whatever follows the file on the disc. */
u32 fe10_dvd_transferred_size(DVDFileInfo *info)
{
    const u32 transferred = (u32)DVDGetTransferredSize(info);
    const u32 rounded = (transferred + 31u) & ~31u;
    if (rounded != transferred && info != NULL && info->cb.addr != NULL)
        memset((unsigned char *)info->cb.addr + transferred, 0, rounded - transferred);
    return rounded;
}

void fn_802F1AB0(void)
{
    const DVDDiskID *id = DVDGetCurrentDiskID();
    char game[sizeof id->gameName + 1] = {0};
    char maker[sizeof id->company + 1] = {0};
    memcpy(game, id->gameName, sizeof id->gameName);
    memcpy(maker, id->company, sizeof id->company);
    CARDInit(game, maker);
}

void fn_80304770(u16 left, u16 top, u16 width, u16 height)
{
    GXSetDispCopySrc(left, top, width, height);
    copy_source_height = height;
}

u32 fn_80304BA8(float scale)
{
    const float reciprocal = 256.0f / scale;
    if (!copy_source_height || !(reciprocal >= 1.0f && reciprocal < 4294967296.0f)
        || ((u32)reciprocal & 0x1ff) == 0)
        return 0;
    GXSetDispCopyYScale(scale);
    return GXGetNumXfbLines(copy_source_height, scale);
}

void fe10_aurora_vi_init(void)
{
    VIInit();
    if (!vi.period) {
        vi.epoch = SDL_GetTicksNS();
        vi.period = ntsc_period;
    }
}

void fn_803304B4(const GXRenderModeObj *mode)
{
    VIConfigure(mode);
    const uint64_t period = mode && (mode->viTVmode >> 2) == 1 ? pal_period : ntsc_period;
    if (period != vi.period) {
        const uint64_t now = SDL_GetTicksNS();
        vi.first_retrace = retrace_at(now);
        vi.epoch = now;
        vi.period = period;
    }
}

/* Aurora presents its GPU XFB. VI also tracks the guest's native buffer addresses. */
void fn_803310B0(void *framebuffer) { vi.requested = framebuffer; }

void fn_80330F9C(void)
{
    VIFlush();
    const uint64_t retrace = retrace_at(SDL_GetTicksNS());
    latch_framebuffer(retrace);
    vi.next = vi.requested;
    vi.latch_at = retrace + 1;
}

void *VIGetCurrentFrameBuffer(void)
{
    latch_framebuffer(retrace_at(SDL_GetTicksNS()));
    return vi.current;
}

void *VIGetNextFrameBuffer(void) { return vi.next; }

u32 fn_80331194(void)
{
    return (u32)retrace_at(SDL_GetTicksNS());
}

/* VISetBlack. The console then sends black instead of the XFB. Aurora presents the XFB copy all the same:
 * only the state is kept. */
void fn_8033111C(BOOL black) { vi.black = black != 0; }

/* VIGetNextField. The fields of an interlaced signal alternate at each retrace, and the THP player waits
 * for a given one before it starts a video. Which parity is the upper field (0) is not known; with field
 * rendering, GXSetViewportJitter moves every other frame up by half a line. */
u32 fn_8033119C(void)
{
    return (u32)((retrace_at(SDL_GetTicksNS()) + 1) & 1);
}

void fn_80317974(void *storage)
{
    const struct display_alarm alarm = {0};
    memcpy(storage, &alarm, sizeof alarm);
    if (pending_alarm == storage)
        pending_alarm = NULL;
}

void fn_80317BD4(void *storage, int64_t ticks, void (*handler)(void))
{
    const uint64_t now = SDL_GetTicksNS();
    const double delay = ticks > 0 ? (double)ticks * SDL_NS_PER_SECOND / FE10_WII_TIMEBASE_HZ : 0;
    const uint64_t deadline = delay < (double)(UINT64_MAX - now) ? now + (uint64_t)delay : UINT64_MAX;
    const struct display_alarm alarm = {deadline, handler};
    memcpy(storage, &alarm, sizeof alarm);
    pending_alarm = handler ? storage : NULL;
}

/* Waits for the next retrace and returns the alarm handler that has come due, if any. The caller runs the
 * handler: it is game code, which must not run while this thread has given up its turn. */
void (*fe10_aurora_vi_wait(void))(void)
{
    if (!vi.period)
        fe10_aurora_vi_init();
    uint64_t now = SDL_GetTicksNS();
    const uint64_t remaining = vi.period - (now - vi.epoch) % vi.period;
    const uint64_t deadline = now + remaining;
    do {
        SDL_DelayPrecise(deadline - now);
        now = SDL_GetTicksNS();
    } while (now < deadline);
    latch_framebuffer(retrace_at(now));

    if (pending_alarm) {
        struct display_alarm alarm;
        memcpy(&alarm, pending_alarm, sizeof alarm);
        if (now >= alarm.deadline) {
            pending_alarm = NULL;
            return alarm.handler;
        }
    }
    return NULL;
}
