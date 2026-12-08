#ifndef FE10_NATIVE_ITEM_POOL_H
#define FE10_NATIVE_ITEM_POOL_H

#include "native_item_slot_storage.h"

typedef struct NativeItemSpan {
    int count;
    NativeItemSlot *slots;
} NativeItemSpan;

typedef struct NativeItemArray16 {
    NativeItemSpan span;
    NativeItemSlot slots[16];
} NativeItemArray16;

#ifdef __cplusplus
extern "C" {
#endif
int *fn_80111B34(void *);
int *fn_80111C24(void *, int);
#ifdef __cplusplus
}
#endif

static inline void fe10_destroy_item_slots(NativeItemSlot *slots, unsigned count) {
    while (count != 0) {
        fn_80111C24(&slots[--count], -1);
    }
}

#endif
