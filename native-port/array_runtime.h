#ifndef FE10_NATIVE_ARRAY_RUNTIME_H
#define FE10_NATIVE_ARRAY_RUNTIME_H

enum { FE10_ARRAY_HEADER_SIZE = 0x10 };

#ifdef __cplusplus
extern "C" {
#endif

void *fn_8028BE18(void *storage, void *ctor, void *dtor, unsigned int stride, unsigned int count);
void fn_8028BFD8(void *elements, void *ctor, void *dtor, unsigned int stride, unsigned int count);
void fn_8028C0D0(void *elements, void *dtor, unsigned int stride, unsigned int count);

#ifdef __cplusplus
}
#endif

#endif
