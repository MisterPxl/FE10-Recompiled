#ifndef FE10_NATIVE_INVENTORY_FILTER_H
#define FE10_NATIVE_INVENTORY_FILTER_H

struct Inv;
struct Unit;

typedef int (*Fe10InventoryFilter)(Inv*, Unit*);

#define FE10_INVENTORY_FILTER_OFFSET(Layout) \
    typedef char Layout##InventoryFilterOffset[__builtin_offsetof(Layout, x74) == 0x80 && \
        __builtin_offsetof(Layout, x78) == 0x88 ? 1 : -1]

#endif
