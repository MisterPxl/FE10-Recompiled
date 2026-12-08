#ifndef FE10_WINDOWS_NATIVE_MEMORY_H
#define FE10_WINDOWS_NATIVE_MEMORY_H

#ifdef __cplusplus
extern "C" {
#endif

/* The console's physical address space for the DSP and the SDK's address conversions:
 * - MEM1 at physical 0 and MEM2 at 0x10000000 are the game's arena window (windows_arenas.c, memory_ranges.c),
 *   with the same offsets as the archive words 0x80000000 and 0x90000000 (fe10_native_archive_encode);
 * - beyond MEM2, the DSP's static zones: host globals of the audio SDK (parameter blocks, command lists, output and
 *   auxiliary buffers...) that each module registers itself, with the byte order the DSP sees them in.
 * An address in none of these stops the program (OSPanic). */

/* How the DSP's big-endian bus sees a zone's native fields (dsp_memory.h of native-port/ax_mixer). */
typedef enum fe10_dsp_encoding {
    FE10_DSP_RAW_BYTES = 0,
    FE10_DSP_NATIVE_U16 = 1,
    FE10_DSP_NATIVE_U32 = 2,
    FE10_DSP_AX_PARAMETER_BLOCKS = 3, /* 320-byte AXPB records */
    FE10_DSP_AX_STUDIO = 4,           /* the 120-byte packed AXSTUDIO */
} fe10_dsp_encoding;

typedef struct fe10_dsp_zone {
    const char *name;
    const void *address;
    __UINT32_TYPE__ bytes;
    __UINT32_TYPE__ physical;
    int writable;
    fe10_dsp_encoding encoding;
} fe10_dsp_zone;

/* Registers a host global the DSP reads or writes and returns its physical address. Registering the same name,
 * address and size again returns the same address. */
__UINT32_TYPE__ fe10_dsp_register_static(const char *name, const void *address, __UINT32_TYPE__ bytes, int writable,
                                         fe10_dsp_encoding encoding);
/* The registered zones, in registration order; the count only grows. */
int fe10_dsp_static_count(void);
fe10_dsp_zone fe10_dsp_static_at(int index);

/* The conversions behind the SDK's OSCachedToPhysical and OSPhysicalToCached (lib/ogws OSAddress.h under
 * TARGET_PC, and the Aurora-shaped functions of the same names for native-port/ax_mixer). */
__UINT32_TYPE__ fe10_os_cached_to_physical(const void *address);
void *fe10_os_physical_to_cached(__UINT32_TYPE__ physical);

#ifdef __cplusplus
}
#endif

#endif
