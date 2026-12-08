#ifndef FE10_NATIVE_INVENTORY_LIST_H
#define FE10_NATIVE_INVENTORY_LIST_H

#include "game/rI_801DD7D4/types.h"
#include "native_menu_lists.h"
#include "native_item_slot_storage.h"
#include "ui_resource_reference.h"

struct NativeInventoryRow {
    u8 index[4], message[4], item[4];
};

struct NativeInventoryListBase {
    WF w;
    RList children;
    u8 x4c;
    s16 x4e, x50, x52, x54, x56;
    s16 clip[4];
    void* x60;
    int x64, x68;
    const NativeInventoryRow* x6c;
};

struct NativeInventoryItemWidget {
    WF w;
    const NativeItemSlot* slot;
};

struct NativeInventoryList {
    NativeInventoryListBase base;
    NativeItemSlot slot;
    int page;
    NativeInventoryItemWidget* title;
};

static inline const char* fe10_inventory_item_name(const NativeInventoryRow* rows,
                                                    int page, int selection) {
    if (!rows || page < 0 || selection < 0) return 0;
    const NativeInventoryRow* row = rows + page * 10;
    for (unsigned index = 0; index < 10; ++index, ++row) {
        if (fe10_ld32(row->item) && selection-- == 0) {
            return fe10_native_ui_resource_reference(row, 8);
        }
    }
    return 0;
}

#endif
