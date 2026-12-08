#ifndef FE10_AX_MIXER_DOLPHIN_OS_H
#define FE10_AX_MIXER_DOLPHIN_OS_H
/* The part of the SDK's OS that the reused Recharged files call, with Aurora's signatures. The port defines these
 * functions in native-port/windows_arenas.c (arena bounds) and native-port/windows_native_memory.c (the rest). */
#include <dolphin/types.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef struct OSBootInfo {
    u8 diskId[0x20];
    u32 magic;
    u32 version;
    u32 memorySize;
    u32 consoleType;
    void* arenaLo;
    void* arenaHi;
    void* FSTLocation;
    u32 FSTMaxLength;
} OSBootInfo;

void* OSGetArenaLo(void);
void* OSGetArenaHi(void);
u32 OSGetPhysicalMemSize(void);
void* OSPhysicalToCached(u32 paddr);
u32 OSCachedToPhysical(void* caddr);

#ifdef __cplusplus
}
#endif
#endif
