/* What the stand-in for Aurora's GX texture functions (check_native_tpl_aurora.c) records for the TPL probe. */
#pragma once

#include <stdint.h>

/* Kept by the stand-in in Aurora's host objects. */
struct fake_texture {
    uint32_t id;
    uint32_t version;
    const void *data;
    float min_lod, max_lod, lod_bias;
    uint16_t width, height;
    uint8_t format, wrap_s, wrap_t, mipmap, palette, tlut;
    uint8_t min_filter, mag_filter, bias_clamp, edge_lod, max_aniso;
};

struct fake_palette {
    uint32_t id;
    uint32_t version;
    const void *data;
    uint32_t format, entries;
};

struct fake_calls {
    int init, init_ci, data, lod, wrap, load, palette_init, palette_data, palette_load;
    const struct fake_texture *loaded[8];
    const struct fake_palette *loaded_palette;
    uint32_t palette_name;
};

extern struct fake_calls fake;
