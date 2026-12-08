#ifndef FE10_NATIVE_DOL_DATA_H
#define FE10_NATIVE_DOL_DATA_H

#include <stddef.h>
#include <stdint.h>

typedef struct Fe10DolData {
    unsigned char *storage;
    uint32_t capacity;
    uint32_t first_copy;
    uint32_t copy_count;
} Fe10DolData;

enum {
    FE10_DOL_VIRTUAL_MEMBER = 0,
    FE10_DOL_WII_ADDRESS = 9,
    FE10_DOL_PROC_WORD = 10,
};

typedef struct Fe10DolCopy {
    uint32_t offset;
    uint32_t destination;
    uint32_t size;
    unsigned char encoding;
} Fe10DolCopy;

typedef struct Fe10DolAddress {
    uint32_t address;
    unsigned char *storage;
} Fe10DolAddress;

#ifdef __cplusplus
extern "C" {
#endif

extern const Fe10DolData fe10_dol_data[];
extern const Fe10DolCopy fe10_dol_copies[];
extern const Fe10DolAddress fe10_dol_addresses[];
extern const size_t fe10_dol_address_count;
extern const unsigned char *const fe10_dol_packed_slots[];
extern const size_t fe10_dol_packed_slot_count;
extern const size_t fe10_dol_data_count;
extern const uint32_t fe10_dol_file_size;
extern const unsigned char fe10_dol_sha1[20];
void *fe10_dol_native_address(uint32_t address);

#ifdef __cplusplus
}
#endif

#endif
