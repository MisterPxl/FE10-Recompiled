/* Windows probe for the TPL palettes of native-port/windows_tpl.c and the console-sized GX texture objects of
 * native-port/aurora/texture.c: a built palette, binding twice, a new file in the same buffer, texture and
 * palette objects over a stand-in for Aurora, then the .tpl files given on the command line. */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>

#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "check_native_tpl_aurora.h"

typedef struct TPLHeader {
    uint16_t height, width;
    uint32_t format;
    char *data;
    int32_t wrapS, wrapT, minFilter, magFilter;
    float LODBias;
    uint8_t edgeLODEnable, minLOD, maxLOD, unpacked;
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
    uint32_t versionNumber, numDescriptors;
    TPLDescriptor *descriptorArray;
} TPLPalette;
typedef struct GXTexObj GXTexObj;

void fn_8032DAD8(TPLPalette *pal);
TPLDescriptor *fn_8032DBEC(TPLPalette *pal, uint32_t id);
void fn_8032DC0C(TPLPalette *pal, GXTexObj *texObj, uint32_t id);

/* fn_802465E0's own view of a descriptor (src/game/rS_8023FD30/fn_802465E0.cpp). */
struct BannerTpl { struct { uint8_t pad[8]; void *data; } *img; };

/* The console's GXTexObj and GXTlutObj (texture.c), and the bridge's functions under their DOL names. */
struct console_texture {
    uint32_t mode0, mode1, image0, image3, user_data, fmt, tlut_name;
    uint16_t load_cnt;
    uint8_t load_fmt, flags;
};
struct console_palette {
    uint32_t tlut, load_tlut0;
    uint16_t num_entries, pad;
};
void fn_80305A40(void *obj, const void *data, uint16_t width, uint16_t height, uint32_t format, uint32_t wrap_s,
                 uint32_t wrap_t, uint8_t mipmap);
void fn_80305C4C(void *obj, const void *data, uint16_t width, uint16_t height, uint32_t format, uint32_t wrap_s,
                 uint32_t wrap_t, uint8_t mipmap, uint32_t tlut_name);
void fn_80305C94(void *obj, uint32_t min_filter, uint32_t mag_filter, float min_lod, float max_lod, float lod_bias,
                 uint8_t bias_clamp, uint8_t edge_lod, uint32_t max_aniso);
void fn_80305D98(void *obj, uint32_t wrap_s, uint32_t wrap_t);
const void *fn_80305DEC(const void *obj);
uint32_t fn_80305DF8(const void *obj);
uint32_t fn_80305E0C(const void *obj);
uint32_t fn_80305E20(const void *obj);
uint32_t fn_80305E40(const void *obj);
void fn_80305FC4(void *obj, uint32_t map);
void fn_80306018(void *obj, const void *data, uint32_t format, uint16_t entries);
void fn_80306054(const void *obj, uint32_t tlut_name);

/* A console object followed by bytes that nothing may write. */
struct guarded_texture {
    struct console_texture obj;
    unsigned char guard[0x20];
};
static void guard(struct guarded_texture *t) { memset(t, 0xEE, sizeof *t); }
static int guard_intact(const struct guarded_texture *t)
{
    for (size_t i = 0; i < sizeof t->guard; ++i)
        if (t->guard[i] != 0xEE) return 0;
    return 1;
}

_Noreturn void OSPanic(const char *file, int line, const char *format, ...)
{
    printf("PANIC %s:%d %s\n", file, line, format);
    exit(3);
}

static int failures;

static void check(const char *name, int ok)
{
    printf("%s %s\n", ok ? "PASS" : "FAIL", name);
    failures += !ok;
}

static uint16_t be16(const unsigned char *p) { return (uint16_t)(p[0] << 8 | p[1]); }
static uint32_t be32(const unsigned char *p)
{
    return (uint32_t)p[0] << 24 | (uint32_t)p[1] << 16 | (uint32_t)p[2] << 8 | p[3];
}
static void put16(unsigned char *p, unsigned v) { p[0] = (unsigned char)(v >> 8); p[1] = (unsigned char)v; }
static void put32(unsigned char *p, uint32_t v)
{
    p[0] = (unsigned char)(v >> 24); p[1] = (unsigned char)(v >> 16); p[2] = (unsigned char)(v >> 8);
    p[3] = (unsigned char)v;
}

