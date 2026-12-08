#ifndef FE10_NATIVE_UNIT_ANIMATION_PROC_H
#define FE10_NATIVE_UNIT_ANIMATION_PROC_H

#include "game/rE_800E5DE4/mapunit.h"
#include "proc_layout.h"

typedef union PSlot {
    s32 i;
    u32 u;
    f32 f;
    u16 h;
    GXColor c;
    void *p;
    MapUnit *m;
} PSlot;

typedef struct UProc {
    u8 pad0[FE10_PROC_PAYLOAD_OFFSET];
    MapUnit *unit;
    PSlot s34, s38, s3C, s40, s44, s48, s4C, s50;
} UProc;

typedef struct R0C70 {
    u8 pad[FE10_PROC_PAYLOAD_OFFSET];
    MapUnit *u, *q;
    s32 x0, y0, x1, y1;
    u8 b48;
    u8 pad49[3];
    void (*cb)(void *);
    void *arg;
    u8 b54, b55;
} R0C70;

typedef struct Climb {
    u8 pad[FE10_PROC_PAYLOAD_OFFSET];
    MapUnit *u;
    s16 dir, x0, y0, x1, y1;
    u8 pad3E[2];
    f32 z0, z1;
    u8 pad48[0x18];
    f32 f60;
    u8 pad64[2];
    s16 dur;
    u8 pad68[2];
    s8 anim;
    u8 b6B, fast;
} Climb;

#endif
