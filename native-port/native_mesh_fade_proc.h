#ifndef FE10_NATIVE_MESH_FADE_PROC_H
#define FE10_NATIVE_MESH_FADE_PROC_H

#include "proc_layout.h"

typedef struct MeshFadeProc {
    unsigned char header[FE10_PROC_PAYLOAD_OFFSET];
    unsigned int mesh_slot;
    int elapsed;
    int duration;
    unsigned char from;
    unsigned char to;
    unsigned char reserved[2];
} MeshFadeProc;

#endif