/* Three descriptors: a C8 texture with its colour table, an empty one, and one sharing the first texture header. */
static void build(unsigned char *file, uint32_t height)
{
    memset(file, 0, 0x200);
    put32(file + 0x00, 0x0020AF30);
    put32(file + 0x04, 3);
    put32(file + 0x08, 0x0C);
    put32(file + 0x0C, 0x40); put32(file + 0x10, 0x80);
    put32(file + 0x14, 0); put32(file + 0x18, 0);
    put32(file + 0x1C, 0x40); put32(file + 0x20, 0);
    unsigned char *t = file + 0x40;
    put16(t + 0x00, height); put16(t + 0x02, 64); put32(t + 0x04, 9); put32(t + 0x08, 0x100);
    put32(t + 0x0C, 1); put32(t + 0x10, 2); put32(t + 0x14, 5); put32(t + 0x18, 1);
    put32(t + 0x1C, 0xBF000000); /* -0.5f */
    t[0x20] = 1; t[0x21] = 0; t[0x22] = 3; t[0x23] = 0;
    unsigned char *c = file + 0x80;
    put16(c + 0x00, 256); c[0x02] = 0; put32(c + 0x04, 2); put32(c + 0x08, 0x180);
    file[0x100] = 0xAB; file[0x180] = 0xCD;
}

/* Some disc names have full-width letters: the list is UTF-8 and the file is opened by its wide name. */
static FILE *open_utf8(const char *path)
{
    wchar_t wide[1024];
    if (!MultiByteToWideChar(CP_UTF8, 0, path, -1, wide, 1024)) return NULL;
    return _wfopen(wide, L"rb");
}

static int disc_textures;

/* TPLGetGXTexObjFromPalette into a console-sized object, then loaded: what reaches Aurora. */
static int texture_reaches_aurora(TPLPalette *pal, uint32_t id, const TPLHeader *h)
{
    struct guarded_texture t;
    guard(&t);
    fn_8032DC0C(pal, (GXTexObj *)&t.obj, id);
    fn_80305FC4(&t.obj, 0);
    const struct fake_texture *host = fake.loaded[0];
    float bias = h->LODBias < -4.0f ? -4.0f : h->LODBias >= 4.0f ? 3.99f : h->LODBias;
    bias = (float)(int8_t)(bias * 32.0f) / 32.0f;
    ++disc_textures;
    const int ok = guard_intact(&t) && host && host->data == h->data && host->width == h->width &&
           host->height == h->height && host->format == h->format &&
           host->mipmap == (h->minLOD != h->maxLOD) && host->wrap_s == (uint32_t)h->wrapS &&
           host->wrap_t == (uint32_t)h->wrapT && host->min_filter == (uint32_t)h->minFilter &&
           host->mag_filter == (h->magFilter == 1) && host->min_lod == (float)h->minLOD &&
           host->max_lod == (float)h->maxLOD && host->lod_bias == bias && host->edge_lod == (h->edgeLODEnable != 0) &&
           fn_80305DF8(&t.obj) == h->width && fn_80305E0C(&t.obj) == h->height && fn_80305E20(&t.obj) == h->format &&
           fn_80305DEC(&t.obj) == h->data;
    if (!ok && host)
        printf("  texture %u: file %ux%u fmt %u wrap %d/%d filter %d/%d lod %u-%u bias %g edge %u; Aurora %ux%u fmt %u "
               "wrap %u/%u filter %u/%u lod %g-%g bias %g edge %u mip %u\n",
               id, h->width, h->height, h->format, h->wrapS, h->wrapT, h->minFilter, h->magFilter, h->minLOD,
               h->maxLOD, h->LODBias, h->edgeLODEnable, host->width, host->height, host->format, host->wrap_s,
               host->wrap_t, host->min_filter, host->mag_filter, host->min_lod, host->max_lod, host->lod_bias,
               host->edge_lod, host->mipmap);
    return ok;
}

