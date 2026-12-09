#include <dolphin/gx/GXTexture.h>

#include <stdatomic.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* The game keeps GX texture and palette objects at the console's sizes, in its own structures, arrays and
 * buffers (u8[0x20], u32[8], local Tex structs), copies them and compares them word by word. Aurora's objects
 * are larger on the PC (GXTexObj 0x40, GXTlutObj 0x28 bytes). These functions keep the console's layout and
 * register values in the game's object, and hold one Aurora object per distinct texture or palette here.
 *
 * The only change from the console is the address of the texels or colours: a pointer no longer fits in
 * image3 (texture) or loadTlut0 (palette), so these keep a 24-bit token of the address instead of the
 * physical address divided by 32. A copy of an object therefore finds the same Aurora object. */

struct fe10_tex_obj {
    u32 mode0;
    u32 mode1;
    u32 image0;
    u32 image3;
    u32 user_data;
    u32 fmt;
    u32 tlut_name;
    u16 load_cnt;
    u8 load_fmt;
    u8 flags;
};

struct fe10_tlut_obj {
    u32 tlut;
    u32 load_tlut0;
    u16 num_entries;
    u16 pad;
};

_Static_assert(sizeof(struct fe10_tex_obj) == 0x20, "console GXTexObj size");
_Static_assert(sizeof(struct fe10_tlut_obj) == 0x0C, "console GXTlutObj size");

enum {
    TEX_MIPMAP = 1,
    TEX_DIRECT_COLOR = 2, /* cleared by GXInitTexObjCI */
};

/* Bits 24-31 of each register hold its id, written by the load functions. */
#define REGISTER_VALUE 0x00FFFFFFu
#define TOKEN_LIMIT 0x01000000u

static inline u32 bits(u32 reg, u32 size, u32 shift) { return (reg >> shift) & ((1u << size) - 1); }

static inline u32 set_bits(u32 reg, u32 size, u32 shift, u32 value)
{
    const u32 mask = ((1u << size) - 1) << shift;
    return (reg & ~mask) | ((value << shift) & mask);
}

static _Noreturn void fail(const char *what, const void *object)
{
    fprintf(stderr, "fe10_aurora texture: %s (object %p)\n", what, object);
    fflush(stderr);
    abort();
}

/* Open addressing over items kept in insertion order; an item's entry is its position plus one. Items never
 * move or leave, so a pointer to one stays valid. */
struct table {
    void **items;
    u32 count;
    u32 capacity;
    u32 *index;
    u32 index_size;
    uint64_t (*hash_item)(const void *item);
    bool (*matches)(const void *item, const void *key);
};

static uint64_t mix(uint64_t x)
{
    x ^= x >> 33;
    x *= 0xFF51AFD7ED558CCDull;
    x ^= x >> 33;
    x *= 0xC4CEB9FE1A85EC53ull;
    return x ^ (x >> 33);
}

static u32 table_find(const struct table *table, uint64_t hash, const void *key)
{
    if (table->index_size == 0)
        return 0;
    const u32 mask = table->index_size - 1;
    for (u32 i = (u32)hash & mask;; i = (i + 1) & mask) {
        const u32 entry = table->index[i];
        if (entry == 0 || table->matches(table->items[entry - 1], key))
            return entry;
    }
}

static void table_place(struct table *table, uint64_t hash, u32 entry)
{
    const u32 mask = table->index_size - 1;
    u32 i = (u32)hash & mask;
    while (table->index[i] != 0)
        i = (i + 1) & mask;
    table->index[i] = entry;
}

static u32 table_add(struct table *table, uint64_t hash, void *item)
{
    if (table->count == table->capacity) {
        const u32 capacity = table->capacity ? table->capacity * 2 : 64;
        void **items = realloc(table->items, capacity * sizeof *items);
        if (items == NULL)
            fail("out of memory for the object table", item);
        table->items = items;
        table->capacity = capacity;
    }
    if ((table->count + 1) * 2 > table->index_size) {
        const u32 size = table->index_size ? table->index_size * 2 : 128;
        u32 *index = calloc(size, sizeof *index);
        if (index == NULL)
            fail("out of memory for the object index", item);
        free(table->index);
        table->index = index;
        table->index_size = size;
        for (u32 entry = 1; entry <= table->count; ++entry)
            table_place(table, table->hash_item(table->items[entry - 1]), entry);
    }
    table->items[table->count++] = item;
    table_place(table, hash, table->count);
    return table->count;
}

/* Addresses of texels and colours, by token. */

