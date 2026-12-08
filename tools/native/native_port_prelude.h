/* Port macros forced into every per-function source by tools/native/native_compile_public.py --mode sources.
 *
 * The public base writes its PC branches (`#if TARGET_PC`) with FE10_PROTO, p32arg, p32ret, FE10_PTRINT and
 * FE10_P32, but does not publish their definitions (checked at commit 4a834219). These are our guesses, read
 * from how the sources use them and from their "host:" comments: game data keeps the Wii layout and its pointer
 * slots hold 32-bit offsets into a window. Diagnostics around these names may come from a wrong guess.
 */
#ifndef FE10_NATIVE_PORT_PRELUDE_H
#define FE10_NATIVE_PORT_PRELUDE_H

#ifdef __cplusplus
#define FE10_PROTO extern "C"
#else
#define FE10_PROTO
#endif

/* A 32-bit value that the original passed or returned in a register and that may be a pointer. */
typedef __UINTPTR_TYPE__ p32arg;
typedef __UINTPTR_TYPE__ p32ret;

/* A pointer seen as an integer. */
#define FE10_PTRINT(x) ((__UINTPTR_TYPE__)(x))

#ifdef FE10_NATIVE_POINTER_SLOTS
#include "../native-port/pointer_slots.h"
#include "../native-port/os_clock.h"
static inline void *fe10_p32(__UINT32_TYPE__ offset) { return fe10_native_ptr32_decode(offset); }
static inline __UINT32_TYPE__ fe10_c32(const void *address) { return fe10_native_ptr32_encode(address); }

/* Relocated resource fields keep the original byte order. Runtime slots use host order. */
static inline __UINT32_TYPE__ fe10_ld32(const void *address)
{
    const unsigned char *p = (const unsigned char *)address;
    return ((__UINT32_TYPE__)p[0] << 24) | ((__UINT32_TYPE__)p[1] << 16) |
           ((__UINT32_TYPE__)p[2] << 8) | p[3];
}

static inline void fe10_st32(void *address, __UINT32_TYPE__ value)
{
    unsigned char *p = (unsigned char *)address;
    p[0] = (unsigned char)(value >> 24);
    p[1] = (unsigned char)(value >> 16);
    p[2] = (unsigned char)(value >> 8);
    p[3] = (unsigned char)value;
}
#endif

#ifdef __cplusplus
/* A pointer passed or returned as a 32-bit value ("ptr32 widens it"): converts from and to T *. Declarations
 * only, enough for a syntax check. */
template <class T> struct ptr32 {
    unsigned int offset;
#ifdef FE10_NATIVE_POINTER_SLOTS
    ptr32() : offset(0) {}
    ptr32(T *pointer) : offset(fe10_native_ptr32_encode(pointer)) {}
    explicit ptr32(unsigned int value) : offset(value) {}
    T *get() const { return static_cast<T *>(fe10_native_ptr32_decode(offset)); }
    operator T *() const { return get(); }
    T *operator->() const { return get(); }
#else
    ptr32();
    ptr32(T *pointer);
    ptr32(unsigned int value);
    operator T *() const;
#endif
};
#endif

/* C inspects the stored word explicitly. C++ also gets typed reads and writes. */
#if defined(FE10_NATIVE_POINTER_SLOTS) && defined(__cplusplus)
#define FE10_P32(T) ptr32<T>
#else
#define FE10_P32(T) unsigned int
#endif

#endif
