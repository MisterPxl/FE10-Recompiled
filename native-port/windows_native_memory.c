/* The console's physical address space, as the audio SDK and the DSP of the port see it (windows_native_memory.h).
 *
 * - The SDK's address conversions: OSCachedToPhysical and OSPhysicalToCached (with Aurora's signatures, for
 *   native-port/ax_mixer), fe10_os_cached_to_physical and fe10_os_physical_to_cached (behind lib/ogws OSAddress.h
 *   under TARGET_PC), and OSGetPhysicalMemSize.
 * - OSNativeMemory (native-port/ax_mixer/include/dolphin/os/OSNativeMemory.h, from previouslevelgames/recharged,
 *   CC0): static reservations, device pins, the address-map generation and linear range resolution. The behaviour
 *   follows Recharged's Aurora patches 0019 and 0106, read as documentation, with one difference: a static
 *   reservation is not carved from the top of the MEM1 arena (the game's arena window is set up before the audio
 *   SDK starts, windows_arenas.c) but placed after MEM2, from physical 0x10000000 + MEM2's size up, 32-byte aligned.
 *   An error that Recharged throws stops the program here (OSPanic): these functions are called from C.
 * - The DSP's static zones: OSNativeMemory reservations that also carry the DSP's view of their fields
 *   (fe10_dsp_encoding), registered by the module that owns each buffer.
 *
 * Reads (conversions, lookups) take no lock: a region is complete before the count that publishes it grows, and
 * the count never shrinks. Registration and release take the lock. */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>

#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "memory_ranges.h"
#include "windows_arenas.h"
#include "windows_native_memory.h"

_Noreturn void OSPanic(const char *file, int line, const char *format, ...);
#define PANIC(...) OSPanic(__FILE__, __LINE__, __VA_ARGS__)

static int trace_memory(void)
{
    static int enabled = -1;
    if (enabled < 0) enabled = getenv("FE10_TRACE_AUDIO") != NULL;
    return enabled;
}

/* OSNativeMemory.h, with the integer names of windows.h (BOOL is int there too). */
typedef struct OSNativeStaticMemoryOwner {
    const char *module_identity;
    const char *resource_identity;
    const void *address;
    uint32_t bytes;
    BOOL writable;
    void *context;
    BOOL (*retain)(void *context);
    void (*release)(void *context);
} OSNativeStaticMemoryOwner;
typedef struct OSNativeStaticMemory {
    uint64_t identity;
    uint32_t physical_address;
    uint32_t bytes;
} OSNativeStaticMemory;

enum {
    MEM1_WORD = 0x80000000u,
    MEM2_WORD = 0x90000000u,
    MEM2_PHYSICAL = 0x10000000u,
    STATIC_ALIGNMENT = 32,
    MAX_REGIONS = 32,
    IDENTITY_TEXT = 48,
};

typedef struct static_region {
    char module[IDENTITY_TEXT];
    char resource[IDENTITY_TEXT];
    uintptr_t address;
    uint32_t bytes, reserved, physical;
    uint64_t identity;
    volatile LONG pins;
    volatile LONG active;
    BOOL writable;
    void *context;
    void (*release)(void *context);
    fe10_dsp_encoding encoding;
} static_region;

static static_region regions[MAX_REGIONS];
static volatile LONG region_count;
static int dsp_regions[MAX_REGIONS];
static volatile LONG dsp_count;
static uint32_t next_physical;
static uint64_t next_identity;
static volatile LONG64 generation = 1;
static SRWLOCK registration = SRWLOCK_INIT;

/* ---- the banks: the game's arena window ---- */

static uint32_t mem1_size(void) { return OSGetMEM1ArenaHi() - MEM1_WORD; }
static uint32_t mem2_size(void) { return OSGetMEM2ArenaHi() - MEM2_WORD; }
static uintptr_t mem1_start(void) { mem1_size(); return (uintptr_t)fe10_native_archive_decode(MEM1_WORD); }
static uintptr_t mem2_start(void) { mem2_size(); return (uintptr_t)fe10_native_archive_decode(MEM2_WORD); }

uint32_t OSGetPhysicalMemSize(void) { return mem1_size(); }

