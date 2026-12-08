#ifndef FE10_NATIVE_CAMERA_RING_PROC_H
#define FE10_NATIVE_CAMERA_RING_PROC_H

#include "native_render_color.h"
#include "proc_layout.h"

typedef struct CameraRingProc {
    unsigned char header[FE10_PROC_PAYLOAD_OFFSET];
    int x;
    int y;
    int radius;
    int frame;
    int duration;
    fe10_rgba color;
} CameraRingProc;

#endif
