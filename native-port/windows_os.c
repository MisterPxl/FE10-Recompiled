#include "os_clock.h"

#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdint.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* The OS global the SDK keeps at 0x800000F8. The game reads the constant through os_clock.h, and the one
 * reference left as a symbol (the save worker's waiter) finds the same value here. */
uint32_t __OSBusClock = FE10_WII_BUS_CLOCK_HZ;
/* The same global under the name the SDK headers give it (OSHardware.h, OS_BUS_CLOCK_SPEED): the compiled AX
 * sizes its DSP cycle budget from it (AXVPB.c, __AXMaxDspCycles). */
uint32_t OS_BUS_CLOCK_SPEED = FE10_WII_BUS_CLOCK_HZ;

_Noreturn void OSPanic(const char *file, int line, const char *format, ...);

/* The OS heaps of OSAlloc. FE10 creates none (OSInitAlloc and OSCreateHeap are dead-stripped from the DOL),
 * so the current heap stays -1. The only native reference is AXFX's default allocator (AXFXHooks.c), which
 * nw4r replaces with its own hooks around every effect it starts. Reaching it would be a fault on the
 * console too: it stops the program here. */
volatile int32_t __OSCurrHeap = -1;

void *OSAllocFromHeap(int32_t heap, uint32_t size)
{
    OSPanic(__FILE__, __LINE__, "OSAllocFromHeap(%d, 0x%X): FE10 creates no OS heap", (int)heap, (unsigned)size);
}

void OSFreeToHeap(int32_t heap, void *block)
{
    OSPanic(__FILE__, __LINE__, "OSFreeToHeap(%d, %p): FE10 creates no OS heap", (int)heap, block);
}

void OSReport(const char *format, ...)
{
    va_list args;
    va_start(args, format);
    vfprintf(stderr, format, args);
    va_end(args);
    fflush(stderr);
}

_Noreturn void OSPanic(const char *file, int line, const char *format, ...)
{
    fprintf(stderr, "%s:%d: ", file, line);
    va_list args;
    va_start(args, format);
    vfprintf(stderr, format, args);
    va_end(args);
    fputc('\n', stderr);
    fflush(stderr);
    abort();
}

/* Data cache operations keep the CPU and the console's memory coherent for DMA.
 * The PC has one coherent memory, so flush and invalidate have nothing to do.
 * Callers pass host pointers (no caller of DCZeroRange passes a Wii address). */
void DCFlushRange(void *start, uint32_t size)
{
    (void)start;
    (void)size;
}

void DCInvalidateRange(void *start, uint32_t size)
{
    (void)start;
    (void)size;
}

/* The console zeroes whole 32-byte cache lines covering the range. The exact
 * range is zeroed here, which matches when start and size are line-aligned (the
 * game's callers round the size to 0x20) and never touches a neighbour. */
void DCZeroRange(void *start, uint32_t size)
{
    if (start && size)
        memset(start, 0, size);
}

/* fn_802FB1C4 asks the drive whether a disc can be read and reports it to a callback. The disc is a
 * file on the host that Aurora mounted at the first VI call, so the answer is always yes. The game's
 * error thread (fn_80022CCC) waits for the callback, which sets the flag it spins on. */
void fn_802FB1C4(void *block, void (*callback)(int result, void *block))
{
    if (callback)
        callback(1, block);
}

/* fn_80325918 is SCGetLanguage, the console's language setting. The host has no system configuration
 * file yet, so the game starts in English (SC_LANG_ENGLISH is 1), the language of RFEE01. The result
 * fills eax: the callers declare it as int or as u8. */
int fn_80325918(void)
{
    return 1;
}

/* The audio SDK's cache operations before a DMA: nothing to do in one coherent memory (see DCFlushRange). */
void DCFlushRangeNoSync(const void *start, uint32_t size) { (void)start; (void)size; }
void DCStoreRange(const void *start, uint32_t size) { (void)start; (void)size; }
void DCStoreRangeNoSync(const void *start, uint32_t size) { (void)start; (void)size; }

/* Each SDK library registers its build string. The console keeps them for a debugger; FE10_TRACE_AUDIO
 * prints them. (AIInit and AXInit, fn_802BCE78 and fn_802BDC48, are now the SDK's: windows_audio.c and
 * lib/ogws/src/revolution/AX/AX.c.) */
void OSRegisterVersion(const char *version)
{
    if (getenv("FE10_TRACE_AUDIO"))
        fprintf(stderr, "%s\n", version);
}

/* __register_global_object chains a static object, its destructor and a registration record so the
 * runtime can destroy it at exit. The native program ends without running them, so nothing is recorded. */
void __register_global_object(void *object, void *destructor, void *registration)
{
    (void)object;
    (void)destructor;
    (void)registration;
}

int64_t OSGetTime(void)
{
    LARGE_INTEGER counter, frequency;
    if (!QueryPerformanceFrequency(&frequency) || !QueryPerformanceCounter(&counter))
        OSPanic(__FILE__, __LINE__, "Windows performance counter unavailable");

    return (int64_t)((__int128)counter.QuadPart * FE10_WII_TIMEBASE_HZ / frequency.QuadPart);
}

uint32_t OSGetTick(void)
{
    return (uint32_t)OSGetTime();
}