static uint64_t hash_address(const void *address) { return mix((uint64_t)(uintptr_t)address); }
static bool same_address(const void *item, const void *key) { return item == key; }

static struct table addresses = {.hash_item = hash_address, .matches = same_address};

static u32 address_token(const void *address)
{
    if (address == NULL)
        return 0;
    const uint64_t hash = hash_address(address);
    u32 token = table_find(&addresses, hash, address);
    if (token == 0) {
        if (addresses.count + 1 >= TOKEN_LIMIT)
            fail("more texture addresses than tokens", address);
        token = table_add(&addresses, hash, (void *)address);
    }
    return token;
}

static const void *token_address(u32 token)
{
    if (token == 0)
        return NULL;
    if (token > addresses.count)
        fail("unknown texture address token", NULL);
    return addresses.items[token - 1];
}

/* One Aurora texture object per texture: address, size and format, mipmaps, palette. Memory used again for
 * another texture of the same size gets another object when any of these differ. */

struct texture_key {
    u32 token;
    u32 image0;
    u32 fmt;
    u32 tlut_name;
    bool palette;
    bool mipmap;
};

struct texture {
    GXTexObj host; /* first, for the alignment of Aurora's pointers */
    struct texture_key key;
    u32 mode0;
    u32 mode1;
    bool configured;
};

static uint64_t hash_texture_key(const struct texture_key *key)
{
    return mix(((uint64_t)key->image0 << 32 | key->token) ^
               mix((uint64_t)key->tlut_name << 32 | key->fmt << 2 | (u32)key->mipmap << 1 | (u32)key->palette));
}

static uint64_t hash_texture(const void *item) { return hash_texture_key(&((const struct texture *)item)->key); }

static bool same_texture(const void *item, const void *key_)
{
    const struct texture_key *a = &((const struct texture *)item)->key;
    const struct texture_key *b = key_;
    return a->token == b->token && a->image0 == b->image0 && a->fmt == b->fmt && a->tlut_name == b->tlut_name &&
           a->palette == b->palette && a->mipmap == b->mipmap;
}

static struct table textures = {.hash_item = hash_texture, .matches = same_texture};

static struct texture_key texture_key_of(const struct fe10_tex_obj *obj)
{
    const bool palette = (obj->flags & TEX_DIRECT_COLOR) == 0;
    return (struct texture_key){
        .token = obj->image3 & REGISTER_VALUE,
        .image0 = obj->image0 & REGISTER_VALUE,
        .fmt = obj->fmt,
        .tlut_name = palette ? obj->tlut_name : 0,
        .palette = palette,
        .mipmap = (obj->flags & TEX_MIPMAP) != 0,
    };
}

/* One Aurora palette object per palette: address, format and size. */

struct palette_key {
    u32 token;
    u32 format;
    u32 entries;
};

struct palette {
    GXTlutObj host;
    struct palette_key key;
};

static uint64_t hash_palette_key(const struct palette_key *key)
{
    return mix((uint64_t)key->entries << 32 | key->token) ^ key->format;
}

static uint64_t hash_palette(const void *item) { return hash_palette_key(&((const struct palette *)item)->key); }

static bool same_palette(const void *item, const void *key_)
{
    const struct palette_key *a = &((const struct palette *)item)->key;
    const struct palette_key *b = key_;
    return a->token == b->token && a->format == b->format && a->entries == b->entries;
}

static struct table palettes = {.hash_item = hash_palette, .matches = same_palette};

static struct palette_key palette_key_of(const struct fe10_tlut_obj *obj)
{
    return (struct palette_key){
        .token = obj->load_tlut0 & REGISTER_VALUE,
        .format = bits(obj->tlut, 2, 10),
        .entries = obj->num_entries,
    };
}

/* The game may set up textures on a loading thread while the main thread draws. */
static atomic_flag table_lock = ATOMIC_FLAG_INIT;

static void lock(void)
{
    while (atomic_flag_test_and_set_explicit(&table_lock, memory_order_acquire)) {
    }
}

static void unlock(void) { atomic_flag_clear_explicit(&table_lock, memory_order_release); }

static bool is_palette_format(u32 format) { return format == GX_TF_C4 || format == GX_TF_C8 || format == GX_TF_C14X2; }

static u32 count_leading_zeros(u32 value) { return value ? (u32)__builtin_clz(value) : 32; }

