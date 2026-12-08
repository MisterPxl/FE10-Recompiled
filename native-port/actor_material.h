#ifndef FE10_NATIVE_ACTOR_MATERIAL_H
#define FE10_NATIVE_ACTOR_MATERIAL_H

#include "actor_fields.h"

typedef struct GMatLayer {
    unsigned short flags;
    unsigned char stage;
    unsigned char type;
    unsigned char data[0x1C - 4];
} GMatLayer;

typedef struct GMaterial GMaterial;
typedef void (*GMaterialHook)(GActor *, void *, GMaterial *, void *);

typedef struct GMatHook {
    unsigned char type;
    unsigned char padding[3];
    GMaterialHook func;
} GMatHook;

/* Runtime material record. The names and flags used to find the material
 * belong to the same entry as its layers and draw hooks. */
struct GMaterial {
    char *name;
    unsigned short x4;
    unsigned char nLayers, flags;
    unsigned char r, g, b, xB;
    unsigned char xC, xD, xE, xF[4], x13;
    GMatLayer *layers;
    GMatHook *hooks;
};

/* This is the runtime view used by the actor's material lookup and trails. */
typedef struct GRes48 {
    unsigned char x0[0x34];
    GMaterial *entries;
    unsigned char x38[0x48 - 0x38];
    void *x48;
    unsigned short x4C, x4E;
    unsigned char x50[4];
    unsigned short entryCount;
} GRes48;

struct NativeItemSlot;

#ifdef __cplusplus
extern "C" {
#endif

int fn_80014E24(struct GRes48 *, const char *, void *, int);
void fn_800148C0(GMaterial *, void *, unsigned char);
void fn_800149F4(GMaterial *, void *);
void fn_8010830C(GActor *, void *, GMaterial *, void *);
void fn_80108618(GActor *, const struct NativeItemSlot *);

#ifdef __cplusplus
}
#endif

#endif
