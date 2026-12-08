/* fn_801689C8: exact, taken alone from the public equiv/fn_801689C8.cpp, where fn_80168A90 (not exact) shares
 * its file. Checked with tools/check_func.py against both revisions.
 * AI: proc step that moves the camera to the target tile (name guessed). */
#include "game/rQ_80163178/common.h"
extern "C" {
extern u8 lbl_804CB830;
extern u8 lbl_803CAB38[];
void fn_801030B8(Unit*, int, int, int, int, void*);

void fn_801689C8(f32* p) {
    Unit* a = lbl_803CA870.unit;
    BOOL b = 1;
    u32 mode = lbl_804CB830;
    if (mode != 1 && mode != 2) {
        b = 0;
    }
    if (b && lbl_803CAB38[0x11] == 1 && lbl_803EC898.ter[2][lbl_803CA870.x + lbl_803CA870.y * 0x40] == 0) {
        return;
    }
    fn_801030B8(a, (int)p[12], (int)p[13], 0x10, 0, p);
}
}
