#include "dol_data.h"
#include "memory_ranges.h"

#include <windows.h>
#include <bcrypt.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int matches_dol(unsigned char *image)
{
    BCRYPT_ALG_HANDLE algorithm;
    unsigned char digest[sizeof(fe10_dol_sha1)];
    if (!BCRYPT_SUCCESS(BCryptOpenAlgorithmProvider(&algorithm, BCRYPT_SHA1_ALGORITHM, NULL, 0))) {
        return 0;
    }

    DWORD size, returned;
    int matches = 0;
    if (BCRYPT_SUCCESS(BCryptGetProperty(algorithm, BCRYPT_OBJECT_LENGTH, (PUCHAR)&size,
                                         sizeof(size), &returned, 0))) {
        unsigned char *buffer = malloc(size);
        BCRYPT_HASH_HANDLE hash;
        if (buffer && BCRYPT_SUCCESS(BCryptCreateHash(algorithm, &hash, buffer, size, NULL, 0, 0))) {
            matches = BCRYPT_SUCCESS(BCryptHashData(hash, image, fe10_dol_file_size, 0)) &&
                      BCRYPT_SUCCESS(BCryptFinishHash(hash, digest, sizeof(digest), 0)) &&
                      memcmp(digest, fe10_dol_sha1, sizeof(digest)) == 0;
            BCryptDestroyHash(hash);
        }
        free(buffer);
    }
    BCryptCloseAlgorithmProvider(algorithm, 0);
    return matches;
}

static unsigned char *read_dol(const wchar_t *path)
{
    FILE *file = _wfopen(path, L"rb");
    if (!file) return NULL;

    unsigned char *image = malloc(fe10_dol_file_size);
    if (image && (fread(image, 1, fe10_dol_file_size, file) != fe10_dol_file_size ||
                  fgetc(file) != EOF || ferror(file) || !matches_dol(image))) {
        free(image);
        image = NULL;
    }
    fclose(file);
    return image;
}

static uint32_t read_be32(const unsigned char *source)
{
    return (uint32_t)source[0] << 24 | (uint32_t)source[1] << 16 | (uint32_t)source[2] << 8 | source[3];
}

void *fe10_dol_native_address(uint32_t address)
{
    size_t first = 0, end = fe10_dol_address_count;
    while (first < end) {
        size_t mid = first + (end - first) / 2;
        if (fe10_dol_addresses[mid].address < address) first = mid + 1;
        else end = mid;
    }
    return first < fe10_dol_address_count && fe10_dol_addresses[first].address == address
           ? fe10_dol_addresses[first].storage : NULL;
}

static void *decode_dol_ui_slot(const void *slot, uint32_t address)
{
    for (size_t index = 0; index < fe10_dol_packed_slot_count; ++index) {
        if (fe10_dol_packed_slots[index] == slot) return fe10_dol_native_address(address);
    }
    return NULL;
}

static void copy_data(unsigned char *dest, const unsigned char *source, const Fe10DolCopy *copy)
{
    const unsigned int width = copy->encoding;
    if (width == FE10_DOL_VIRTUAL_MEMBER) {
        /* Wii vtables include two header words. The Itanium address point starts at slot zero. */
        uint32_t offset = read_be32(source + 4);
        uint64_t member[2] = {(uint64_t)(offset - 8) * 2 + 1, 0};
        memcpy(dest, member, sizeof(member));
    } else if (width == FE10_DOL_WII_ADDRESS) {
        void *target = fe10_dol_native_address(read_be32(source));
        if (!target) {
            fputs("FE10 DOL relocation has no native target.\n", stderr);
            exit(EXIT_FAILURE);
        }
        memcpy(dest, &target, sizeof(target));
    } else if (width == FE10_DOL_PROC_WORD) {
        uint64_t word = read_be32(source);
        memcpy(dest, &word, sizeof(word));
    } else if (width == 1) {
        memcpy(dest, source, copy->size);
    } else {
        for (uint32_t word = 0; word < copy->size; word += width) {
            for (uint32_t byte = 0; byte < width; ++byte) {
                dest[word + byte] = source[word + width - 1 - byte];
            }
        }
    }
}

static void initialize_data(const unsigned char *image)
{
    for (size_t index = 0; index < fe10_dol_data_count; ++index) {
        const Fe10DolData *entry = &fe10_dol_data[index];
        for (uint32_t index = 0; index < entry->copy_count; ++index) {
            const Fe10DolCopy *copy = &fe10_dol_copies[entry->first_copy + index];
            copy_data(entry->storage + copy->destination, image + copy->offset, copy);
        }
    }
}

/* The MinGW CRT runs this before ordinary static constructors and main. */
__attribute__((constructor(101)))
static void load_dol_data(void)
{
    const wchar_t *path = _wgetenv(L"FE10_DOL");
    if (!path || !*path) path = L"main.dol";

    unsigned char *image = read_dol(path);
    if (!image) {
        fwprintf(stderr, L"FE10 requires the original RFEE01 revision 1 DOL. "
                         L"Check the FE10_DOL path: %ls\n", path);
        exit(EXIT_FAILURE);
    }

    initialize_data(image);
    if (fe10_dol_packed_slot_count) {
        fe10_native_memory_set_dol_ui_lookup(decode_dol_ui_slot);
    }
    free(image);
}
