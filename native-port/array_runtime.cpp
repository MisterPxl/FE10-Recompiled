#include "array_runtime.h"

#include <cstring>

static_assert(sizeof(unsigned int) == 4);
// The legacy callers pass callback addresses and use the Windows x64 calling convention.
using ArrayCallback = void (*)(void *, int);

extern "C" void fn_8028C0D0(void *elements, void *dtor, unsigned int stride, unsigned int count)
{
    auto *first = static_cast<unsigned char *>(elements);
    auto destroy = reinterpret_cast<ArrayCallback>(dtor);
    while (count)
        destroy(first + static_cast<size_t>(--count) * stride, -1);
}

extern "C" void fn_8028BFD8(void *elements, void *ctor, void *dtor, unsigned int stride, unsigned int count)
{
    auto *first = static_cast<unsigned char *>(elements);
    auto construct = reinterpret_cast<ArrayCallback>(ctor);
    unsigned int complete = 0;
    try {
        for (; complete < count; ++complete)
            construct(first + static_cast<size_t>(complete) * stride, 1);
    } catch (...) {
        if (dtor)
            fn_8028C0D0(elements, dtor, stride, complete);
        throw;
    }
}

extern "C" void *fn_8028BE18(void *storage, void *ctor, void *dtor, unsigned int stride, unsigned int count)
{
    if (!storage)
        return nullptr;

    unsigned int header[] = {stride, count};
    std::memcpy(storage, header, sizeof header);
    auto *elements = static_cast<unsigned char *>(storage) + FE10_ARRAY_HEADER_SIZE;
    if (ctor)
        fn_8028BFD8(elements, ctor, dtor, stride, count);
    return elements;
}