static int check_file(const char *path)
{
    FILE *stream = open_utf8(path);
    if (!stream) { printf("FAIL cannot read %s\n", path); return 0; }
    fseek(stream, 0, SEEK_END);
    const long size = ftell(stream);
    fseek(stream, 0, SEEK_SET);
    unsigned char *original = malloc((size_t)size);
    unsigned char *buffer = _aligned_malloc(((size_t)size + 31) & ~(size_t)31, 32);
    const int read_all = fread(original, 1, (size_t)size, stream) == (size_t)size;
    fclose(stream);
    if (!read_all) { printf("FAIL short read %s\n", path); return 0; }
    memcpy(buffer, original, (size_t)size);

    TPLPalette *pal = (TPLPalette *)buffer;
    fn_8032DAD8(pal);
    int ok = pal->versionNumber == 0x0020AF30 && pal->numDescriptors == be32(original + 4);
    const unsigned char *table = original + be32(original + 8);
    for (uint32_t i = 0; ok && i < pal->numDescriptors; ++i) {
        const TPLDescriptor *d = fn_8032DBEC(pal, i);
        const uint32_t to = be32(table + 8 * i), co = be32(table + 8 * i + 4);
        if (!to != !d->textureHeader || !co != !d->CLUTHeader) { ok = 0; break; }
        if (to) {
            const unsigned char *in = original + to;
            const TPLHeader *h = d->textureHeader;
            uint32_t bias = be32(in + 0x1C);
            float lod_bias;
            memcpy(&lod_bias, &bias, sizeof lod_bias);
            ok = h->height == be16(in) && h->width == be16(in + 2) && h->format == be32(in + 4) &&
                 h->data == (char *)buffer + be32(in + 8) && h->wrapS == (int32_t)be32(in + 0x0C) &&
                 h->wrapT == (int32_t)be32(in + 0x10) && h->minFilter == (int32_t)be32(in + 0x14) &&
                 h->magFilter == (int32_t)be32(in + 0x18) && h->LODBias == lod_bias &&
                 h->edgeLODEnable == in[0x20] && h->minLOD == in[0x21] && h->maxLOD == in[0x22] && h->unpacked == 1 &&
                 ((const struct BannerTpl *)d)->img->data == (void *)h->data &&
                 memcmp(h->data, original + be32(in + 8), 32) == 0 && texture_reaches_aurora(pal, i, h);
        }
        if (ok && co) {
            const unsigned char *in = original + co;
            const TPLClutHeader *c = d->CLUTHeader;
            ok = c->numEntries == be16(in) && c->format == (int32_t)be32(in + 4) &&
                 c->data == (char *)buffer + be32(in + 8) && c->unpacked == 1;
        }
    }
    fn_8032DAD8(pal);
    ok = ok && fn_8032DBEC(pal, 0)->textureHeader == ((TPLDescriptor *)pal->descriptorArray)[0].textureHeader &&
         (!pal->numDescriptors || !fn_8032DBEC(pal, 0)->textureHeader ||
          fn_8032DBEC(pal, 0)->textureHeader->data == (char *)buffer + be32(original + be32(table) + 8));
    if (!ok) printf("FAIL %s\n", path);
    free(original);
    _aligned_free(buffer);
    return ok;
}

/* Program data, outside any arena of the port: its address does not fit the console's 32 bits either. */
static _Alignas(32) unsigned char texels_a[0x2000], texels_b[0x100], texels_c[0x400], colours[0x200];

