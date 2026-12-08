#ifndef FE10_NATIVE_DELAY_PROC_H
#define FE10_NATIVE_DELAY_PROC_H

#include "proc_layout.h"

struct NativeDelayProc;
typedef void (*Fe10DelayCallback)(void*, NativeDelayProc*);

struct NativeDelayProc {
    unsigned char header[FE10_PROC_PAYLOAD_OFFSET];
    Fe10DelayCallback callback;
    void* context;
    int remaining;
};

extern "C" NativeDelayProc* fn_801772EC(Fe10DelayCallback, void*, int, void*);

#endif
