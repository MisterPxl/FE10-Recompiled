#ifndef FE10_NATIVE_UNIT_ANIMATION_LOOKUP_H
#define FE10_NATIVE_UNIT_ANIMATION_LOOKUP_H

#include "proc_layout.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef struct Proc Proc;
typedef struct Probe { unsigned char prefix[0x30]; void* a; } Probe;

Proc* fn_800893E4(void* script, Proc* (*callback)(Proc*, void*), void* context);
Proc* fn_80104A70(Proc* candidate, void* context);
Proc* fn_80104AA4(Proc* candidate, void* context);

static inline int fe10_animation_probe_matches(const Proc* candidate, const Probe* probe)
{
    const void* unit;
    __builtin_memcpy(&unit, (const unsigned char*)candidate + FE10_PROC_PAYLOAD_OFFSET, sizeof(unit));
    return unit == probe->a;
}

#ifdef __cplusplus
}
#endif

#endif
