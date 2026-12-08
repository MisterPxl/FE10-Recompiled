#ifndef FE10_NATIVE_POINTER_SLOTS_H
#define FE10_NATIVE_POINTER_SLOTS_H

#ifdef __cplusplus
extern "C" {
#endif

/* Register the native window before using slots. Its first byte is reserved for offset zero (null). */
int fe10_native_ptr32_set_window(void *base, __SIZE_TYPE__ size);

/* Host-order offsets in runtime fields. Invalid non-null addresses or offsets trap. */
__UINT32_TYPE__ fe10_native_ptr32_encode(const void *pointer);
void *fe10_native_ptr32_decode(__UINT32_TYPE__ offset);
void *fe10_native_ptr32_load(const void *slot);
void fe10_native_ptr32_store(void *slot, const void *pointer);

#ifdef __cplusplus
}
#endif

#endif