static void check_texture_objects(void)
{
    struct guarded_texture a;
    guard(&a);
    const int inits = fake.init;
    fn_80305A40(&a.obj, texels_a, 64, 32, 6 /* RGBA8 */, 1, 2, 1);
    check("GXInitTexObj fills the console's registers, format and flags",
          guard_intact(&a) && a.obj.mode0 == 0xD9 && a.obj.mode1 == 0x6000 && a.obj.image0 == 0x607C3F &&
          a.obj.image3 != 0 && a.obj.image3 < 0x01000000 && a.obj.user_data == 0 && a.obj.fmt == 6 &&
          a.obj.tlut_name == 0 && a.obj.load_cnt == 128 && a.obj.load_fmt == 3 && a.obj.flags == 3);
    check("the getters read the console object; the address comes back whole",
          fn_80305DF8(&a.obj) == 64 && fn_80305E0C(&a.obj) == 32 && fn_80305E20(&a.obj) == 6 &&
          fn_80305E40(&a.obj) == 1 && fn_80305DEC(&a.obj) == texels_a);
    check("one Aurora object is made for the texture", fake.init == inits + 1);

    fn_80305C94(&a.obj, 5 /* LIN_MIP_LIN */, 1 /* LINEAR */, 0.5f, 3.0f, -0.5f, 1, 1, 2);
    check("GXInitTexObjLOD sets the console's registers", a.obj.mode0 == 0x31E0D9 && a.obj.mode1 == 0x3008);

    const int lods = fake.lod;
    fn_80305FC4(&a.obj, 1);
    const struct fake_texture *host = fake.loaded[1];
    check("GXLoadTexObj writes the register ids as the console does",
          a.obj.mode0 >> 24 == 0x81 && a.obj.mode1 >> 24 == 0x85 && a.obj.image0 >> 24 == 0x89 &&
          a.obj.image3 >> 24 == 0x95);
    check("Aurora loads the texture with the object's level of detail and wrapping",
          host && host->data == texels_a && host->width == 64 && host->height == 32 && host->format == 6 &&
          host->mipmap == 1 && host->palette == 0 && host->min_filter == 5 && host->mag_filter == 1 &&
          host->min_lod == 0.5f && host->max_lod == 3.0f && host->lod_bias == -0.5f && host->bias_clamp == 1 &&
          host->edge_lod == 1 && host->max_aniso == 2 && host->wrap_s == 1 && host->wrap_t == 2 &&
          fake.lod == lods + 1);

    struct guarded_texture copy;
    guard(&copy);
    memcpy(&copy.obj, &a.obj, sizeof copy.obj);
    fn_80305FC4(&copy.obj, 0);
    check("a copy of the object loads the same Aurora object without setting it up again",
          fake.loaded[0] == host && fake.init == inits + 1 && fake.lod == lods + 1);

    const int versions = fake.data;
    struct guarded_texture again;
    guard(&again);
    fn_80305A40(&again.obj, texels_a, 64, 32, 6, 1, 2, 1);
    fn_80305FC4(&again.obj, 2);
    check("the same texture set up again keeps its Aurora object with a new data version",
          fake.loaded[2] == host && fake.init == inits + 1 && fake.data == versions + 1 && host->version == 2 &&
          memcmp(&again.obj, &a.obj, 8) != 0 && guard_intact(&again));

    struct guarded_texture b;
    guard(&b);
    fn_80305A40(&b.obj, texels_b, 16, 16, 1 /* I8 */, 0, 0, 0);
    fn_80305D98(&b.obj, 2, 1);
    fn_80305FC4(&b.obj, 3);
    check("another texture has its own Aurora object",
          fake.init == inits + 2 && fake.loaded[3] != host && fake.loaded[3]->data == texels_b &&
          fake.loaded[3]->mipmap == 0 && fake.loaded[3]->wrap_s == 2 && fake.loaded[3]->wrap_t == 1 &&
          b.obj.mode0 == ((0x83u << 24) | 0x96) && b.obj.load_fmt == 2 && b.obj.load_cnt == 8);

    struct guarded_texture no_mips;
    guard(&no_mips);
    fn_80305A40(&no_mips.obj, texels_a, 64, 32, 6, 1, 2, 0);
    fn_80305FC4(&no_mips.obj, 5);
    check("the same memory and size without mipmaps is another Aurora object",
          fake.init == inits + 3 && fake.loaded[5] != host && fake.loaded[5]->mipmap == 0 && host->mipmap == 1);

    struct console_palette p;
    memset(&p, 0xEE, sizeof p);
    fn_80306018(&p, colours, 2 /* RGB5A3 */, 256);
    check("GXInitTlutObj fills the console's palette object",
          p.tlut == 0x800 && p.load_tlut0 >> 24 == 0x64 && (p.load_tlut0 & 0xFFFFFF) != 0 && p.num_entries == 256 &&
          fake.palette_init == 1);
    fn_80306054(&p, 3);
    const struct fake_palette *palette = fake.loaded_palette;
    check("GXLoadTlut loads Aurora's palette under the same name",
          palette && palette->data == colours && palette->format == 2 && palette->entries == 256 &&
          fake.palette_name == 3);
    struct console_palette p2;
    fn_80306018(&p2, colours, 2, 256);
    fn_80306054(&p2, 4);
    check("the same palette set up again keeps its Aurora object with a new data version",
          fake.loaded_palette == palette && fake.palette_init == 1 && fake.palette_data == 1 && palette->version == 2);

    struct guarded_texture c;
    guard(&c);
    const int ci = fake.init_ci;
    fn_80305C4C(&c.obj, texels_c, 32, 32, 9 /* C8 */, 0, 0, 0, 3);
    fn_80305FC4(&c.obj, 4);
    check("GXInitTexObjCI makes a palette texture under its palette name",
          c.obj.flags == 0 && c.obj.tlut_name == 3 && (c.obj.mode0 & 0xFFFFFF) == 0x90 && fake.init_ci == ci + 1 &&
          fake.loaded[4] && fake.loaded[4]->palette == 1 && fake.loaded[4]->tlut == 3 &&
          fake.loaded[4]->data == texels_c && guard_intact(&c));
}

