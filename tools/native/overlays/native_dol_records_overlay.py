"""Use the native data record layouts in the original readers."""

from pathlib import Path

CONFIG_DECLARATION = 'extern u8 lbl_803881E8[];'
RECORDS = '#include "native_dol_records.h"'
CONFIG_TYPE = 'typedef Fe10ConfigEntry CfgEnt;'
CONFIG_INDEX = '    return k >= 0 && k < 0x1D ? &lbl_803881E8[k] : 0;'
BYTE_INDEX = ('static inline u8* EntAt(int k) { u8* p; if (k < 0) return 0; '
              'p = lbl_803881E8 + (k << 4); if (k >= 0x1D) p = 0; return p; }')
TYPED_INDEX = ('static inline CfgEnt* EntAt(int k) { CfgEnt* p; if (k < 0) return 0; '
               'p = (CfgEnt*)(lbl_803881E8 + (k << 4)); if (k >= 0x1D) p = 0; return p; }')


def config_row_fallback(source: str) -> str:
    for old, new in (
        (CONFIG_DECLARATION, ''),
        ('typedef struct CfgEnt { u8 k; u8 pad[7]; const char* name; } CfgEnt;',
         RECORDS + '\n' + CONFIG_TYPE),
        (BYTE_INDEX, 'static inline CfgEnt* EntAt(int k) {\n' + CONFIG_INDEX + '\n}'),
        ('*EntAt(c->x7D[c->x48])', 'EntAt(c->x7D[c->x48])->k'),
        ('CfgEnt* e, int hl, f32 x0, f32 y)', 'CfgEnt* e, f32 x0, f32 y, int hl)'),
    ):
        if source.count(old) != 1:
            raise ValueError(f'fn_801875CC: expected one instance of {old!r}')
        source = source.replace(old, new)
    return source


