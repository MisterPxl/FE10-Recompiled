"""Use text or byte-address return types for the auto accessors."""

from native_call_overlay import Edit, GAME, automatic


TEXT_GETTERS = (
    '801BB2E0', '801BBB1C', '801BBE68', '801BC5E0',
    '801D4104', '801D4174', '801D41E4', '801D4338', '801D4394',
    '801D44E0', '801D4630', '801D4780', '801D48D0', '801D492C',
    '801D4A78', '801D4C00', '801D4E04', '801D4F60', '801D50C4',
    '801D53CC', '801D543C', '801D586C', '801D5878',
    '800248BC', '80024918', '80024974', '800249D0', '80024A64',
    '80024AC0', '80024DF0', '80024E0C', '80024E18', '80024E40',
    '80024E4C', '80024E58', '80024E64', '80024EA8', '80024EE4',
    '80024EF0', '80025B60', '80042AC4', '80042AD0', '8004B568',
    '801315E0', '801317E0', '80131AE0',
)


def auto_result_types_edits(edit: Edit) -> None:
    # These DOL labels are NUL-terminated help, sound and menu strings.
    for symbol in TEXT_GETTERS:
        path = automatic(symbol)
        edit(path, 'extern u8 lbl_', 'extern const char lbl_')
        edit(path, f'M2C_UNK *fn_{symbol}', f'const char *fn_{symbol}')

    battle_text_edits(edit)
    window_text_edits(edit)
    byte_result_edits(edit)
    resource_path_edits(edit)


def battle_text_edits(edit: Edit) -> None:
    getter = automatic('801D009C')
    edit(getter, 'FE10_PROTO char * fn_800D0864(u8*);',
         'FE10_PROTO const char *fn_800D0864(const char*);')
    edit(getter, 'extern u8 lbl_8036EA40[0x20];', 'extern const char lbl_8036EA40[0x20];')
    native_result(edit, '801D009C', 'const char *')

    battle = GAME / 'rG_800A3D88/fn_800AADBC.cpp'
    edit(battle, 'void* fn_801D009C(void*, int);', 'const char* fn_801D009C(void*, int);')
    edit(battle, 'void fn_801CE2F4(void*, int, SA*);', 'void fn_801CE2F4(const char*, int, SA*);')
    edit(battle, 'void* q = fn_801D009C', 'const char* q = fn_801D009C')

    directory = GAME / 'rE_800E5DE4'
    for symbol in ('800EB988', '800EBB74', '800EBE80'):
        path = directory / f'fn_{symbol}.cpp'
        edit(path, 'void* fn_801D009C(BSeq*, u16);', 'const char* fn_801D009C(void*, int);')
        edit(path, 'void* a = fn_801D009C', 'const char* a = fn_801D009C')
        edit(path, 'void fn_801CE2F4(void*, int, void*);', 'void fn_801CE2F4(const char*, int, void*);')
    for symbol in ('800EAEA4', '800EAD10', '800EC0C8'):
        path = directory / f'fn_{symbol}.c'
        edit(path, 'void* fn_801D009C(Seq2*, int);', 'const char* fn_801D009C(void*, int);')
        if symbol == '800EAEA4':
            edit(path, 'void* r = fn_801D009C', 'const char* r = fn_801D009C')
    for symbol in ('800EAEA4', '800EAD10'):
        edit(directory / f'fn_{symbol}.c', 'void fn_801CE2F4(void*, int, int);',
             'void fn_801CE2F4(const char*, int, int);')


