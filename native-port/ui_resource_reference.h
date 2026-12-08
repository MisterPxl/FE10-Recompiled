#ifndef FE10_NATIVE_UI_RESOURCE_REFERENCE_H
#define FE10_NATIVE_UI_RESOURCE_REFERENCE_H

#include "memory_ranges.h"

/* Original .data UI tables retain their big-endian Wii address words. */
static inline char *fe10_native_ui_resource_reference(const void *table, unsigned int offset)
{
    const unsigned char *slot = (const unsigned char *)table + offset;
    return (char *)fe10_native_ui_decode(slot, fe10_ld32(slot));
}

static inline char *fe10_native_scene_reference(const void *scene, unsigned int offset)
{
    const void *table;
    __builtin_memcpy(&table, (const unsigned char *)scene + 0x88, sizeof(table));
    return table ? fe10_native_ui_resource_reference(table, offset) : 0;
}

#endif
