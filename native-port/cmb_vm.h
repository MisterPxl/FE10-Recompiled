#ifndef FE10_NATIVE_CMB_VM_H
#define FE10_NATIVE_CMB_VM_H

#include "pointer_slots.h"

#ifdef __cplusplus
template <typename T> struct Fe10VmAddress {
    __UINT32_TYPE__ word;
    T *get() const { return static_cast<T *>(fe10_native_ptr32_decode(word)); }
    operator T *() const { return get(); }
    Fe10VmAddress &operator=(T *pointer)
    {
        word = fe10_native_ptr32_encode(pointer);
        return *this;
    }

    T *operator++(int)
    {
        T *previous = get();
        *this = previous + 1;
        return previous;
    }

    T *operator--(int)
    {
        T *previous = get();
        *this = previous - 1;
        return previous;
    }

    T *operator--()
    {
        *this = get() - 1;
        return get();
    }

    Fe10VmAddress &operator+=(int count)
    {
        return *this = get() + count;
    }

    Fe10VmAddress &operator-=(int count)
    {
        return *this += -count;
    }
};
#define FE10_VM_ADDRESS(T) Fe10VmAddress<T>
#else
#define FE10_VM_ADDRESS(T) __UINT32_TYPE__
#endif

/* Original VM prefix, embedded in native ports of the existing process payloads. */
typedef struct VM {
    FE10_VM_ADDRESS(int) stackBase;
    int stackWords;
    FE10_VM_ADDRESS(unsigned char) fn;
    FE10_VM_ADDRESS(unsigned char) pc;
    int globalsTop;
    FE10_VM_ADDRESS(int) locals;
    FE10_VM_ADDRESS(int) sp;
    signed char halt;
    signed char argc;
    unsigned char s1E;
    signed char s1F;
} VM;

#undef FE10_VM_ADDRESS

typedef char Fe10VmWordIsFourBytes[sizeof(int) == 4 ? 1 : -1];
typedef char Fe10VmHasWiiSize[sizeof(VM) == 0x20 ? 1 : -1];

#endif
