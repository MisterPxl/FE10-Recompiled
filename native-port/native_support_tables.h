#ifndef FE10_NATIVE_SUPPORT_TABLES_H
#define FE10_NATIVE_SUPPORT_TABLES_H

#include "pointer_slots.h"

/* ISBIN relocation keeps four-byte big-endian window offsets for strings
 * and characters. The support link inside Person uses host byte order. */
struct SupportArchiveReference {
    unsigned char address[4];

    void* get() const { return fe10_native_ptr32_decode(fe10_ld32(address)); }
    const char* text() const { return static_cast<const char*>(get()); }
    void set(const void* value) { fe10_st32(address, fe10_native_ptr32_encode(value)); }
};

struct NativeCharacterPair {
    SupportArchiveReference a, b;
    unsigned char c, d, reserved[2];
};

struct SupItem {
    SupportArchiveReference pid;
    unsigned char flag, val, reserved[2];
};

struct SupData {
    SupportArchiveReference pid;
    unsigned char count_be[4];

    unsigned int count() const { return fe10_ld32(count_be); }
    SupItem* items() { return reinterpret_cast<SupItem*>(this + 1); }
};

typedef char SupportPairRecordSize[sizeof(NativeCharacterPair) == 12 ? 1 : -1];
typedef char SupportItemRecordSize[sizeof(SupItem) == 8 ? 1 : -1];
typedef char SupportGroupHeaderSize[sizeof(SupData) == 8 ? 1 : -1];

static inline SupData* fe10_native_person_support(const void* person) {
    return person ? static_cast<SupData*>(fe10_native_ptr32_load(static_cast<const unsigned char*>(person) + 0xdc)) : 0;
}

static inline unsigned short fe10_native_support_person_id(const void* person) {
    unsigned short id = 0;
    if (person) __builtin_memcpy(&id, static_cast<const unsigned char*>(person) + 0x1c, sizeof(id));
    return id;
}

#endif
