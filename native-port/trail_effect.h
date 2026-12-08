#ifndef FE10_NATIVE_TRAIL_EFFECT_H
#define FE10_NATIVE_TRAIL_EFFECT_H

#include "proc_layout.h"

typedef struct TrailColor {
    unsigned char r, g, b, a;
} TrailColor;

typedef struct TrailEffect {
    unsigned char pad[FE10_PROC_PAYLOAD_OFFSET];
    void *arch;
    void *tex;
    TrailColor c0, c1;
    void *segs;
    void *verts;
    unsigned short head, x4A, count, cap;
    unsigned char flags, pad51, sub, x53, x54, fade;
    short speed;
    char name0[8], name1[8];
} TrailEffect;

#endif
