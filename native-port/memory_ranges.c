#include "memory_ranges.h"

struct memory_range {
    __UINTPTR_TYPE__ base;
    __SIZE_TYPE__ size;
};

static struct memory_range mem1;
static struct memory_range mem2;
static void *(*dol_ui_decode)(const void *, __UINT32_TYPE__);

void fe10_native_memory_set_dol_ui_lookup(void *(*decode)(const void *, __UINT32_TYPE__))
{
    dol_ui_decode = decode;
}

void *fe10_native_ui_decode(const void *slot, __UINT32_TYPE__ address)
{
    void *target = dol_ui_decode ? dol_ui_decode(slot, address) : 0;
    return target ? target : fe10_native_archive_decode(address);
}

void fe10_native_memory_set_ranges(const void *first, __SIZE_TYPE__ first_size,
                                   const void *second, __SIZE_TYPE__ second_size)
{
    mem1 = (struct memory_range){(__UINTPTR_TYPE__)first, first_size};
    mem2 = (struct memory_range){(__UINTPTR_TYPE__)second, second_size};
}

static int contains(struct memory_range range, __UINTPTR_TYPE__ address)
{
    return range.base != 0 && address >= range.base && address - range.base < range.size;
}

int fe10_native_memory_contains(__UINTPTR_TYPE__ address)
{
    return contains(mem1, address) || contains(mem2, address);
}

int fe10_native_archive_is_mem2(__UINT32_TYPE__ address)
{
    return (address & 0xF0000000U) == 0x90000000U;
}

__UINT32_TYPE__ fe10_native_archive_encode(const void *pointer)
{
    __UINTPTR_TYPE__ address = (__UINTPTR_TYPE__)pointer;
    if (!pointer)
        return 0;
    if (contains(mem1, address) && address - mem1.base < 0x01800000U)
        return 0x80000000U + (__UINT32_TYPE__)(address - mem1.base);
    if (contains(mem2, address) && address - mem2.base < 0x08000000U)
        return 0x90000000U + (__UINT32_TYPE__)(address - mem2.base);
    __builtin_trap();
}

void *fe10_native_archive_decode(__UINT32_TYPE__ address)
{
    if (!address)
        return 0;
    int in_mem2 = fe10_native_archive_is_mem2(address);
    struct memory_range range = in_mem2 ? mem2 : mem1;
    __UINT32_TYPE__ base = in_mem2 ? 0x90000000U : 0x80000000U;
    __UINT32_TYPE__ limit = in_mem2 ? 0x08000000U : 0x01800000U;
    __UINT32_TYPE__ offset = address - base;
    if (!range.base || offset >= limit || offset >= range.size)
        __builtin_trap();
    return (unsigned char *)range.base + offset;
}

__UINT32_TYPE__ fe10_native_archive_add(__UINT32_TYPE__ address, __UINT32_TYPE__ displacement)
{
    if (!address || displacement > __UINT32_MAX__ - address)
        __builtin_trap();
    (void)fe10_native_archive_decode(address);
    __UINT32_TYPE__ result = address + displacement;
    if (fe10_native_archive_is_mem2(result) != fe10_native_archive_is_mem2(address))
        __builtin_trap();
    (void)fe10_native_archive_decode(result);
    return result;
}