int main(int argc, char **argv)
{
    _Alignas(32) static unsigned char file[0x200];
    build(file, 32);
    TPLPalette *pal = (TPLPalette *)file;
    fn_8032DAD8(pal);
    TPLDescriptor *d = pal->descriptorArray;
    check("the palette header is written in place for the host",
          pal->versionNumber == 0x0020AF30 && pal->numDescriptors == 3 && d != NULL);
    const TPLHeader *t = d[0].textureHeader;
    check("the texture header is converted",
          t && t->height == 32 && t->width == 64 && t->format == 9 && t->wrapS == 1 && t->wrapT == 2 &&
          t->minFilter == 5 && t->magFilter == 1 && t->LODBias == -0.5f && t->edgeLODEnable == 1 &&
          t->minLOD == 0 && t->maxLOD == 3 && t->unpacked == 1);
    check("the texels stay in the buffer", t && t->data == (char *)file + 0x100 && (unsigned char)t->data[0] == 0xAB);
    const TPLClutHeader *c = d[0].CLUTHeader;
    check("the colour table header is converted",
          c && c->numEntries == 256 && c->format == 2 && c->unpacked == 1 && c->data == (char *)file + 0x180 &&
          (unsigned char)c->data[0] == 0xCD);
    check("an empty descriptor stays empty", !d[1].textureHeader && !d[1].CLUTHeader);
    check("descriptors naming the same header share it", d[2].textureHeader == t && !d[2].CLUTHeader);
    check("TPLGet wraps the index", fn_8032DBEC(pal, 4) == &d[1]);
    check("the save banner's view of a descriptor finds the texels",
          ((struct BannerTpl *)fn_8032DBEC(pal, 0))->img->data == (void *)((char *)file + 0x100));

    fn_8032DAD8(pal);
    check("a buffer already bound is not bound twice",
          pal->descriptorArray == d && d[0].textureHeader == t && t->data == (char *)file + 0x100 &&
          c->data == (char *)file + 0x180);

    struct guarded_texture tpl_tex;
    guard(&tpl_tex);
    fn_8032DC0C(pal, (GXTexObj *)&tpl_tex.obj, 0);
    check("TPLGetGXTexObjFromPalette fills a console-sized object only",
          guard_intact(&tpl_tex) && fn_80305DF8(&tpl_tex.obj) == 64 && fn_80305E0C(&tpl_tex.obj) == 32 &&
          fn_80305E20(&tpl_tex.obj) == 9 && fn_80305E40(&tpl_tex.obj) == 1 &&
          fn_80305DEC(&tpl_tex.obj) == file + 0x100);
    fn_80305FC4(&tpl_tex.obj, 0);
    const struct fake_texture *tpl_host = fake.loaded[0];
    check("the TPL texture reaches Aurora with its size, format and level of detail",
          tpl_host && tpl_host->data == file + 0x100 && tpl_host->width == 64 && tpl_host->height == 32 &&
          tpl_host->format == 9 && tpl_host->wrap_s == 1 && tpl_host->wrap_t == 2 && tpl_host->mipmap == 1 &&
          tpl_host->min_filter == 5 && tpl_host->mag_filter == 1 && tpl_host->min_lod == 0.0f &&
          tpl_host->max_lod == 3.0f && tpl_host->lod_bias == -0.5f && tpl_host->bias_clamp == 0 &&
          tpl_host->edge_lod == 1 && tpl_host->max_aniso == 0);

    check_texture_objects();

    build(file, 16);
    fn_8032DAD8(pal);
    check("a new file read into the same buffer is bound again",
          pal->numDescriptors == 3 && pal->descriptorArray[0].textureHeader &&
          pal->descriptorArray[0].textureHeader->height == 16 &&
          pal->descriptorArray[0].textureHeader->data == (char *)file + 0x100);

    /* The disc files: one path per line of the list given as the argument. */
    int files = 0, good = 0;
    FILE *list = argc > 1 ? fopen(argv[1], "r") : NULL;
    if (argc > 1 && !list) check("the list of disc files can be read", 0);
    char line[1024];
    while (list && fgets(line, sizeof line, list)) {
        line[strcspn(line, "\r\n")] = 0;
        if (!*line) continue;
        ++files;
        good += check_file(line);
    }
    if (list) fclose(list);
    if (files) {
        printf("%d of %d disc files bound and compared with their bytes; %d textures passed to Aurora\n", good,
               files, disc_textures);
        check("every disc file given is bound as its bytes say", good == files);
    }

    printf("%s\n", failures ? "FAILED" : "ALL PASSED");
    return failures != 0;
}
