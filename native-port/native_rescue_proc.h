#ifndef FE10_NATIVE_RESCUE_PROC_H
#define FE10_NATIVE_RESCUE_PROC_H

#include "proc_layout.h"

typedef struct RescueProc {
    unsigned char prefix[FE10_PROC_PAYLOAD_OFFSET + 0x24];
    void *a;
    void *b;
    void *c;
} RescueProc;

#endif
