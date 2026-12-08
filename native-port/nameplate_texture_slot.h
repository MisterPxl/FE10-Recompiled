#ifndef FE10_NATIVE_NAMEPLATE_TEXTURE_SLOT_H
#define FE10_NATIVE_NAMEPLATE_TEXTURE_SLOT_H

#include "pointer_slots.h"

static inline void *fe10_native_nameplate_texture(const void *process)
{
    return fe10_native_ptr32_load((const unsigned char *)process + 0x60);
}

static inline void fe10_native_nameplate_set_texture(void *process, void *texture)
{
    fe10_native_ptr32_store((unsigned char *)process + 0x60, texture);
}

#endif
