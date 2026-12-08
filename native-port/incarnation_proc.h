#ifndef FE10_NATIVE_INCARNATION_PROC_H
#define FE10_NATIVE_INCARNATION_PROC_H

#include "proc_layout.h"

struct MapUnit;
struct ModelProc;

typedef struct IncarnationProc {
    unsigned char header[FE10_PROC_PAYLOAD_OFFSET];
    struct MapUnit *u;
    unsigned char b34, b35, b36;
} IncarnationProc;

#ifdef __cplusplus
extern "C" {
#endif
void fe10_native_set_incarnation_callbacks(struct ModelProc *model);
void fn_80101EEC(struct ModelProc *model);
void fn_80102030(struct ModelProc *model);
#ifdef __cplusplus
}
#endif

#endif
