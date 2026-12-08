#ifndef FE10_NATIVE_CURSOR_REF_H
#define FE10_NATIVE_CURSOR_REF_H

#include "pointer_slots.h"

struct Unit;

/* These records are eight bytes apart in GameData. The first word is a native
 * pointer-window offset. The serialized form uses an eight-bit unit number. */
typedef struct CursorRef {
    unsigned int unit;
    unsigned char b4, b5;
    signed char x, y;
} CursorRef;

typedef char Fe10CursorRefSize[sizeof(CursorRef) == 8 ? 1 : -1];

static inline struct Unit* fe10_native_cursor_unit(const CursorRef* record) {
    return record ? (struct Unit*)fe10_native_ptr32_load(&record->unit) : 0;
}

static inline void fe10_native_cursor_set_unit(CursorRef* record, const struct Unit* unit) {
    fe10_native_ptr32_store(&record->unit, unit);
}

#ifdef __cplusplus
extern "C" {
#endif

unsigned char fe10_native_cursor_unit_id(const CursorRef* record);
void fe10_native_cursor_restore_unit(CursorRef* record, unsigned char id);

#ifdef __cplusplus
}
#endif

#endif
