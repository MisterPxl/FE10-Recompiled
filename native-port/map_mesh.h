#ifndef FE10_NATIVE_MAP_MESH_H
#define FE10_NATIVE_MAP_MESH_H

#include "map_decor.h"

/* A mesh references its shared decor definition and owns a second actor. */
typedef struct Mesh {
    unsigned char flags;
    signed char tx, ty;
    unsigned char pad3;
    signed char x0, y0, x1, y1;
    short x8, xA;
    float xC;
    MapGroup *group;
    GActor actor;
    float minx, miny, minz;
    float maxx, maxy, maxz;
    struct Mesh *next;
    unsigned char xCC, xCD;
    signed char xCE, xCF;
} Mesh;

#ifdef __cplusplus
extern "C" {
#endif
MapGroup *fe10_native_map_group_at(unsigned int index);
unsigned char fe10_native_map_variant(void);
void *fe10_native_map_x7c(void);
#ifdef __cplusplus
}
#endif

#endif