def window_text_edits(edit: Edit) -> None:
    for symbol, first in (('801D23AC', 'temp_r0'), ('801D2C5C', 't')):
        path = automatic(symbol)
        edit(path, 'FE10_PROTO void * fn_800D4188(char *, void *);',
             'FE10_PROTO void *fn_800D4188(const char *, void *);')
        edit(path, 'extern u8 lbl_8036EA88[0x10];', 'extern const char lbl_8036EA88[0x10];')
        edit(path, f'M2C_UNK *{first};', f'char *{first};')
        edit(path, 'M2C_UNK *temp_r31;', 'char *temp_r31;')
        edit(path, 's8 *temp_r31_2;', 'void *temp_r31_2;')

    localized = automatic('801D5DC4')
    edit(localized, 's8 * fn_8024BC94();', 'u8 *fn_8024BC94(void);')
    edit(localized, '''#if TARGET_PC
FE10_PROTO extern void *lbl_8038C244[7];
#else
extern s32 lbl_8038C244[7];
#endif
s32
#if TARGET_PC
*
#endif
fn_801D5DC4(void){ return lbl_8038C244[*(s8*)(fn_8024BC94()+0x1BC8)]; }''', '''#if TARGET_PC
extern const char lbl_8036EC68[], lbl_8036EC7C[], lbl_8036EC94[];
extern const char lbl_8036ECAC[], lbl_8036ECC4[], lbl_8036ECDC[];

const char *fn_801D5DC4(void) {
    static const char *const paths[] = {
        lbl_8036EC68, lbl_8036EC7C, lbl_8036EC94, lbl_8036ECAC,
        lbl_8036ECC4, lbl_8036ECDC, lbl_8036EC7C
    };
    unsigned int language = fn_8024BC94()[0x1BC8];
    if (language >= sizeof(paths) / sizeof(paths[0])) language = 1;
    return paths[language];
}
#else
extern s32 lbl_8038C244[7];
s32 fn_801D5DC4(void){ return lbl_8038C244[*(s8*)(fn_8024BC94()+0x1BC8)]; }
#endif''')
    for symbol in ('800232D0', '801D2BB0'):
        path = automatic(symbol)
        edit(path, 'FE10_PROTO int * fn_801D5DC4(void);', 'FE10_PROTO const char *fn_801D5DC4(void);')
        edit(path, 'FE10_PROTO void fn_8023F1A0(char *, int);', 'FE10_PROTO void fn_8023F1A0(const char *, int);')
    path = automatic('801D2BB0')
    edit(path, 'M2C_UNK strcpy();\n', '')
    edit(path, 'extern u8 lbl_8038C0', 'extern const char lbl_8038C0')
    edit(path, '    u8 sp8[0x44];', '    const char *shop;')
    for label in ('8038C0B0', '8038C09C', '8038C088'):
        edit(path, f'        strcpy(sp8, lbl_{label});', f'        shop = lbl_{label};')
    edit(path, '''        shop = lbl_8038C088;
        break;
    }
    fn_8023F1A0(sp8, 0x80);''', '''        shop = lbl_8038C088;
        break;
    default:
        return;
    }
    fn_8023F1A0(shop, 0x80);''')

    help_bar = automatic('801D3748')
    edit(help_bar, '#include "game/auto/m2c_prelude.h"',
         '#include "game/auto/m2c_prelude.h"\n#include "native_shop_scene.h"')
    edit(help_bar, 'FE10_PROTO void * fn_801E5640(void *, int, int);\n', '')
    edit(help_bar, 'extern u8 lbl_8038C17C[0x13];', 'extern const char lbl_8038C17C[0x13];')
    edit(help_bar, '    s8 *temp_r3;\n\n', '')
    edit(help_bar, '''        temp_r3 = fn_801E5640(arg0, -0x1000, 0);
        if (temp_r3 != NULL) {
            M2C_FIELD(temp_r3, M2C_UNK **, 0x64) = lbl_8038C17C;
        }''', '        fe10_native_ui_set_help(arg0, lbl_8038C17C);')

    load = automatic('8023F1A0')
    edit(load, 'FE10_PROTO void fn_8023C9C8(char *, s32);', 'FE10_PROTO void fn_8023C9C8(const char *, u32);')
    edit(load, 's8 *arg0, s32 arg1', 'const char *arg0, s32 arg1')


