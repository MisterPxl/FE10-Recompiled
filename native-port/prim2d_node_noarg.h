#ifndef FE10_NATIVE_PRIM2D_NODE_NOARG_H
#define FE10_NATIVE_PRIM2D_NODE_NOARG_H

typedef void (*Fe10Prim2dNodeNoArg)(void);

#ifdef __cplusplus
extern "C" {
#endif
void fe10_prim2d_set_noarg_before_draw(Fe10Prim2dNodeNoArg callback);
#ifdef __cplusplus
}
#endif

enum { FE10_PRIM2D_NODE_KEY_BYTES = 0x80,
       FE10_PRIM2D_NODE_BYTES = FE10_PRIM2D_NODE_KEY_BYTES + sizeof(Fe10Prim2dNodeNoArg) };

static inline Fe10Prim2dNodeNoArg fe10_prim2d_node_noarg(const unsigned char *node) {
    Fe10Prim2dNodeNoArg callback;
    __builtin_memcpy(&callback, node + FE10_PRIM2D_NODE_KEY_BYTES, sizeof(callback));
    return callback;
}

static inline void fe10_prim2d_node_set_noarg(unsigned char *node, Fe10Prim2dNodeNoArg callback) {
    __builtin_memcpy(node + FE10_PRIM2D_NODE_KEY_BYTES, &callback, sizeof(callback));
}

#endif
