#ifndef FE10_NATIVE_RESOURCE_TABLE_H
#define FE10_NATIVE_RESOURCE_TABLE_H

struct ItemRec;

static inline const char* fe10_resource_name(const void* packed_slot)
{
    return static_cast<const char*>(fe10_p32(fe10_ld32(packed_slot)));
}

static inline void fe10_relocate_resource_name(void* packed_slot, void* (*find_resource)(const char*))
{
    const char* name = fe10_resource_name(packed_slot);
    fe10_st32(packed_slot, fe10_c32(find_resource(name)));
}

#endif
