#ifndef FE10_NATIVE_PRIM2D_NODE_SCISSOR_H
#define FE10_NATIVE_PRIM2D_NODE_SCISSOR_H

#include "prim2d_node_noarg.h"

#ifdef __cplusplus
extern "C" {
#endif

/* Bounds contain x0/y0/x1/y1. A scissor rect contains x/y/width/height. */
void fe10_prim2d_set_clip_rect(const void *bounds);
void fe10_prim2d_set_scissor_rect(const void *rect);
void fe10_prim2d_set_scissor_area(int x, int y, int width, int height);

#ifdef __cplusplus
}
#endif

enum Fe10Prim2dScissorKind {
    FE10_PRIM2D_NO_SCISSOR,
    FE10_PRIM2D_CLIP_BOUNDS,
    FE10_PRIM2D_SCISSOR_RECT
};

struct Fe10Prim2dNodeScissor {
    int kind;
    int coords[4];
};

enum { FE10_PRIM2D_NODE_WITH_SCISSOR = FE10_PRIM2D_NODE_BYTES + sizeof(struct Fe10Prim2dNodeScissor) };

#ifdef __cplusplus
static inline Fe10Prim2dNodeScissor fe10_prim2d_node_scissor(const unsigned char *node) {
    Fe10Prim2dNodeScissor scissor;
    __builtin_memcpy(&scissor, node + FE10_PRIM2D_NODE_BYTES, sizeof(scissor));
    return scissor;
}

static inline void fe10_prim2d_node_set_scissor(unsigned char *node,
                                              const Fe10Prim2dNodeScissor& scissor) {
    __builtin_memcpy(node + FE10_PRIM2D_NODE_BYTES, &scissor, sizeof(scissor));
}
#endif

#endif