static int overlaps(uintptr_t a, uint64_t a_bytes, uintptr_t b, uint64_t b_bytes)
{
    return a < b + b_bytes && b < a + a_bytes;
}

/* ---- lookups ---- */

static static_region *region_holding(uintptr_t address)
{
    LONG count = region_count;
    for (LONG i = 0; i < count; ++i) {
        static_region *region = &regions[i];
        if (region->active && address >= region->address && address - region->address < region->bytes) return region;
    }
    return NULL;
}

static static_region *region_reserving(uint32_t physical)
{
    LONG count = region_count;
    for (LONG i = 0; i < count; ++i) {
        static_region *region = &regions[i];
        if (physical >= region->physical && physical - region->physical < region->reserved) return region;
    }
    return NULL;
}

/* The physical address of [address, address + bytes). A region's own extent bounds it; a bank's address may be its
 * end, as in Recharged (a zero-byte conversion of an end pointer), unless it starts the other bank: MEM2 follows
 * MEM1 in the window. */
static uint32_t resolve_pointer(const void *pointer, uint32_t bytes, int writing, static_region **holder)
{
    uintptr_t address = (uintptr_t)pointer;
    if (!pointer) PANIC("null pointer has no physical address");
    static_region *region = region_holding(address);
    if (region) {
        uint32_t offset = (uint32_t)(address - region->address);
        if (bytes > region->bytes - offset)
            PANIC("%u bytes at %p cross the end of DSP zone %s", bytes, pointer, region->resource);
        if (writing && !region->writable) PANIC("device write to read-only DSP zone %s", region->resource);
        if (holder) *holder = region;
        return region->physical + offset;
    }
    if (holder) *holder = NULL;
    uintptr_t mem1 = mem1_start(), mem2 = mem2_start();
    int in_mem1 = address >= mem1 && address - mem1 < mem1_size();
    int in_mem2 = address >= mem2 && address - mem2 < mem2_size();
    if (!in_mem1 && !in_mem2) {
        in_mem2 = address == mem2 + mem2_size();
        in_mem1 = !in_mem2 && address == mem1 + mem1_size();
    }
    if (in_mem1) {
        if (bytes > mem1_size() - (address - mem1)) PANIC("%u bytes at %p cross the end of MEM1", bytes, pointer);
        return (uint32_t)(address - mem1);
    }
    if (in_mem2) {
        if (bytes > mem2_size() - (address - mem2)) PANIC("%u bytes at %p cross the end of MEM2", bytes, pointer);
        return MEM2_PHYSICAL + (uint32_t)(address - mem2);
    }
    PANIC("host address %p is in neither MEM1, MEM2 nor a registered DSP zone", pointer);
}

static int try_resolve_physical(uint32_t physical, void **pointer)
{
    static_region *region = region_reserving(physical);
    if (region) {
        uint32_t offset = physical - region->physical;
        if (!region->active || offset >= region->bytes) return 0;
        *pointer = (void *)(region->address + offset);
        return 1;
    }
    if (physical <= mem1_size()) {
        *pointer = (void *)(mem1_start() + physical);
        return 1;
    }
    if (physical >= MEM2_PHYSICAL && physical - MEM2_PHYSICAL <= mem2_size()) {
        *pointer = (void *)(mem2_start() + (physical - MEM2_PHYSICAL));
        return 1;
    }
    return 0;
}

uint32_t fe10_os_cached_to_physical(const void *address) { return resolve_pointer(address, 0, 0, NULL); }

void *fe10_os_physical_to_cached(uint32_t physical)
{
    void *pointer;
    if (!try_resolve_physical(physical, &pointer))
        PANIC("physical address 0x%08X is in neither MEM1, MEM2 nor a live DSP zone", physical);
    return pointer;
}

uint32_t OSCachedToPhysical(void *address) { return fe10_os_cached_to_physical(address); }
void *OSPhysicalToCached(uint32_t physical) { return fe10_os_physical_to_cached(physical); }

/* ---- OSNativeMemory ---- */

static void copy_identity(char *to, const char *from, const char *what)
{
    size_t length = strlen(from);
    if (!length || length >= IDENTITY_TEXT) PANIC("static memory %s identity \"%s\" is empty or too long", what, from);
    memcpy(to, from, length + 1);
}

