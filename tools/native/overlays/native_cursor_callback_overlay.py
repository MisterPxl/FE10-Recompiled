"""Use the compact cursor record for map commands, saves and AI selection."""

from native_call_overlay import Edit, GAME, automatic


CURSOR = '#include "native_cursor_ref.h"'
EVENT = '#include "event_proc.h"'


def cursor_callback_edits(edit: Edit) -> None:
    cursor_slots(edit)
    scripted_event(edit)


def cursor_slots(edit: Edit) -> None:
    menu = GAME / 'rC_8004BE18'
    edit(menu / 'types.h', '''/* Object at Menu+0x18 */
typedef struct CursorRef {
    void* w0;
    u8 b4;
    u8 b5;
    s8 x;
    s8 y;
} CursorRef;''', CURSOR + '\n#include "proc_layout.h"')
    edit(menu / 'types.h', '''    CursorRef* cursor;    /* 0x30 */
    CursorRef saved;      /* 0x34 */''', '    void* pad30[3];')
    edit(menu / 'types.h', '} MenuProc;', '''} MenuProc;

typedef struct CursorMenuProc {
    u8 header[FE10_PROC_PAYLOAD_OFFSET];
    CursorRef* cursor;
    CursorRef saved;
} CursorMenuProc;''')
    init = menu / 'fn_8005211C.cpp'
    edit(init, 'body(MenuProc* p, Unit* u)', 'body(CursorMenuProc* p, Unit* u)')
    edit(init, 'fn_8005211C(MenuProc* p)', 'fn_8005211C(CursorMenuProc* p)')
    edit(menu / 'fn_80052264.cpp', 'fn_80052264(MenuProc* p)', 'fn_80052264(CursorMenuProc* p)')
    edit(menu / 'fn_80052440.cpp', 'MenuProc* p = fn_80081194(lbl_8037D950, b);',
         'CursorMenuProc* p = reinterpret_cast<CursorMenuProc*>(fn_80081194(lbl_8037D950, b));')
    edit(menu / 'fn_80052264.cpp', 'c->w0 = lbl_803CA870.unit;',
         'fe10_native_cursor_set_unit(c, lbl_803CA870.unit);')

    data = GAME / 'rC2_8005259C'
    source = GAME / 'rH_80112B48/fn_80121E3C.cpp'
    header = '#include "game/rH_80112B48/unit.h"'
    edit(source, header, header + '\n' + CURSOR)
    edit(source, 'extern "C" {', '''extern "C" {
unsigned char fe10_native_cursor_unit_id(const CursorRef* record) {
    const Unit* unit = fe10_native_cursor_unit(record);
    return unit ? unit->padFC : 0;
}

void fe10_native_cursor_restore_unit(CursorRef* record, unsigned char id) {
    fe10_native_cursor_set_unit(record, id ? &lbl_804CB810[id - 1] : 0);
}
''')
    save = data / 'fn_80062AE8.cpp'
    edit(save, 'extern "C" {', 'extern "C" {\nvoid* fn_80062A9C(void*, unsigned int);')
    for symbol in ('8010E890', '8010E914'):
        for field, kind in (('a134', 0), ('a13c', 3)):
            edit(save, f'fn_{symbol}(g->{field}, s);', f'fn_{symbol}(fn_80062A9C(g, {kind}), s);')
    write = automatic('8010E890')
    edit(write, '#include "game/auto/m2c_prelude.h"', '#include "game/auto/m2c_prelude.h"\n' + CURSOR)
    edit(write, '''    u8 var_r4;
    s8 *temp_r5;

    temp_r5 = fe10_native_ptr32_load(arg0);
    if (temp_r5 != NULL) {
        var_r4 = M2C_FIELD(temp_r5, u8 *, 0xFC);
    } else {
        var_r4 = 0;
    }
    fn_8008A5AC(arg1, var_r4);''', '    fn_8008A5AC(arg1, fe10_native_cursor_unit_id(record));')
    read = automatic('8010E914')
    edit(read, '#include "game/auto/m2c_prelude.h"', '#include "game/auto/m2c_prelude.h"\n' + CURSOR)
    edit(read, '''#if TARGET_PC
FE10_PROTO extern void *lbl_804CB810;
#else
extern s32 lbl_804CB810;
#endif
''', '')
    edit(read, '''    u8 *unit;
    u8 temp_r3;

    temp_r3 = fn_8008A1A0(arg1);
    if (temp_r3 != 0) {
        unit = (u8 *)lbl_804CB810 + ((temp_r3 - 1) * 0x3F0);
    } else {
        unit = NULL;
    }
    fe10_native_ptr32_store(arg0, unit);''',
         '    fe10_native_cursor_restore_unit(record, fn_8008A1A0(arg1));')

    ai = GAME / 'rM_8014C9F8'
    edit(ai / 'ai.h', '''#if TARGET_PC
FE10_PROTO ptr32<void> fn_80106F54(void*);
#else
void* fn_80106F54(void*);
#endif''', 'Unit* fn_80106F54(const void*);')
    edit(ai / 'fn_80152274.cpp', '(Unit*)fn_80106F54(u->ai)', 'fn_80106F54(u->ai)')
    for name in ('t', 'a'):
        edit(ai / 'fn_80152274.cpp', f'if ({name}->flags10C & 0x98)',
             f'if ({name} == 0 || ({name}->flags10C & 0x98))')
    read = automatic('80106F54')
    edit(read, '''#include "game/auto/m2c_prelude.h"
#if TARGET_PC
FE10_PROTO void * fn_80062A9C(void *, unsigned int);
#else
s32 * fn_80062A9C();
#endif
extern u8 lbl_803CAB38[0x988];

s32 fn_80106F54(u8 *arg0) {
    s32 *temp_r3;

    temp_r3 = fn_80062A9C(lbl_803CAB38, *arg0);
    if (temp_r3 == NULL) {
        return 0;
    }
    return *temp_r3;
}''', CURSOR + '''

extern void* fn_80062A9C(void*, unsigned int);
extern unsigned char lbl_803CAB38[0x988];

struct Unit* fn_80106F54(const void* config) {
    const unsigned char* side = config;
    return side ? fe10_native_cursor_unit(fn_80062A9C(lbl_803CAB38, *side)) : 0;
}''')


def scripted_event(edit: Edit) -> None:
    path = automatic('8009FEB0')
    prelude = '#include "game/auto/m2c_prelude.h"'
    edit(path, prelude, prelude + '\n' + EVENT + '\n#include "cmb_format.h"')
    edit(path, 's8 *temp_r3;', 'EvProc* temp_r3;')
    edit(path, 's8 *var_r31;', 'CmbCmd* var_r31;')
    edit(path, 'M2C_FIELD(var_r31, u8 *, 0xC)', 'var_r31[FE10_CMB_KIND]')
    edit(path, 'M2C_FIELD(temp_r3, s32 *, 0x34)', 'temp_r3->kind')
    edit(path, 'M2C_FIELD(temp_r3, s32 (**)(s8 *), 0x38)', 'temp_r3->cond')
