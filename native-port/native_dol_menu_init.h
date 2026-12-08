#ifndef FE10_NATIVE_DOL_MENU_INIT_H
#define FE10_NATIVE_DOL_MENU_INIT_H

#ifdef __cplusplus
extern "C"
#endif
void *fe10_dol_native_address(__UINT32_TYPE__ address);

typedef struct Fe10MenuInitRef {
    void *items;
    void *vtable;
} Fe10MenuInitRef;

typedef struct Fe10MenuInitEntry {
    void *items;
    void *vtable;
    unsigned short a, b;
} Fe10MenuInitEntry;

typedef struct Fe10MenuInitRegistered {
    Fe10MenuInitEntry entry;
    struct {
        void *next;
        void (*destroy)(void *);
        void *object;
    } registration;
} Fe10MenuInitRegistered;

typedef struct Fe10MenuInitItem {
    unsigned char *data;
    unsigned char kind, flag;
} Fe10MenuInitItem;

_Static_assert(sizeof(Fe10MenuInitRef) == 16, "native menu reference");
_Static_assert(sizeof(Fe10MenuInitEntry) == 24, "native menu entry");
_Static_assert(sizeof(Fe10MenuInitRegistered) == 48, "native menu entry and destructor registration");
_Static_assert(__builtin_offsetof(Fe10MenuInitItem, kind) == 8, "native item reference kind");

#endif
