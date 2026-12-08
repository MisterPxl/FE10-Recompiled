/* Stand-in for Aurora's GX texture and palette functions: records what native-port/aurora/texture.c gives
 * them, in host objects of Aurora's sizes. */
#include <dolphin/gx/GXTexture.h>

#include "check_native_tpl_aurora.h"

_Static_assert(sizeof(struct fake_texture) <= sizeof(GXTexObj), "fake texture fits Aurora's object");
_Static_assert(sizeof(struct fake_palette) <= sizeof(GXTlutObj), "fake palette fits Aurora's object");

struct fake_calls fake;
static uint32_t next_id = 1;

static void init(GXTexObj *obj, const void *data, u16 width, u16 height, uint32_t format, GXTexWrapMode wrap_s,
                 GXTexWrapMode wrap_t, GXBool mipmap)
{
    struct fake_texture *t = (struct fake_texture *)obj;
    *t = (struct fake_texture){.id = next_id++, .version = 1, .data = data, .width = width, .height = height,
                               .format = format, .wrap_s = wrap_s, .wrap_t = wrap_t, .mipmap = mipmap};
}

void GXInitTexObj(GXTexObj *obj, const void *data, u16 width, u16 height, GXTexFmt format, GXTexWrapMode wrap_s,
                  GXTexWrapMode wrap_t, GXBool mipmap)
{
    init(obj, data, width, height, format, wrap_s, wrap_t, mipmap);
    ++fake.init;
}

void GXInitTexObjCI(GXTexObj *obj, const void *data, u16 width, u16 height, GXCITexFmt format, GXTexWrapMode wrap_s,
                    GXTexWrapMode wrap_t, GXBool mipmap, u32 tlut)
{
    init(obj, data, width, height, format, wrap_s, wrap_t, mipmap);
    ((struct fake_texture *)obj)->palette = 1;
    ((struct fake_texture *)obj)->tlut = tlut;
    ++fake.init_ci;
}

void GXInitTexObjData(GXTexObj *obj, const void *data)
{
    ((struct fake_texture *)obj)->data = data;
    ++((struct fake_texture *)obj)->version;
    ++fake.data;
}

void GXInitTexObjLOD(GXTexObj *obj, GXTexFilter min_filt, GXTexFilter mag_filt, f32 min_lod, f32 max_lod,
                     f32 lod_bias, GXBool bias_clamp, GXBool do_edge_lod, GXAnisotropy max_aniso)
{
    struct fake_texture *t = (struct fake_texture *)obj;
    t->min_filter = min_filt;
    t->mag_filter = mag_filt;
    t->min_lod = min_lod;
    t->max_lod = max_lod;
    t->lod_bias = lod_bias;
    t->bias_clamp = bias_clamp;
    t->edge_lod = do_edge_lod;
    t->max_aniso = max_aniso;
    ++fake.lod;
}

void GXInitTexObjWrapMode(GXTexObj *obj, GXTexWrapMode s, GXTexWrapMode t)
{
    ((struct fake_texture *)obj)->wrap_s = s;
    ((struct fake_texture *)obj)->wrap_t = t;
    ++fake.wrap;
}

void GXLoadTexObj(GXTexObj *obj, GXTexMapID id)
{
    fake.loaded[id] = (const struct fake_texture *)obj;
    ++fake.load;
}

void GXInitTlutObj(GXTlutObj *obj, const void *data, GXTlutFmt format, u16 entries)
{
    *(struct fake_palette *)obj =
        (struct fake_palette){.id = next_id++, .version = 1, .data = data, .format = format, .entries = entries};
    ++fake.palette_init;
}

void GXInitTlutObjData(GXTlutObj *obj, const void *data)
{
    ((struct fake_palette *)obj)->data = data;
    ++((struct fake_palette *)obj)->version;
    ++fake.palette_data;
}

void GXLoadTlut(const GXTlutObj *obj, u32 idx)
{
    fake.loaded_palette = (const struct fake_palette *)obj;
    fake.palette_name = idx;
    ++fake.palette_load;
}