def dol_record_edits(apply) -> None:
    def edit(path, old, new):
        apply(Path(path), old, new)

    config_directory = 'src/game/rF_8017F400'
    config_help = f'{config_directory}/fn_80186FA4.cpp'
    edit(config_help, CONFIG_DECLARATION, RECORDS)
    edit(config_help, BYTE_INDEX, 'static inline Fe10ConfigEntry* EntAt(int k) {\n' + CONFIG_INDEX + '\n}')
    edit(config_help, '*(const char**)(EntAt(c->x7D[c->x48]) + 0xc)',
         'EntAt(c->x7D[c->x48])->description')
    for name in ('8018732C', '8018EB3C', '8018F4F4'):
        source = f'{config_directory}/fn_{name}.cpp'
        pad = 9 if name == '8018EB3C' else 5
        edit(source, CONFIG_DECLARATION, '')
        edit(source, f'typedef struct CfgEnt {{ u8 k; u8 a; u8 b; u8 pad[{pad}]; const char* name; }} CfgEnt;',
             RECORDS + '\n' + CONFIG_TYPE)
        if name == '8018EB3C':
            edit(source, 'return &((CfgEnt*)lbl_803881E8)[k];', 'return &lbl_803881E8[k];')
        else:
            edit(source, TYPED_INDEX, 'static inline CfgEnt* EntAt(int k) {\n' + CONFIG_INDEX + '\n}')

    sound_rows = f'{config_directory}/fn_801AA1CC.cpp'
    edit(sound_rows, 'struct Row { u32 x0; const char* x4; u8 x8; };', RECORDS)
    edit(sound_rows, 'extern Row lbl_80389010[];', '')
    edit(sound_rows, 'lbl_80389010[lbl_804CB98C->x4].x8', 'lbl_80389010[lbl_804CB98C->x4].tile')
    edit(sound_rows, 'lbl_80389010[i].x4', 'lbl_80389010[i].message')
    playback = f'{config_directory}/fn_801AAF10.cpp'
    edit(playback, 'extern u8 lbl_80389010[];', RECORDS)
    edit(playback, 'void fn_800D1D14(p32arg, int b, int c);', 'void fn_800D1D14(const char*, u8, u8);')
    edit(playback, '*(u32*)(lbl_80389010 + lbl_804CB98C->sel * 12)', 'lbl_80389010[lbl_804CB98C->sel].sound')

    for name, labels in (('80167F5C', ('804CA5C0', '804CA5C4')), ('80174014', ('804CA4EC', '804CA5C4'))):
        source = f'src/game/rQ_80163178/fn_{name}.cpp'
        edit(source, 'fn_8011B77C(void*, u32);', 'fn_8011B77C(void*, void*);')
        for label in labels:
            edit(source, f'extern u32 lbl_{label};', f'extern void* lbl_{label};')

    ai = 'src/game/rM_8014C9F8/fn_8015F2DC.cpp'
    edit(ai, 'extern int (**lbl_80386F7C[])(Unit*);',
         '''typedef u8 (*AiCondition)(Unit*);
extern u8 fn_8015FDA4(Unit*);
extern u8 fn_80160018(Unit*);
AiCondition lbl_80386F60[] = {
    fn_8015FDA4, fn_80160018, fn_8016012C, fn_801602E8, fn_80160370, fn_801603F8, 0,
};
AiCondition lbl_804CA7A8[] = {fn_80160440, 0};
extern AiCondition* lbl_80386F7C[];''')
    edit(ai, '(int(*)(Unit*))fn_8016012C', 'fn_8016012C')

    menu_reader = 'src/game/rA_800068A0/fn_800235B8.cpp'
    edit(menu_reader, 'struct Arr { u32* p; };\nu32 fn_80024E80(Arr* a, int i)',
         'struct Arr { void** p; };\nvoid* fn_80024E80(Arr* a, int i)')
    for name in ('800244C4', '80024EFC'):
        edit(f'src/game/rA_800068A0/fn_{name}.cpp', 'struct Arr { u32* p; };\nu32 fn_80024E80(Arr* a, int i);',
             'struct Arr { void** p; };\nvoid* fn_80024E80(Arr* a, int i);')

    menu = 'src/game/rR_80175E5C/fn_801D41FC.cpp'
    edit(menu, '#define MENUDEF2(', RECORDS + '\n#define MENUDEF2(')
    edit(menu, 'u8* d = (u8*)fn_80079150(0x20);',
         'Fe10MenuDefinitionData* d = static_cast<Fe10MenuDefinitionData*>(fn_80079150(sizeof(Fe10MenuDefinitionData)));')
    edit(menu, 'u8* e = (u8*)fn_80079150(0x20);',
         'Fe10MenuDefinitionData* e = static_cast<Fe10MenuDefinitionData*>(fn_80079150(sizeof(Fe10MenuDefinitionData)));')
    edit(menu, 'F(p, void*, 0) = vt;', 'p->items = vt;')
    edit(menu, 'F(p, void*, 4) = lbl_8038C8A8;', 'p->vtable = lbl_8038C8A8;')
    edit(menu, 'F(p, void*, 4) = vt2;', 'p->vtable = vt2;')
    for offset in (8, 10, 12, 14, 16, 18, 20, 22, 24, 28, 30):
        field = f'x{offset:x}'
        wii_offset = '8' if offset == 8 else f'0x{offset:X}'
        typename = 'f32' if offset == 24 else 's16'
        edit(menu, f'F(p, {typename}, {wii_offset}) = ', f'p->{field} = ')
    for arg in ('d', 'e'):
        for typename, offset, field in (
            ('s16', '8', 'x8'), ('s16', '0xA', 'xa'), ('s16', '0xC', 'xc'),
            ('s16', '0x14', 'x14'), ('f32', '0x18', 'x18'), ('s16', '0x1E', 'x1e'),
        ):
            edit(menu, f'F({arg}, {typename}, {offset}) = ', f'{arg}->{field} = ')

    ui = 'src/game/rI_801DD7D4'
    key_slots = ('8041EFB0', '8041EFC0', '8041EFD0', '8041EFE0',
                 '8041EFF0', '8041F000', '8041F010', '8041F020')
    for index, name in enumerate(('801DFF2C', '801E00D0', '801E0274', '801E041C')):
        source = f'{ui}/fn_{name}.cpp'
        first, second = key_slots[index * 2:index * 2 + 2]
        left, right = 'KD' if index == 3 else 'KA', 'KE' if index == 3 else 'KC'
        yes, no = ('lbl_804CA930', 'lbl_804CA938') if index == 3 else ('"M_ASK_Y"', '"M_ASK_N"')
        for label in key_slots:
            edit(source, f'extern KeyStr lbl_{label};\n', '')
        edit(source, f'Win* fn_{name}(',
             f'__attribute__((aligned(__alignof__({left})))) unsigned char lbl_{first}[sizeof({left})];\n'
             f'__attribute__((aligned(__alignof__({right})))) unsigned char lbl_{second}[sizeof({right})];\n'
             f'\nWin* fn_{name}(')
        edit(source, f'static {left} sa({yes});',
             f'static {left}& sa = *::new (lbl_{first}) {left}({yes});')
        edit(source, f'static {right} sc({no});',
             f'static {right}& sc = *::new (lbl_{second}) {right}({no});')
        edit(source, 'fn_80079150(0x28)', 'fn_80079150(sizeof(Win))')

    for name, size, typename in (('801F977C', '0x20', 'Eff'), ('801F243C', '0x24', 'Eff'),
                                 ('80226410', '0x20', 'Pe'), ('8022DFE0', '0x48', 'G3')):
        edit(f'{ui}/fn_{name}.cpp', f'fn_80079150({size})', f'fn_80079150(sizeof({typename}))')

    message = f'{ui}/fn_801E7024.cpp'
    edit(message, 'extern char lbl_8038CC64[];', 'extern const char* lbl_8038CC64[];')
    edit(message, 'FE10_PROTO p32ret fn_800D0864(p32arg);', 'const char* fn_800D0864(const char*);')
    edit(message, 'int fn_801E7204(u8 i) {\n    return fn_800D0864(((int*)lbl_8038CC64)[i]);',
         'const char* fn_801E7204(u8 i) {\n    return fn_800D0864(lbl_8038CC64[i]);')
    edit(f'{ui}/fn_802020AC.cpp', 'FE10_PROTO ptr32<void> fn_801E7204(u8);',
         'FE10_PROTO const char* fn_801E7204(u8);')
    edit(f'{ui}/fn_802020AC.cpp', 'void* a40; void* a44;', 'void* a40; const char* a44;')
    for name in ('80205E50', '8020B408', '8022DFE0'):
        source = f'{ui}/fn_{name}.cpp'
        edit(source, 'int fn_801E7204(int);', 'const char* fn_801E7204(u8);')
        edit(source, 'const char* a40; int a44;', 'const char* a40; const char* a44;')
    edit(f'{ui}/fn_80231C4C.cpp', 'int fn_801E7204(int);', 'const char* fn_801E7204(u8);')

    scene_reads = {
        '8022052C': (('s->a88->a8c', 's', '0x8c'),),
        '80225470': (('*(void**)(s->a88 + 8)', 's', '8'),),
        '80225DB4': tuple((f's->a88->a{off}', 's', f'0x{off}') for off in (
            '48', '90', '4c', '78', '68', 'a4', '7c', '28', '38', '3c',
            '50', '9c', '60', 'c', '30', '94', '0', 'a0', '44', 'b0', '40')),
        '80226BF0': tuple((f'*({t}**)(s->a88 + {off})', 's', off) for t, off in (
            ('const char', '0xac'), ('void', '0x84'), ('const char', '0xa8'),
            ('void', '0x14'), ('void', '0x34'), ('void', '8'))),
        '8022DFE0': (('s->a88->xa0', 's', '0xa0'),),
        '8022E620': tuple((f's->a88->x{off}', 's', f'0x{off}') for off in ('c', '70', 'a4')),
        '8022E7A0': tuple((f'*({t}**)(s->a88 + {off})', 's', off) for t, off in (
            ('const char', '0x8c'), ('void', '0x10'), ('void', '0x18'), ('const char', '0x98'),
            ('void', '0x20'), ('const char', '0xa4'), ('void', '0x1c'))),
        '802307F4': (('s->a88->a24', 's', '0x24'),),
        '80230EDC': tuple((f'*({t}**)(s->a88 + {off})', 's', off) for t, off in (
            ('void', 'off'), ('const char', '0x90'), ('void', '0x74'), ('const char', '0xa8'))),
        '80231090': (('*(void**)(s->a88 + off)', 's', 'off'),
                     ('*(const char**)(s->a88 + 0xa4)', 's', '0xa4'),
                     ('*(void**)(s->a88 + 0x2c)', 's', '0x2c')),
        '802328F8': (('*(void**)(o->a88 + 0x90)', 'o', '0x90'),),
    }
    for name, reads in scene_reads.items():
        path = f'{ui}/fn_{name}.cpp'
        for old, scene, offset in reads:
            edit(path, old, f'fe10_native_scene_reference({scene}, {offset})')
        # Insert the shared accessor before the original unit's declarations.
        edit(path, '#pragma auto_inline off', '#include "ui_resource_reference.h"\n#pragma auto_inline off')

    creator = f'{ui}/fn_80234888.cpp'
    edit(creator, 'void* x88; int x8c; };', 'const void* x88; int x8c; };\n'
         '_Static_assert(__builtin_offsetof(P9, x88) == 0x88, "scene resource table offset");')
    initializer = f'{ui}/fn_8022DFE0.cpp'
    edit(initializer, 'G3* a74; u8 p78[8];', 'u8 a74[4]; u8 p78[8];')
    edit(initializer, '''    {
        G3* g = newG();
        s->a74 = g;
        if (g != NULL) g->w.rc++;
    }
    s->a74->w.id = 5;
    s->a74->w.a28 = 8;
    s->a74->a40 = fn_800D0864(lbl_80372600 + 1);
    s->a74->a44 = fn_801E7204(s->a80);
    fn_801E5448(s, s->a74);''', '''    G3* g = newG();
    fe10_native_ptr32_store(s->a74, g);
    if (g != NULL) {
        g->w.rc++;
        g->w.id = 5;
        g->w.a28 = 8;
        g->a40 = fn_800D0864(lbl_80372600 + 1);
        g->a44 = fn_801E7204(s->a80);
        fn_801E5448(s, g);
    }''')
