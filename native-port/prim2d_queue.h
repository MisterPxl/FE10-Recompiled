#ifndef FE10_NATIVE_PRIM2D_QUEUE_H
#define FE10_NATIVE_PRIM2D_QUEUE_H

#include "native_render_color.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef void (*Prim2dCallback)(void *);
typedef void (*Prim2dColoredCallback)(void *, fe10_rgba *, int, int, float);

void fn_80080910(Prim2dCallback callback, void *argument);
void fn_80080928(Prim2dColoredCallback callback, void *argument);

#ifdef __cplusplus
}

extern "C++" {
template<void (*Draw)()>
static void prim2d_draw_without_argument(void *) {
    Draw();
}
}
#endif

#endif
