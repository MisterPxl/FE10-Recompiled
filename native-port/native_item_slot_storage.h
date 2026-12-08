#ifndef FE10_NATIVE_ITEM_SLOT_STORAGE_H
#define FE10_NATIVE_ITEM_SLOT_STORAGE_H

/* Item-slot constructors use the native pointer and retain the trailing bytes. */
typedef struct NativeItemSlot {
    void *item;
    unsigned char uses;
    unsigned char rest[0x28 - 5];
} NativeItemSlot;

#endif
