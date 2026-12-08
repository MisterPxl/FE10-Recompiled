#ifndef FE10_NATIVE_WINDOW_PROC_H
#define FE10_NATIVE_WINDOW_PROC_H

#include "proc_layout.h"

enum { FE10_PROC_SLEEP_OFFSET = FE10_PROC_PAYLOAD_OFFSET - 8 };

struct Layout;

struct WinProc {
    unsigned char beforeSleep[FE10_PROC_SLEEP_OFFSET];
    short sleep;
    unsigned char afterSleep[6];
    Layout* l;
    float frames, rate, cur;
    float x, y, z, w, h, sx, sy, rot;
    void* fence;
    unsigned char alpha, b65;
};

struct FadeProc {
    unsigned char header[FE10_PROC_PAYLOAD_OFFSET];
    WinProc* win;
    int t, d, from, to;
};

struct TweenProc {
    unsigned char beforeParent[FE10_PROC_PARENT_OFFSET];
    WinProc* parent;
    unsigned char afterParent[FE10_PROC_PAYLOAD_OFFSET - FE10_PROC_PARENT_OFFSET - sizeof(void*)];
    WinProc* win;
    unsigned char k, type, pad36[2];
    float t, dur, from, to;
};

#endif
