#ifndef FE10_NATIVE_GAUGE_FADE_PROC_H
#define FE10_NATIVE_GAUGE_FADE_PROC_H

#include "proc_layout.h"

struct Handle;

typedef struct GaugeProc {
    unsigned char header[FE10_PROC_PAYLOAD_OFFSET];
    struct Handle* handle;
    int elapsed;
    int duration;
    unsigned char reserved[4];
    float from;
    float to;
} GaugeProc;

#endif
