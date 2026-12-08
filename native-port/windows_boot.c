#include <stdbool.h>
#include <stddef.h>
#include <string.h>

_Noreturn void OSPanic(const char *file, int line, const char *format, ...);

/* The native startup profile is available synchronously. */
static const struct {
    unsigned char aspect_ratio;
    unsigned char eurgb_60hz;
    unsigned char progressive;
} display_config = {0, 0, 0};

unsigned int SCCheckStatus(void)
{
    enum { SC_STATUS_OK = 0 };
    return SC_STATUS_OK;
}

/* nw4r's InitSoundSystem calls SCInit, waits on SCCheckStatus, then reads the sound mode. The host has no
 * system configuration: the profile is ready at once and the sound mode is stereo (SC_SND_STEREO, the
 * console's default setting; nw4r also falls back to stereo for an unknown value). */
void SCInit(void) {}
unsigned char SCGetSoundMode(void)
{
    enum { SC_SND_STEREO = 1 };
    return SC_SND_STEREO;
}
unsigned char fn_80325A2C(void) { return SCGetSoundMode(); }

unsigned char fn_803257F0(void) { return display_config.aspect_ratio; }
unsigned char fn_803258B8(void) { return display_config.eurgb_60hz; }
unsigned char fn_80325984(void) { return display_config.progressive; }

enum { LC_LINE_BYTES = 32, LC_LINES_PER_TRANSFER = 128 };
static const unsigned int lc_base = 0xE0000000;
static _Alignas(LC_LINE_BYTES) unsigned char locked_cache[16 * 1024];
static bool locked_cache_enabled;

void LCEnable(void)
{
    locked_cache_enabled = true;
}

void fn_80318A80(void)
{
    LCEnable();
}

static size_t transfer_size(unsigned int blocks)
{
    if (blocks > LC_LINES_PER_TRANSFER)
        OSPanic(__FILE__, __LINE__, "Invalid locked-cache block count: %u", blocks);
    return (blocks ? blocks : LC_LINES_PER_TRANSFER) * LC_LINE_BYTES;
}

static void *cache_range(unsigned int address, size_t size)
{
    unsigned int offset = address - lc_base;
    if (!locked_cache_enabled || offset % LC_LINE_BYTES || offset > sizeof locked_cache - size)
        OSPanic(__FILE__, __LINE__, "Invalid locked-cache range at 0x%08x", address);
    return locked_cache + offset;
}

/* LCLoadBlocks and LCStoreBlocks receive Wii cache addresses from the game. */
void fn_80318AE0(unsigned int destination, const void *source, unsigned int blocks)
{
    size_t size = transfer_size(blocks);
    memcpy(cache_range(destination, size), source, size);
}

void fn_80318B04(void *destination, unsigned int source, unsigned int blocks)
{
    size_t size = transfer_size(blocks);
    memcpy(destination, cache_range(source, size), size);
}

void fn_80318BC8(int limit)
{
    /* Transfers are complete before load or store returns. */
    (void)limit;
}
