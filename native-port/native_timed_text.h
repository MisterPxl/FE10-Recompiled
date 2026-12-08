#ifndef FE10_NATIVE_TIMED_TEXT_H
#define FE10_NATIVE_TIMED_TEXT_H

#include "proc_layout.h"

typedef struct Fe10TimedTextProc {
    unsigned char header[FE10_PROC_PAYLOAD_OFFSET];
    signed char id;
    unsigned char state, alpha, x33;
    short t, fadeIn, wait, fadeOut, x, y;
    unsigned char pad40[4];
    const char* text;
    unsigned char x48;
} Fe10TimedTextProc;

#ifdef __cplusplus
extern "C" {
#endif

void fn_80074718(int x, int y, const char* message);
void fn_801ADA54(short x, short y, const char* message, int fade, int wait);
void fn_801ADB38(short x, short y, unsigned char mode, const char* message, int fade,
                int wait, int out, void* parent);
void fn_801ADC34(signed char id, short x, short y, const char* message, int fade, void* parent);

#ifdef __cplusplus
}
#endif

#endif
