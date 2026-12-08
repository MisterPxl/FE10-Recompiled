/* TPL texture palettes on Windows.
 *
 * A .tpl file is read from the disc into a buffer and bound in place by TPLBind: on the console the
 * function adds the address of the buffer to the 32-bit offsets of the file, which become the pointers
 * of TPLPalette, TPLDescriptor, TPLHeader and TPLClutHeader (revolution/tpl.h). On the host those pointers
 * are 64-bit, so the structures are wider than the file:
 *
 *                       Wii (file)   host
 *   TPLPalette            0x0C       0x10   descriptorArray at 0x08 in both
 *   TPLDescriptor         0x08       0x10   CLUTHeader at 0x04 / 0x08
 *   TPLHeader             0x24       0x28   data at 0x08 in both, the fields after it move by 4
 *   TPLClutHeader         0x0C       0x10   data at 0x08 in both
 *
 * and the numbers of the file are big-endian. TPLBind therefore reads the file and builds host-endian
 * structures of the host layout: the descriptors and headers in a block of its own, the palette header
 * in place at the start of the buffer, where the caller keeps its pointer. The texels and the colour
 * tables stay in the buffer as they are: Aurora reads them in the console's byte order.
 *
 * The 874 .tpl files of the disc all have their descriptor table at 0x0C, right after the palette header,
 * so the 16-byte host header overwrites the first four bytes of that table; they are read before. No file
 * sets the `unpacked` flag of a header.
 *
 * On the console a second TPLBind of the same buffer would add the base address to descriptorArray
 * again. Here the buffer is remembered with the header written in place, so the same buffer comes back
 * unchanged and a new file read into the same buffer is converted again. The block of a buffer is freed
 * when that buffer is converted again, not when the game frees the buffer, which this file cannot see.
 */
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

_Noreturn void OSPanic(const char *file, int line, const char *format, ...);

#define TPL_MAGIC 0x0020AF30u

/* The SDK's revolution/tpl.h, compiled for the host: the GX enumerations are 32-bit integers. */
typedef struct TPLHeader {
    uint16_t height;
    uint16_t width;
    uint32_t format;
    char *data;
    int32_t wrapS;
    int32_t wrapT;
    int32_t minFilter;
    int32_t magFilter;
    float LODBias;
    uint8_t edgeLODEnable;
    uint8_t minLOD;
    uint8_t maxLOD;
    uint8_t unpacked;
} TPLHeader;

typedef struct TPLClutHeader {
    uint16_t numEntries;
    uint8_t unpacked;
    int32_t format;
    char *data;
} TPLClutHeader;

typedef struct TPLDescriptor {
    TPLHeader *textureHeader;
    TPLClutHeader *CLUTHeader;
} TPLDescriptor;

typedef struct TPLPalette {
    uint32_t versionNumber;
    uint32_t numDescriptors;
    TPLDescriptor *descriptorArray;
} TPLPalette;

_Static_assert(sizeof(TPLPalette) == 0x10 && offsetof(TPLPalette, descriptorArray) == 0x08, "TPLPalette");
_Static_assert(sizeof(TPLDescriptor) == 0x10, "TPLDescriptor");
_Static_assert(offsetof(TPLHeader, data) == 0x08 && sizeof(TPLHeader) == 0x28, "TPLHeader");
_Static_assert(offsetof(TPLClutHeader, data) == 0x08 && sizeof(TPLClutHeader) == 0x10, "TPLClutHeader");

/* Sizes and offsets of the file (big-endian). */
enum {
    FILE_PALETTE = 0x0C,
    FILE_DESCRIPTOR = 0x08,
    FILE_TEXTURE_HEADER = 0x24,
    FILE_CLUT_HEADER = 0x0C,
};

static uint16_t be16(const unsigned char *p) { return (uint16_t)(p[0] << 8 | p[1]); }

static uint32_t be32(const unsigned char *p)
{
    return (uint32_t)p[0] << 24 | (uint32_t)p[1] << 16 | (uint32_t)p[2] << 8 | p[3];
}

static float befloat(const unsigned char *p)
{
    const uint32_t bits = be32(p);
    float value;
    memcpy(&value, &bits, sizeof value);
    return value;
}

struct bound_palette {
    unsigned char *buffer;
    TPLPalette header;
    void *block;
};

static struct bound_palette *bound;
static size_t bound_count;

static struct bound_palette *find_bound(const unsigned char *buffer)
{
    for (size_t i = 0; i < bound_count; ++i)
        if (bound[i].buffer == buffer) return &bound[i];
    return NULL;
}

static struct bound_palette *remember(unsigned char *buffer)
{
    struct bound_palette *entry = find_bound(buffer);
    if (entry) {
        free(entry->block);
        entry->block = NULL;
        return entry;
    }
    struct bound_palette *grown = realloc(bound, (bound_count + 1) * sizeof *bound);
    if (!grown) OSPanic(__FILE__, __LINE__, "out of memory");
    bound = grown;
    entry = &bound[bound_count++];
    memset(entry, 0, sizeof *entry);
    entry->buffer = buffer;
    return entry;
}

/* Index of the first descriptor before `limit` that names the same offset in the same column. */
static uint32_t first_with_offset(const unsigned char *table, uint32_t limit, uint32_t column, uint32_t offset)
{
    for (uint32_t i = 0; i < limit; ++i)
        if (be32(table + i * FILE_DESCRIPTOR + column) == offset) return i;
    return limit;
}