/* The console's GXInitTexObj, with a token for the address. */
static void init_console_texture(struct fe10_tex_obj *obj, u32 token, u16 width, u16 height, u32 format, u32 wrap_s,
                                 u32 wrap_t, bool mipmap)
{
    memset(obj, 0, sizeof *obj);
    obj->mode0 = set_bits(obj->mode0, 2, 0, wrap_s);
    obj->mode0 = set_bits(obj->mode0, 2, 2, wrap_t);
    obj->mode0 = set_bits(obj->mode0, 1, 4, 1);
    if (mipmap) {
        obj->flags |= TEX_MIPMAP;
        obj->mode0 = set_bits(obj->mode0, 3, 5, is_palette_format(format) ? 5 : 6);
        const u32 size = width > height ? width : height;
        const u8 max_lod = (u8)((float)(31 - count_leading_zeros(size)) * 16.0f);
        obj->mode1 = set_bits(obj->mode1, 8, 8, max_lod);
    } else {
        obj->mode0 = set_bits(obj->mode0, 3, 5, 4);
    }
    obj->fmt = format;
    obj->image0 = set_bits(obj->image0, 10, 0, width - 1u);
    obj->image0 = set_bits(obj->image0, 10, 10, height - 1u);
    obj->image0 = set_bits(obj->image0, 4, 20, format & 0xF);
    obj->image3 = token;

    u32 load_fmt, row_shift, column_shift;
    switch (format & 0xF) {
    case GX_TF_I4:
    case GX_TF_C4:
        load_fmt = 1, row_shift = 3, column_shift = 3;
        break;
    case GX_TF_I8:
    case GX_TF_IA4:
    case GX_TF_C8:
        load_fmt = 2, row_shift = 3, column_shift = 2;
        break;
    case GX_TF_RGBA8:
        load_fmt = 3, row_shift = 2, column_shift = 2;
        break;
    case GX_TF_CMPR:
        load_fmt = 0, row_shift = 3, column_shift = 3;
        break;
    default: /* IA8, C14X2, RGB565, RGB5A3 and the others */
        load_fmt = 2, row_shift = 2, column_shift = 2;
        break;
    }
    const u32 rows = (width + (1u << row_shift) - 1) >> row_shift;
    const u32 columns = (height + (1u << column_shift) - 1) >> column_shift;
    obj->load_fmt = (u8)load_fmt;
    obj->load_cnt = (u16)((rows * columns) & 0x7FFF);
    obj->flags |= TEX_DIRECT_COLOR;
}

/* Finds or makes the Aurora object of the texture now described by obj. A texture set up again gets a new
 * data version, so that Aurora reads its texels again. */
static void bind_texture(const struct fe10_tex_obj *obj, const void *data, u16 width, u16 height, u32 format,
                         u32 wrap_s, u32 wrap_t, bool mipmap)
{
    const struct texture_key key = texture_key_of(obj);
    const uint64_t hash = hash_texture_key(&key);
    const u32 entry = table_find(&textures, hash, &key);
    if (entry != 0) {
        struct texture *texture = textures.items[entry - 1];
        GXInitTexObjData(&texture->host, data);
        return;
    }
    struct texture *texture = calloc(1, sizeof *texture);
    if (texture == NULL)
        fail("out of memory for a texture", obj);
    texture->key = key;
    if (key.palette)
        GXInitTexObjCI(&texture->host, data, width, height, (GXCITexFmt)format, (GXTexWrapMode)wrap_s,
                       (GXTexWrapMode)wrap_t, mipmap, key.tlut_name);
    else
        GXInitTexObj(&texture->host, data, width, height, (GXTexFmt)format, (GXTexWrapMode)wrap_s,
                     (GXTexWrapMode)wrap_t, mipmap);
    table_add(&textures, hash, texture);
}

static void init_texture(struct fe10_tex_obj *obj, const void *data, u16 width, u16 height, u32 format, u32 wrap_s,
                         u32 wrap_t, bool mipmap, const u32 *tlut_name)
{
    lock();
    init_console_texture(obj, address_token(data), width, height, format, wrap_s, wrap_t, mipmap);
    if (tlut_name != NULL) {
        obj->flags &= (u8)~TEX_DIRECT_COLOR;
        obj->tlut_name = *tlut_name;
    }
    bind_texture(obj, data, width, height, format, wrap_s, wrap_t, mipmap);
    unlock();
}

/* GXInitTexObj */
void fn_80305A40(struct fe10_tex_obj *obj, const void *data, u16 width, u16 height, u32 format, u32 wrap_s,
                 u32 wrap_t, u8 mipmap)
{
    init_texture(obj, data, width, height, format, wrap_s, wrap_t, mipmap != 0, NULL);
}

