#ifndef FE10_NATIVE_MAP_DECOR_H
#define FE10_NATIVE_MAP_DECOR_H

#include "actor_layout.h"

typedef struct MapGroup {
    const char *name;
    GActor actor;
    float xA0, xA4, xA8, xAC, xB0, xB4;
    unsigned int flags;
    unsigned char xBC, xBD;
} MapGroup;

#ifdef __cplusplus
extern "C" {
#endif
unsigned char *fn_801C9FC4(MapGroup *group, unsigned char *stream, const char *path);
#ifdef __cplusplus
}
#endif

#endif
