#ifndef FE10_NATIVE_ACTOR_LAYOUT_H
#define FE10_NATIVE_ACTOR_LAYOUT_H

#include "actor_fields.h"

typedef struct GColor {
    unsigned char r, g, b, a;
} GColor;

typedef struct GKey {
    unsigned short id;
    short val;
} GKey;

/* In-memory actor. Offsets in Wii files and in the original runtime are not
 * used to address these fields on the host. */
struct GActor {
    unsigned int flags;
    GActor *parent;
    GColor color;
    unsigned char xC[4];
    unsigned char x10[0x30];
    struct GModel *model;
    struct GRes44 *x44;
    struct GRes48 *x48;
    void *x4C;
    struct GRes50 *x50;
    unsigned int x54;
    float x58;
    float scale;
    struct Mtx30 *x60;
    void *x64;
    unsigned char *x68;
    unsigned char *x6C;
    unsigned char *x70;
    GActor *child;
    float x78;
    struct GChildList *children;
    unsigned char x80;
    signed char x81;
    unsigned char x82;
    unsigned char x83;
    unsigned int x84;
    const struct NativeItemSlot *x88;
    GKey keys[4];
};

#endif
