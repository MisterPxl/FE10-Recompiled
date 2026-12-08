#include "native_dol_dialogue.h"

extern "C" {
extern const char lbl_804CA390[], lbl_804CA398[];
Fe10DialogEntry fe10_dialog_entries[4];
Fe10DialogEntry* fe10_dialog_entry_list[6];
Fe10DialogMenu fe10_dialog_box_88, fe10_dialog_box_98;
}

static Fe10DialogMenu menuAt38;

extern "C" Fe10DialogEntry* fe10_dialog_item_at(const Fe10DialogMenu* menu, int index) {
    return menu->items[index];
}

extern "C" void fn_8006C19C() {
    lbl_804CB570.vtable = lbl_8037FF08;
    lbl_804CB578.vtable = lbl_8037FF08;
    lbl_803CB7B8.vtable = lbl_80383F28;
    lbl_803CB7C8.vtable = lbl_80383F28;
    lbl_803CB7F0.vtable = lbl_80383F28;
    menuAt38.vtable = lbl_80383F28;
    lbl_804CB570 = {lbl_8037FAD8, lbl_804CA398};
    lbl_804CB578 = {lbl_8037FA80, lbl_804CA390};

    lbl_803CB7B8.items = lbl_8037FA70;
    lbl_803CB7B8.vtable = lbl_8037FF60;
    lbl_803CB7C8.items = lbl_8037FA70;
    lbl_803CB7C8.vtable = fe10_dialog_vtable_8037FE74;
    lbl_803CB7F0.items = lbl_8037FA70;
    lbl_803CB7F0.vtable = fe10_dialog_vtable_8037FDE0;
    menuAt38.items = lbl_8037FA70;
    menuAt38.vtable = fe10_dialog_vtable_8037FD4C;

    for (auto& entry : fe10_dialog_entries) {
        fn_8006C2D0(&entry);
    }

    fe10_dialog_box_88.vtable = lbl_80383F28;
    fe10_dialog_box_98.vtable = lbl_80383F28;
    fe10_dialog_box_88.items = fe10_dialog_entry_list;
    fe10_dialog_box_88.vtable = fe10_dialog_vtable_8037FC1C;
    fe10_dialog_box_88.metrics.hC = 0;
    fe10_dialog_box_88.metrics.hE = 0x46;
    fe10_dialog_box_98.items = fe10_dialog_entry_list;
    fe10_dialog_box_98.vtable = fe10_dialog_vtable_8037FB88;
    fe10_dialog_box_98.metrics.hC = 0;
    fe10_dialog_box_98.metrics.hE = 0x46;
}