/* GXInitTexObjCI */
void fn_80305C4C(struct fe10_tex_obj *obj, const void *data, u16 width, u16 height, u32 format, u32 wrap_s,
                 u32 wrap_t, u8 mipmap, u32 tlut_name)
{
    init_texture(obj, data, width, height, format, wrap_s, wrap_t, mipmap != 0, &tlut_name);
}

static const u8 gx_to_hw_filter[6] = {0, 4, 1, 5, 2, 6};
static const u8 hw_to_gx_filter[8] = {GX_NEAR, GX_NEAR_MIP_NEAR, GX_NEAR_MIP_LIN, GX_NEAR,
                                      GX_LINEAR, GX_LIN_MIP_NEAR, GX_LIN_MIP_LIN, GX_NEAR};

static u32 hw_filter(u32 filter)
{
    if (filter >= sizeof gx_to_hw_filter)
        fail("unknown texture filter", NULL);
    return gx_to_hw_filter[filter];
}

/* GXInitTexObjLOD */
void fn_80305C94(struct fe10_tex_obj *obj, u32 min_filter, u32 mag_filter, f32 min_lod, f32 max_lod, f32 lod_bias,
                 u8 bias_clamp, u8 edge_lod, u32 max_aniso)
{
    if (lod_bias < -4.0f)
        lod_bias = -4.0f;
    else if (lod_bias >= 4.0f)
        lod_bias = 3.99f;
    u32 mode0 = obj->mode0;
    mode0 = set_bits(mode0, 8, 9, (u8)(s8)(lod_bias * 32.0f));
    mode0 = set_bits(mode0, 1, 4, mag_filter == GX_LINEAR);
    mode0 = set_bits(mode0, 3, 5, hw_filter(min_filter));
    mode0 = set_bits(mode0, 1, 8, edge_lod ? 0 : 1);
    mode0 = set_bits(mode0, 1, 17, 0);
    mode0 = set_bits(mode0, 1, 18, 0);
    mode0 = set_bits(mode0, 2, 19, max_aniso);
    mode0 = set_bits(mode0, 1, 21, bias_clamp);
    obj->mode0 = mode0;
    min_lod = min_lod < 0.0f ? 0.0f : min_lod > 10.0f ? 10.0f : min_lod;
    max_lod = max_lod < 0.0f ? 0.0f : max_lod > 10.0f ? 10.0f : max_lod;
    obj->mode1 = set_bits(obj->mode1, 8, 0, (u8)(min_lod * 16.0f));
    obj->mode1 = set_bits(obj->mode1, 8, 8, (u8)(max_lod * 16.0f));
}

/* GXInitTexObjWrapMode */
void fn_80305D98(struct fe10_tex_obj *obj, u32 wrap_s, u32 wrap_t)
{
    obj->mode0 = set_bits(set_bits(obj->mode0, 2, 0, wrap_s), 2, 2, wrap_t);
}

/* GXInitTexObjFilter */
void fn_80305DB4(struct fe10_tex_obj *obj, u32 min_filter, u32 mag_filter)
{
    obj->mode0 = set_bits(obj->mode0, 1, 4, mag_filter == GX_LINEAR);
    obj->mode0 = set_bits(obj->mode0, 3, 5, hw_filter(min_filter));
}

/* GXGetTexObjData: the texels themselves, where the console gives their physical address. */
const void *fn_80305DEC(const struct fe10_tex_obj *obj)
{
    lock();
    const void *data = token_address(obj->image3 & REGISTER_VALUE);
    unlock();
    return data;
}

/* The getters return 32-bit values: some callers declare u16, s16 or u32. */

/* GXGetTexObjWidth */
u32 fn_80305DF8(const struct fe10_tex_obj *obj) { return bits(obj->image0, 10, 0) + 1; }

/* GXGetTexObjHeight */
u32 fn_80305E0C(const struct fe10_tex_obj *obj) { return bits(obj->image0, 10, 10) + 1; }

/* GXGetTexObjFmt */
u32 fn_80305E20(const struct fe10_tex_obj *obj) { return obj->fmt; }

/* GXGetTexObjMipMap */
u32 fn_80305E40(const struct fe10_tex_obj *obj) { return (obj->flags & TEX_MIPMAP) != 0; }