def byte_result_edits(edit: Edit) -> None:
    # Data payload accessors retain the serialized stride of the original tables.
    for symbol in ('8010B0CC', '8010B180', '8010B1B4', '8010B1DC', '8010B204', '8010B22C', '8010B250',
                   '80020E74'):
        native_result(edit, symbol, 'u8 *')
    for symbol in ('8010B46C', '8024BC94', '8024BCA0', '8008D750'):
        edit(automatic(symbol), f'M2C_UNK *fn_{symbol}', f'u8 *fn_{symbol}')
    for symbol in ('80105DB8', '80245878'):
        native_result(edit, symbol, 's8 *')
    for symbol in ('80078CCC', '80078D28', '80078D9C'):
        native_result(edit, symbol, 'void *')

    font = automatic('80077DD4')
    edit(font, 'FE10_PROTO extern s8 *lbl_804CB598;', 'struct Font;\nFE10_PROTO extern struct Font *lbl_804CB598;')
    native_result(edit, '80077DD4', 'struct Font *')
    edit(GAME / 'rG_800A3D88/fn_800C9230.cpp', 'void* fn_80077DD4();',
         'struct Font;\nFont* fn_80077DD4(void);')

    source = automatic('8008E398')
    edit(source, 'extern M2C_UNK *lbl_804CB608;', 'extern u8 *lbl_804CB608;')

    for symbol in ('800D7D74', '800D9FA8', '800DA430', '800DADA0', '800DE534', '800DE794', '800DF0B8'):
        path = GAME / f'rK_800CF8BC/fn_{symbol}.cpp'
        edit(path, 'u8* fn_8010B46C(int);', 'u8* fn_8010B46C(void);')
    path = GAME / 'rK_800CF8BC/fn_800D7D74.cpp'
    for old in ('fn_8010B46C(a)', 'fn_8010B46C(i)'):
        edit(path, old, 'fn_8010B46C()')

    for symbol in ('8024BC94', '8024BCA0'):
        edit(automatic('80025660'), f'FE10_PROTO int * fn_{symbol}(void);', f'FE10_PROTO u8 *fn_{symbol}(void);')
    edit(GAME / 'rD_8008E3B4/fn_8008E3B4.c', 'FE10_PROTO int * fn_8010B180(int v);',
         'FE10_PROTO u8 *fn_8010B180(int v);')
    edit(automatic('800A0B1C'), 'FE10_PROTO void * fn_8010B1B4(int);', 'FE10_PROTO u8 *fn_8010B1B4(int);')

    viewport = GAME / 'rG_800A3D88/fn_800A9110.cpp'
    edit(viewport, 'FE10_PROTO p32ret fn_80020E74(void);', 'FE10_PROTO u8* fn_80020E74(void);')
    edit(viewport, 'FE10_PROTO void fn_801764F8(int, int, int, int, p32arg);',
         'FE10_PROTO void fn_801764F8(int, int, int, int, void*);')
    edit(viewport, 'void fn_8017659C(int, int, int, int, int, u8*, int, f32);',
         'void fn_8017659C(f32, int, int, int, int, int, void*, void*);')
    edit(viewport, 'int t = fn_80020E74();', 'u8* t = fn_80020E74();')
    edit(viewport, 'fn_8017659C(0, 0, 0x260, 0x1C0, 1, col, t, lbl_804CD318);',
         'fn_8017659C(lbl_804CD318, 0, 0, 0x260, 0x1C0, 1, col, t);')


def resource_path_edits(edit: Edit) -> None:
    builder = automatic('8017F37C')
    edit(builder, 'FE10_PROTO char * fn_80291110(char *, char *);',
         'FE10_PROTO char *fn_80291110(char *, const char *);')
    edit(builder, 'M2C_UNK strcpy();\nextern u8 lbl_80418640[0x40];',
         'char *strcpy(char *, const char *);\nextern char lbl_80418640[0x40];')
    edit(builder, 'M2C_UNK *fn_8017F37C(', 'char *fn_8017F37C(')
    edit(builder, 's8 *arg0, s8 *arg1, s8 *arg2', 'const char *arg0, const char *arg1, const char *arg2')
    loader = GAME / 'rL_80133EB4/fn_801368DC.cpp'
    edit(loader, 'extern void* fn_8017F37C(const char*, const char*, const char*);',
         'extern char* fn_8017F37C(const char*, const char*, const char*);')


def native_result(edit: Edit, symbol: str, result: str) -> None:
    edit(automatic(symbol), f'''s32
#if TARGET_PC
*
#endif
fn_{symbol}''', f'''#if TARGET_PC
{result}
#else
s32
#endif
fn_{symbol}''')
