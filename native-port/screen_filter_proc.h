#ifndef FE10_NATIVE_SCREEN_FILTER_PROC_H
#define FE10_NATIVE_SCREEN_FILTER_PROC_H

#include "proc_layout.h"

typedef struct ScreenFilterColor {
    unsigned char r, g, b, a;
} ScreenFilterColor;

typedef struct ScreenFilter {
    unsigned char *base;
    int a, b, c, d;
    int w14, w18, w1C, w20;
    unsigned char mode, a1, a2, n;
    short x28;
    unsigned char x2a;
    ScreenFilterColor col;
} ScreenFilter;

typedef struct ScreenFilterProc {
    unsigned char header[FE10_PROC_PAYLOAD_OFFSET];
    ScreenFilter *f;
    unsigned short t, dur, from, to, mode;
    short wait;
    unsigned char owns_display;
} ScreenFilterProc;

#endif