void TPLBind(TPLPalette *pal)
{
    unsigned char *file = (unsigned char *)pal;
    struct bound_palette *known = find_bound(file);
    if (known && memcmp(&known->header, file, sizeof known->header) == 0) return;

    const uint32_t version = be32(file);
    if (version != TPL_MAGIC)
        OSPanic(__FILE__, __LINE__, "invalid version number for texture palette (0x%08x at %p)", version, (void *)file);
    const uint32_t count = be32(file + 0x04);
    const uint32_t table_offset = be32(file + 0x08);
    if (table_offset < FILE_PALETTE)
        OSPanic(__FILE__, __LINE__, "texture palette with its descriptors at 0x%x", table_offset);
    const unsigned char *table = file + table_offset;

    /* One block: the descriptors, then one host header per distinct file header. */
    const size_t size = (size_t)count * (sizeof(TPLDescriptor) + sizeof(TPLHeader) + sizeof(TPLClutHeader));
    unsigned char *block = calloc(1, size ? size : 1);
    if (!block) OSPanic(__FILE__, __LINE__, "out of memory");
    TPLDescriptor *descriptors = (TPLDescriptor *)block;
    TPLHeader *textures = (TPLHeader *)(descriptors + count);
    TPLClutHeader *cluts = (TPLClutHeader *)(textures + count);

    for (uint32_t i = 0; i < count; ++i) {
        const uint32_t texture_offset = be32(table + i * FILE_DESCRIPTOR);
        const uint32_t clut_offset = be32(table + i * FILE_DESCRIPTOR + 4);

        if (texture_offset) {
            const uint32_t first = first_with_offset(table, i, 0, texture_offset);
            if (first < i) {
                descriptors[i].textureHeader = descriptors[first].textureHeader;
            } else {
                const unsigned char *in = file + texture_offset;
                TPLHeader *out = &textures[i];
                if (in[0x23])
                    OSPanic(__FILE__, __LINE__, "texture header %u of the palette at %p is already unpacked", i,
                            (void *)file);
                out->height = be16(in + 0x00);
                out->width = be16(in + 0x02);
                out->format = be32(in + 0x04);
                out->data = (char *)file + be32(in + 0x08);
                out->wrapS = (int32_t)be32(in + 0x0C);
                out->wrapT = (int32_t)be32(in + 0x10);
                out->minFilter = (int32_t)be32(in + 0x14);
                out->magFilter = (int32_t)be32(in + 0x18);
                out->LODBias = befloat(in + 0x1C);
                out->edgeLODEnable = in[0x20];
                out->minLOD = in[0x21];
                out->maxLOD = in[0x22];
                out->unpacked = 1;
                descriptors[i].textureHeader = out;
            }
        }

        if (clut_offset) {
            const uint32_t first = first_with_offset(table, i, 4, clut_offset);
            if (first < i) {
                descriptors[i].CLUTHeader = descriptors[first].CLUTHeader;
            } else {
                const unsigned char *in = file + clut_offset;
                TPLClutHeader *out = &cluts[i];
                if (in[0x02])
                    OSPanic(__FILE__, __LINE__, "colour table %u of the palette at %p is already unpacked", i,
                            (void *)file);
                out->numEntries = be16(in + 0x00);
                out->format = (int32_t)be32(in + 0x04);
                out->data = (char *)file + be32(in + 0x08);
                out->unpacked = 1;
                descriptors[i].CLUTHeader = out;
            }
        }
    }

    const TPLPalette header = {TPL_MAGIC, count, descriptors};
    memcpy(file, &header, sizeof header);
    struct bound_palette *entry = remember(file);
    entry->header = header;
    entry->block = block;
}

TPLDescriptor *TPLGet(TPLPalette *pal, uint32_t id)
{
    return &pal->descriptorArray[id % pal->numDescriptors];
}

/* Exported by the Aurora bridge (native-port/aurora/texture.c), which keeps the console's 0x20-byte object. */
typedef struct GXTexObj GXTexObj;
void GXInitTexObj(GXTexObj *obj, const void *data, uint16_t width, uint16_t height, int32_t format, int32_t wrapS,
                  int32_t wrapT, uint8_t mipmap);
void GXInitTexObjLOD(GXTexObj *obj, int32_t minFilter, int32_t magFilter, float minLod, float maxLod, float lodBias,
                     uint8_t biasClamp, uint8_t doEdgeLod, int32_t maxAniso);

void TPLGetGXTexObjFromPalette(TPLPalette *pal, GXTexObj *texObj, uint32_t id)
{
    const TPLHeader *header = TPLGet(pal, id)->textureHeader;
    const uint8_t mipmap = header->minLOD != header->maxLOD;
    GXInitTexObj(texObj, header->data, header->width, header->height, (int32_t)header->format, header->wrapS,
                 header->wrapT, mipmap);
    GXInitTexObjLOD(texObj, header->minFilter, header->magFilter, header->minLOD, header->maxLOD, header->LODBias,
                    0, header->edgeLODEnable, 0);
}

/* The game calls them by their addresses in the DOL. */
void fn_8032DAD8(TPLPalette *pal) { TPLBind(pal); }
TPLDescriptor *fn_8032DBEC(TPLPalette *pal, uint32_t id) { return TPLGet(pal, id); }
void fn_8032DC0C(TPLPalette *pal, GXTexObj *texObj, uint32_t id) { TPLGetGXTexObjFromPalette(pal, texObj, id); }
