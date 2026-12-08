#ifndef FE10_NATIVE_MAP_QUAKE_H
#define FE10_NATIVE_MAP_QUAKE_H

#include "proc_layout.h"

struct QuakeProc {
    unsigned char header[FE10_PROC_PAYLOAD_OFFSET];
    int count;
    unsigned int angle;
    int period, t;
    float amp;
    void* cam;
};

#endif
