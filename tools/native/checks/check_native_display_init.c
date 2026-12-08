/* Windows probe for the compiled DisplayInit, DEMO initializer and render-mode selection. */
#include "memory_ranges.h"
#include "os_clock.h"
#include "windows_arenas.h"

#include <dolphin/card.h>
#include <dolphin/dvd.h>
#include <dolphin/gx/GXFrameBuffer.h>
#include <dolphin/vi.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

bool fe10_aurora_start(const char *disc, bool headless);
void fe10_aurora_stop(void);
void fn_8008BDDC(void);
void fn_8008BDCC(void);
u32 fn_80304BA8(float scale);
void fn_803310B0(void *framebuffer);
void fn_80330F9C(void);
void fn_80330018(void);
u32 fn_80331194(void);
void fn_80317974(void *storage);
void fn_80317BD4(void *storage, int64_t ticks, void (*handler)(void));
int64_t OSGetTime(void);

volatile u32 lbl_804CB5F4;
GXRenderModeObj *lbl_804CB5F8, *lbl_804CB5FC, *lbl_804CBF28;
GXRenderModeObj lbl_8041F030, lbl_803A03F8, lbl_803A0434, lbl_803A0470, lbl_803A04AC;
u32 lbl_804CBF20, lbl_804CBF2C, lbl_804CBF3C, lbl_804CBF40;
void *lbl_804CBF24, *lbl_804CBF30, *lbl_804CBF34, *lbl_804CBF38;
unsigned char lbl_8041F070[16], lbl_8041F080[16], lbl_803E4EC8[48];
extern const char lbl_803726A8[];
void *lbl_803CD868[16];
void *lbl_804CB5A0, *lbl_804CB5A4, *lbl_804CB5A8, *lbl_804CB5AC, *lbl_804CB5B0;
s8 lbl_804CAA9C;

static void require(bool condition, const char *description)
{
    if (!condition) {
        fprintf(stderr, "FAIL: %s\n", description);
        fe10_aurora_stop();
        exit(1);
    }
}

static void check_memory(void)
{
    const u32 first = fe10_native_archive_encode(lbl_804CBF30);
    const u32 second = fe10_native_archive_encode(lbl_804CBF34);
    require(lbl_804CBF2C == 608 * 448 * 2 && first == lbl_804CBF20 + 0x80000
            && second == first + lbl_804CBF2C && OSGetMEM1ArenaLo() == second + lbl_804CBF2C,
            "MEM1 contains the aligned FIFO and two framebuffers");
    require(lbl_804CB5A0 == OSGetArenaLo() && lbl_804CB5A4 == OSGetArenaHi()
            && lbl_804CB5A8 == lbl_804CB5A0 && lbl_803CD868[0] == lbl_804CB5A8
            && lbl_804CB5B0 == lbl_803CD868[0] && lbl_804CAA9C == 0,
            "the compiled game registered its MEM1 heap");
    u32 heap_magic;
    memcpy(&heap_magic, lbl_804CB5A8, sizeof heap_magic);
    require(heap_magic == 0x48454150 && strncmp((char *)lbl_804CB5A8 + 4, lbl_803726A8 + 0x62, 11) == 0,
            "MEM1 heap metadata was written by the game");
    require(OSGetMEM2ArenaLo() == OSGetMEM2ArenaHi() && fe10_native_archive_is_mem2(lbl_804CBF40),
            "DEMO consumed MEM2 and published the child heap");
    require(MEMAllocFromAllocator(lbl_8041F080, 0x780000) > lbl_804CBF40 + 0x77FFFF,
            "the parent allocator skips the entire reserved child region");
    unsigned char allocator[16];
    MEMInitAllocatorForExpHeap(allocator, fe10_native_archive_decode(lbl_804CBF40), 32);
    u32 child = MEMAllocFromAllocator(allocator, 32);
    require(child > lbl_804CBF40 && child % 32 == 0 && child < lbl_804CBF40 + 0x780000,
            "the MEM2 child allocator returns aligned writable storage");
    unsigned char *storage = fe10_native_archive_decode(child);
    memset(storage, 0xA5, 32);
    require(storage[31] == 0xA5, "the MEM2 allocation can be written");
    puts("MEM1 FIFO, XFB and 5 MiB game heap initialized; MEM2 child heap reserved and writable");
}