/* The register ids of the eight texture maps. */
static const u8 mode0_ids[8] = {0x80, 0x81, 0x82, 0x83, 0xA0, 0xA1, 0xA2, 0xA3};
static const u8 mode1_ids[8] = {0x84, 0x85, 0x86, 0x87, 0xA4, 0xA5, 0xA6, 0xA7};
static const u8 image0_ids[8] = {0x88, 0x89, 0x8A, 0x8B, 0xA8, 0xA9, 0xAA, 0xAB};
static const u8 image3_ids[8] = {0x94, 0x95, 0x96, 0x97, 0xB4, 0xB5, 0xB6, 0xB7};

/* Gives Aurora's object the filters, levels of detail and wrapping of the game's object. */
static void configure(struct texture *texture, const struct fe10_tex_obj *obj)
{
    const u32 mode0 = obj->mode0 & REGISTER_VALUE;
    const u32 mode1 = obj->mode1 & REGISTER_VALUE;
    if (texture->configured && texture->mode0 == mode0 && texture->mode1 == mode1)
        return;
    GXInitTexObjLOD(&texture->host, (GXTexFilter)hw_to_gx_filter[bits(mode0, 3, 5)],
                    bits(mode0, 1, 4) ? GX_LINEAR : GX_NEAR, (f32)bits(mode1, 8, 0) / 16.0f,
                    (f32)bits(mode1, 8, 8) / 16.0f, (f32)(s8)bits(mode0, 8, 9) / 32.0f, (GXBool)bits(mode0, 1, 21),
                    (GXBool)!bits(mode0, 1, 8), (GXAnisotropy)bits(mode0, 2, 19));
    GXInitTexObjWrapMode(&texture->host, (GXTexWrapMode)bits(mode0, 2, 0), (GXTexWrapMode)bits(mode0, 2, 2));
    texture->mode0 = mode0;
    texture->mode1 = mode1;
    texture->configured = true;
}

/* GXLoadTexObj */
void fn_80305FC4(struct fe10_tex_obj *obj, u32 map)
{
    if (map >= sizeof mode0_ids)
        fail("unknown texture map", obj);
    obj->mode0 = set_bits(obj->mode0, 8, 24, mode0_ids[map]);
    obj->mode1 = set_bits(obj->mode1, 8, 24, mode1_ids[map]);
    obj->image0 = set_bits(obj->image0, 8, 24, image0_ids[map]);
    obj->image3 = set_bits(obj->image3, 8, 24, image3_ids[map]);
    const struct texture_key key = texture_key_of(obj);
    lock();
    const u32 entry = table_find(&textures, hash_texture_key(&key), &key);
    if (entry == 0) {
        unlock();
        fail("GXLoadTexObj on an object that GXInitTexObj did not set up", obj);
    }
    struct texture *texture = textures.items[entry - 1];
    configure(texture, obj);
    GXLoadTexObj(&texture->host, (GXTexMapID)map);
    unlock();
}

/* GXInitTlutObj */
void fn_80306018(struct fe10_tlut_obj *obj, const void *data, u32 format, u16 entries)
{
    lock();
    memset(obj, 0, sizeof *obj);
    obj->tlut = set_bits(0, 2, 10, format);
    obj->load_tlut0 = set_bits(address_token(data), 8, 24, 0x64);
    obj->num_entries = entries;

    const struct palette_key key = palette_key_of(obj);
    const uint64_t hash = hash_palette_key(&key);
    const u32 entry = table_find(&palettes, hash, &key);
    if (entry != 0) {
        GXInitTlutObjData(&((struct palette *)palettes.items[entry - 1])->host, data);
    } else {
        struct palette *palette = calloc(1, sizeof *palette);
        if (palette == NULL) {
            unlock();
            fail("out of memory for a palette", obj);
        }
        palette->key = key;
        GXInitTlutObj(&palette->host, data, (GXTlutFmt)format, entries);
        table_add(&palettes, hash, palette);
    }
    unlock();
}

/* GXGetTlutObjNumEntries */
u16 fn_8030604C(const struct fe10_tlut_obj *obj)
{
    return obj ? obj->num_entries : 0;
}

/* GXLoadTlut */
void fn_80306054(const struct fe10_tlut_obj *obj, u32 tlut_name)
{
    const struct palette_key key = palette_key_of(obj);
    lock();
    const u32 entry = table_find(&palettes, hash_palette_key(&key), &key);
    if (entry == 0) {
        unlock();
        fail("GXLoadTlut on an object that GXInitTlutObj did not set up", obj);
    }
    GXLoadTlut(&((struct palette *)palettes.items[entry - 1])->host, tlut_name);
    unlock();
}
