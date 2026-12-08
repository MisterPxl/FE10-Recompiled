#include "memory_ranges.h"

#include <stdbool.h>
#include <stdlib.h>

bool fe10_aurora_start(const char *disc, bool headless);
void fe10_aurora_stop(void);
void fe10_aurora_vi_init(void);
void *fe10_aurora_gx_init(void *fifo, unsigned int size);
_Noreturn void OSPanic(const char *file, int line, const char *format, ...);

void fn_8032FAD0(void)
{
    if (!fe10_aurora_start(getenv("FE10_DISC"), false))
        OSPanic(__FILE__, __LINE__, "Aurora could not mount the disc specified by FE10_DISC");
    fe10_aurora_vi_init();
}

void *GXInit(unsigned int fifo_address, unsigned int size)
{
    return fe10_aurora_gx_init(fe10_native_archive_decode(fifo_address), size);
}

/* The Windows boot profile starts cold with Aurora's NTSC interlaced mode. */
unsigned int OSGetResetCode(void) { return 0; }
unsigned int fn_80331328(void) { return 0; } /* VIGetScanMode */
unsigned int fn_80331388(void) { return 0; } /* VIGetDTVStatus */

/* The Wii diagnostic counts mismatches from the VI hardware interrupt. */
void fn_80331608(void) {}  /* VISetVSyncTimingTest */
int fn_803315F8(void) { return 0; } /* VIGetVSyncTimingTest */

/* Wii burn-in protection dims the screen after inactivity. A PC window has no use for it. */
void fn_8033161C(int enable) { (void)enable; }          /* VIEnableDimming */
void fn_80331670(int minutes) { (void)minutes; }        /* VISetTimeToDimming */

/* The SI hardware polls controllers at a set rate. Aurora's PAD reads the current state on demand. */
void SISetSamplingRate(unsigned int rate) { (void)rate; }

/* VIWaitForRetrace sleeps until the next frame boundary. The wait runs in the bridge and lets the other
 * game threads run meanwhile; an alarm that came due then runs here, as the SDK runs it from the retrace. */
void (*fe10_aurora_vi_wait(void))(void);
void fe10_os_host_wait_begin(void);
void fe10_os_host_wait_end(void);
void fe10_os_safe_point(void);
unsigned int fn_80331194(void); /* VIGetRetraceCount */

typedef void (*VIRetraceCallback)(unsigned int retrace_count);
static VIRetraceCallback post_retrace;
static unsigned int retraces_seen;

/* VISetPostRetraceCallback. The console calls it from the VI interrupt at every retrace; the THP player
 * advances its film there (fn_80236E18). */
VIRetraceCallback fn_8032F774(VIRetraceCallback callback)
{
    const VIRetraceCallback previous = post_retrace;
    if (!post_retrace && callback) retraces_seen = fn_80331194();
    post_retrace = callback;
    return previous;
}

/* There is no VI interrupt here: the retraces that went by since the last wait are delivered when the game
 * next waits, one call per retrace and in order, as the interrupt would have made them. */
static void run_retrace_callbacks(void)
{
    const unsigned int now = fn_80331194();
    while (post_retrace && retraces_seen != now) {
        ++retraces_seen;
        post_retrace(retraces_seen);
    }
    retraces_seen = now;
}

/* The end of the wait is also a point where the console would have taken the audio interrupts of the frame
 * (windows_audio.c). */
void fn_80330018(void)
{
    fe10_os_host_wait_begin();
    void (*handler)(void) = fe10_aurora_vi_wait();
    fe10_os_host_wait_end();
    fe10_os_safe_point();
    run_retrace_callbacks();
    if (handler) handler();
}

/* The console's Power and Reset buttons call back into the game. A PC has neither: the window's close
 * button is the platform's own way out. Both return the previous callback, which is none. */
void *fn_80320E24(void *callback) { (void)callback; return 0; }  /* OSSetPowerCallback */
void *fn_80320D68(void *callback) { (void)callback; return 0; }  /* OSSetResetCallback */

/* KPADiUpdateSensorHeight(chan) is internal to the SDK's KPAD and Aurora does not have it. It refines the
 * estimated height of the sensor bar for pointer aiming from the Wii remote. Nothing in the port uses
 * that estimate yet, so it does nothing until pointer input is checked. */
void fn_8030AAF4(int chan) { (void)chan; }

#ifdef FE10_AURORA_GAME_ENTRY
int __real_main(void);

int __wrap_main(void)
{
    int status = __real_main();
    fe10_aurora_stop();
    return status;
}
#endif