static void check_video(void)
{
    require(lbl_804CBF24 != NULL, "Aurora GXInit returned a FIFO");
    require(fn_80304BA8(1.0f) == 448 && fn_80304BA8(1.125f) == 505,
            "GX computed the native and scaled copy heights");
    require(VIGetCurrentFrameBuffer() == lbl_804CBF30 && VIGetNextFrameBuffer() == lbl_804CBF30
            && lbl_804CBF38 == lbl_804CBF34, "DEMO selected the first VI framebuffer");
    require(fn_80331194() > 0 && lbl_804CB5F4 == 0x10030, "DisplayInit completed NTSC setup");

    fn_803310B0(lbl_804CBF34);
    require(VIGetNextFrameBuffer() == lbl_804CBF30 && VIGetCurrentFrameBuffer() == lbl_804CBF30,
            "a VI request remains pending until flush");
    fn_80330F9C();
    require(VIGetNextFrameBuffer() == lbl_804CBF34, "VIFlush published the next framebuffer");
    const u32 retrace = fn_80331194();
    const int64_t start = OSGetTime();
    fn_80330018();
    fn_80330018();
    require(fn_80331194() - retrace >= 2 && OSGetTime() - start >= FE10_WII_TIMEBASE_HZ / 70,
            "two waits service successive retraces and advance the host clock");
    require(VIGetCurrentFrameBuffer() == lbl_804CBF34, "retrace latched the flushed framebuffer");
    puts("GX copy heights: 448 and 505 lines; VI framebuffer flush and timed retraces verified");

    lbl_804CB5F4 |= 0x1000000;
    fn_80317974(lbl_803E4EC8);
    fn_80317BD4(lbl_803E4EC8, FE10_WII_TIMEBASE_HZ / 1000, fn_8008BDCC);
    fn_80330018();
    fn_80330018();
    require((lbl_804CB5F4 & 0x1000000) == 0, "VI serviced the one-shot alarm");
    lbl_804CB5F4 |= 0x1000000;
    fn_80330018();
    require(lbl_804CB5F4 & 0x1000000, "the alarm fired only once");
}

int main(int argc, char **argv)
{
    require(argc == 2, "usage: check_display_init DISC");

    require(fe10_aurora_start(argv[1], true), "mount local disc through Aurora");
    const DVDDiskID *id = DVDGetCurrentDiskID();
    require(memcmp(id->gameName, "RFEE", 4) == 0 && memcmp(id->company, "01", 2) == 0,
            "disc is RFEE01");
    DVDFileInfo file = {0};
    unsigned char _Alignas(32) data[32];
    require(DVDOpen("/opening.bnr", &file), "Aurora DVDOpen /opening.bnr");
    require(DVDReadPrio(&file, data, sizeof data, 0, 2) == sizeof data, "Aurora DVDReadPrio read 32 bytes");
    require(DVDClose(&file), "Aurora DVDClose");
    printf("DVD: RFEE01 rev %u mounted and read through Aurora\n", (unsigned int)id->gameVersion);

    fn_8008BDDC();
    require(CARDProbe(0), "Aurora CARD slot A was initialized");
    require(lbl_804CBF28 == &lbl_8041F030 && lbl_804CBF28->fbWidth == 608
            && lbl_804CBF28->xfbHeight == 448, "compiled DEMO render-mode copy");
    check_memory();
    check_video();
    puts("DisplayInit returned without function fixtures");
    fe10_aurora_stop();
    return 0;
}
