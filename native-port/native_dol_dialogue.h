#ifndef FE10_NATIVE_DOL_DIALOGUE_H
#define FE10_NATIVE_DOL_DIALOGUE_H

typedef void (*Fe10DialogMethod)();

struct Fe10DialogEntry {
    const Fe10DialogMethod* vtable;
    const char* text;
};

struct Fe10DialogMenu {
    const Fe10DialogMethod* vtable;
    Fe10DialogEntry** items;
    short cols;
    short rows;
    union {
        struct {
            const char* text;
            short lines[8];
        } content;
        struct {
            short hC;
            short hE;
            short h10;
            short h12;
        } metrics;
    };
};
typedef char Fe10DialogMenuStorageCheck[sizeof(Fe10DialogMenu) == 48 ? 1 : -1];

extern "C" {
extern Fe10DialogEntry* lbl_8037FA70[4];
extern Fe10DialogEntry lbl_804CB570, lbl_804CB578;
extern Fe10DialogMenu lbl_803CB7B8, lbl_803CB7C8, lbl_803CB7F0;
extern Fe10DialogEntry fe10_dialog_entries[4];
extern Fe10DialogEntry* fe10_dialog_entry_list[6];
extern Fe10DialogMenu fe10_dialog_box_88, fe10_dialog_box_98;
extern const Fe10DialogMethod lbl_8037FA80[], lbl_8037FAD8[], lbl_8037FF08[];
extern const Fe10DialogMethod lbl_8037FF60[], lbl_80383F28[];
extern const Fe10DialogMethod fe10_dialog_vtable_8037FB30[], fe10_dialog_vtable_8037FB88[];
extern const Fe10DialogMethod fe10_dialog_vtable_8037FC1C[], fe10_dialog_vtable_8037FD4C[];
extern const Fe10DialogMethod fe10_dialog_vtable_8037FDE0[], fe10_dialog_vtable_8037FE74[];

void fn_8006C2D0(Fe10DialogEntry* entry);
}

#endif