/* Holds the registration lock. A new reservation follows the last one, after MEM2. */
static static_region *register_locked(const OSNativeStaticMemoryOwner *owner, fe10_dsp_encoding encoding)
{
    uintptr_t address = (uintptr_t)owner->address;
    if (overlaps(address, owner->bytes, mem1_start(), mem1_size()) ||
        overlaps(address, owner->bytes, mem2_start(), mem2_size()))
        PANIC("static memory %s lies in MEM1 or MEM2, which already have their physical addresses",
              owner->resource_identity);
    static_region *reuse = NULL;
    LONG count = region_count;
    for (LONG i = 0; i < count; ++i) {
        static_region *old = &regions[i];
        if (!strcmp(old->module, owner->module_identity) && !strcmp(old->resource, owner->resource_identity)) {
            if (old->active || old->bytes != owner->bytes || old->writable != owner->writable)
                PANIC("static memory %s is active or changed its extent", owner->resource_identity);
            reuse = old;
        } else if (old->active && overlaps(address, owner->bytes, old->address, old->bytes)) {
            PANIC("static memory %s overlaps %s", owner->resource_identity, old->resource);
        }
    }
    static_region *region = reuse;
    if (!region) {
        if (count == MAX_REGIONS) PANIC("more than %d static memory regions", MAX_REGIONS);
        if (!next_physical) next_physical = MEM2_PHYSICAL + mem2_size();
        uint32_t reserved = (owner->bytes + STATIC_ALIGNMENT - 1) & ~(uint32_t)(STATIC_ALIGNMENT - 1);
        if (reserved < owner->bytes || reserved > UINT32_MAX - next_physical)
            PANIC("static memory %s does not fit in the physical space", owner->resource_identity);
        region = &regions[count];
        copy_identity(region->module, owner->module_identity, "module");
        copy_identity(region->resource, owner->resource_identity, "resource");
        region->physical = next_physical;
        region->reserved = reserved;
        next_physical += reserved;
    }
    region->address = address;
    region->bytes = owner->bytes;
    region->writable = owner->writable;
    region->context = owner->context;
    region->release = owner->release;
    region->encoding = encoding;
    region->identity = ++next_identity;
    region->pins = 0;
    region->active = 1;
    if (!reuse) InterlockedExchange(&region_count, count + 1);
    InterlockedIncrement64(&generation);
    return region;
}

static static_region *register_static(const OSNativeStaticMemoryOwner *owner, fe10_dsp_encoding encoding)
{
    if (!owner || !owner->module_identity || !owner->resource_identity || !owner->address || !owner->bytes ||
        !owner->context || !owner->retain || !owner->release || (owner->writable != FALSE && owner->writable != TRUE))
        PANIC("static memory registration without its owner, identity and extent");
    if (owner->bytes > UINTPTR_MAX - (uintptr_t)owner->address) PANIC("static memory backing wraps");
    if (!owner->retain(owner->context)) PANIC("static memory owner %s could not be retained", owner->resource_identity);
    AcquireSRWLockExclusive(&registration);
    static_region *region = register_locked(owner, encoding);
    ReleaseSRWLockExclusive(&registration);
    return region;
}

OSNativeStaticMemory OSNativeRegisterStaticMemory(const OSNativeStaticMemoryOwner *owner)
{
    static_region *region = register_static(owner, FE10_DSP_RAW_BYTES);
    return (OSNativeStaticMemory){region->identity, region->physical, region->bytes};
}

void OSNativeReleaseStaticMemory(OSNativeStaticMemory memory)
{
    AcquireSRWLockExclusive(&registration);
    static_region *region = region_reserving(memory.physical_address);
    if (!region || region->physical != memory.physical_address || !region->active ||
        region->identity != memory.identity || region->bytes != memory.bytes)
        PANIC("static memory handle at physical 0x%08X is stale", memory.physical_address);
    if (region->pins) PANIC("static memory %s still has device pins", region->resource);
    void (*release)(void *) = region->release;
    void *context = region->context;
    region->active = 0;
    region->context = NULL;
    region->release = NULL;
    InterlockedIncrement64(&generation);
    ReleaseSRWLockExclusive(&registration);
    release(context);
}

