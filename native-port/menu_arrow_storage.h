#ifndef FE10_NATIVE_MENU_ARROW_STORAGE_H
#define FE10_NATIVE_MENU_ARROW_STORAGE_H

#include "pointer_slots.h"

enum { FE10_ARROW_MODEL = 0x30, FE10_ARROW_TEXTURE = 0x34 };

#ifdef __cplusplus
extern "C" {
#endif
void *fn_801795E8(void *arrow, int deleting);
void fe10_native_arrow_display(void *model, float x, float y, short priority,
                               float scale, unsigned char alpha, const unsigned char color[4]);
#ifdef __cplusplus
}
#endif

#endif
