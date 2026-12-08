#include "pointer_slots.h"

static unsigned char *window;
static __SIZE_TYPE__ window_size;

int fe10_native_ptr32_set_window(void *base, __SIZE_TYPE__ size)
{
    __UINTPTR_TYPE__ address = (__UINTPTR_TYPE__)base;
    if (!base || size < 2 || size - 1 > __UINT32_MAX__ || size - 1 > __UINTPTR_MAX__ - address)
        return 0;
    window = base;
    window_size = size;
    return 1;
}

__UINT32_TYPE__ fe10_native_ptr32_encode(const void *pointer)
{
    if (!pointer)
        return 0;
    __UINTPTR_TYPE__ address = (__UINTPTR_TYPE__)pointer;
    __UINTPTR_TYPE__ base = (__UINTPTR_TYPE__)window;
    if (!window || address <= base || address - base >= window_size)
        __builtin_trap();
    return (__UINT32_TYPE__)(address - base);
}

void *fe10_native_ptr32_decode(__UINT32_TYPE__ offset)
{
    if (!offset)
        return 0;
    if (!window || offset >= window_size)
        __builtin_trap();
    return window + offset;
}

void *fe10_native_ptr32_load(const void *slot)
{
    __UINT32_TYPE__ offset;
    __builtin_memcpy(&offset, slot, sizeof(offset));
    return fe10_native_ptr32_decode(offset);
}

void fe10_native_ptr32_store(void *slot, const void *pointer)
{
    __UINT32_TYPE__ offset = fe10_native_ptr32_encode(pointer);
    __builtin_memcpy(slot, &offset, sizeof(offset));
}