uint64_t OSNativePinAddress(const void *address, uint32_t bytes, BOOL writable, uint32_t *physical)
{
    if (!bytes || !physical || (writable != FALSE && writable != TRUE))
        PANIC("device pin without a positive extent, direction or output");
    static_region *region;
    *physical = resolve_pointer(address, bytes, writable, &region);
    if (!region) return 0;
    InterlockedIncrement(&region->pins);
    return region->identity;
}

void OSNativeUnpinAddress(uint64_t identity)
{
    LONG count = region_count;
    for (LONG i = 0; i < count; ++i) {
        static_region *region = &regions[i];
        if (region->active && region->identity == identity && region->pins > 0) {
            InterlockedDecrement(&region->pins);
            return;
        }
    }
    PANIC("static memory pin %llu is stale or already released", (unsigned long long)identity);
}

uint64_t OSNativeAddressGeneration(void) { return (uint64_t)generation; }

void *OSNativeResolvePhysicalRange(uint32_t physical, uint32_t bytes)
{
    if (!bytes || bytes - 1 > UINT32_MAX - physical) return NULL;
    uint32_t last = physical + (bytes - 1);
    static_region *first = region_reserving(physical);
    void *begin, *end;
    if (first) {
        if (!first->active || (uint64_t)last - first->physical >= first->bytes) return NULL;
        return (void *)(first->address + (physical - first->physical));
    }
    LONG count = region_count;
    for (LONG i = 0; i < count; ++i)
        if (regions[i].physical > physical && regions[i].physical <= last) return NULL;
    if (!try_resolve_physical(physical, &begin) || !try_resolve_physical(last, &end)) return NULL;
    return (unsigned char *)end == (unsigned char *)begin + (last - physical) ? begin : NULL;
}

/* ---- the DSP's static zones ---- */

static BOOL retain_global(void *context) { (void)context; return TRUE; }
static void release_global(void *context) { (void)context; }
static char global_owner;

uint32_t fe10_dsp_register_static(const char *name, const void *address, uint32_t bytes, int writable,
                                  fe10_dsp_encoding encoding)
{
    if (encoding < FE10_DSP_RAW_BYTES || encoding > FE10_DSP_AX_STUDIO) PANIC("DSP zone %s: unknown encoding", name);
    LONG count = dsp_count;
    for (LONG i = 0; i < count; ++i) {
        const static_region *region = &regions[dsp_regions[i]];
        if (region->active && !strcmp(region->resource, name) && region->address == (uintptr_t)address &&
            region->bytes == bytes && region->encoding == encoding)
            return region->physical;
    }
    /* Host globals of the program: nothing to retain or release. */
    const OSNativeStaticMemoryOwner owner = {
        "fe10", name, address, bytes, writable ? TRUE : FALSE, &global_owner, retain_global, release_global,
    };
    static_region *region = register_static(&owner, encoding);
    AcquireSRWLockExclusive(&registration);
    int index = (int)(region - regions);
    count = dsp_count;
    int known = 0;
    for (LONG i = 0; i < count; ++i) known |= dsp_regions[i] == index;
    if (!known) {
        dsp_regions[count] = index;
        InterlockedExchange(&dsp_count, count + 1);
    }
    ReleaseSRWLockExclusive(&registration);
    if (trace_memory()) {
        fprintf(stderr, "AUDIO DSP zone %s: %u bytes at %p, physical 0x%08X, encoding %d\n", name, bytes, address,
                region->physical, (int)encoding);
        fflush(stderr);
    }
    return region->physical;
}

int fe10_dsp_static_count(void) { return (int)dsp_count; }

fe10_dsp_zone fe10_dsp_static_at(int index)
{
    if (index < 0 || index >= dsp_count) PANIC("DSP zone %d of %d", index, (int)dsp_count);
    const static_region *region = &regions[dsp_regions[index]];
    return (fe10_dsp_zone){region->resource, (const void *)region->address, region->bytes, region->physical,
                           region->writable, region->encoding};
}
