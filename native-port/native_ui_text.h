#ifndef FE10_NATIVE_UI_TEXT_H
#define FE10_NATIVE_UI_TEXT_H

#include "native_render_color.h"

#ifdef __cplusplus
extern "C" {
#endif

int fn_800CB0FC(float scale, int font);
int fn_800CABA0(float scale, const void *text, int font);
void fn_800CB3A8(float scale, float extra, int x, int y, int color, int shadow,
                 int outline, const char *format, ...);
void fn_80080508(fe10_rgba color);

#ifdef __cplusplus
}
#endif

#endif
