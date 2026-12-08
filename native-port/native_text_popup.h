#ifndef FE10_NATIVE_TEXT_POPUP_H
#define FE10_NATIVE_TEXT_POPUP_H

#include "game/rE_800E5DE4/types.h"
#include "proc_layout.h"

/* Message process and the numeric popup share the same draw fields. */
typedef struct MsgProc {
    unsigned char header[FE10_PROC_PAYLOAD_OFFSET];
    void *font;
    Vec pos;
    unsigned char pad40[8];
    f32 offY;
    s32 timer;
    s32 alpha;
    s32 width;
    s32 unk58;
    unsigned char pad5C[4];
    unsigned char unk60;
} MsgProc;

#endif
