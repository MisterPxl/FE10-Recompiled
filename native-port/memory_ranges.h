#ifndef FE10_NATIVE_MEMORY_RANGES_H
#define FE10_NATIVE_MEMORY_RANGES_H

#ifdef __cplusplus
extern "C" {
#endif

/* Register the host mappings backing the original game's two memory regions before starting the game. */
void fe10_native_memory_set_ranges(const void *mem1, __SIZE_TYPE__ mem1_size,
                                   const void *mem2, __SIZE_TYPE__ mem2_size);

/* The DOL loader may resolve known slots in packed UI tables to native storage. */
void fe10_native_memory_set_dol_ui_lookup(void *(*decode)(const void *, __UINT32_TYPE__));
void *fe10_native_ui_decode(const void *slot, __UINT32_TYPE__ address);

/* Tests membership in a registered host range. The supplied address has already been decoded to host width. */
int fe10_native_memory_contains(__UINTPTR_TYPE__ address);

/* Archive words use Wii virtual addresses so the region tag survives a round trip. */
__UINT32_TYPE__ fe10_native_archive_encode(const void *pointer);
void *fe10_native_archive_decode(__UINT32_TYPE__ address);
__UINT32_TYPE__ fe10_native_archive_add(__UINT32_TYPE__ address, __UINT32_TYPE__ displacement);
int fe10_native_archive_is_mem2(__UINT32_TYPE__ address);

#ifdef __cplusplus
}
#endif

#endif
