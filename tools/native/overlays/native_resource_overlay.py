"""Preserve native pointer values in UI calls and in resource ownership paths."""

from native_call_overlay import Edit, GAME, automatic


WAVE_SOURCE = GAME / 'rR_80175E5C/fn_8017B160.cpp'
WAVE_FALLBACK = 'fn_8017D428'


def wave_edits(edit: Edit) -> None:
    # The wave process packs its model and eight borrowed buffer pointers into four-byte fields.
    wave = WAVE_SOURCE
    edit(wave, 'void* fn_800893E4(void*, void*, void*);',
         'void* fn_800893E4(void*, s8* (*)(s8*, void*), void*);')
    edit(wave, 'void fn_8017D838(void* p, void* arg);', 's8* fn_8017D838(s8* p, void* arg);')
    edit(wave, 'FE10_PROTO void fn_80014E24(void*, const char*, void*, p32arg);',
         'FE10_PROTO int fn_80014E24(void*, const char*, void*, void*);')
    edit(wave, '"waveB", fn_8017D84C, 2);', '"waveB", (void*)fn_8017D84C, (void*)FE10_PTRINT(2));')
    initializer = automatic('8017D9B4')
    edit(initializer, 'M2C_FIELD(fn_80081050(lbl_80387B88, arg1), s32 *, 0x30) = arg0;',
         'u8 *proc = fn_80081050(lbl_80387B88, arg1);\n'
         '        fe10_native_ptr32_store(proc + 0x30, arg0);')
    edit(automatic('8017D838'), '(u32) M2C_FIELD(arg0, u32 *, 0x30) != (u32) FE10_PTRINT(arg1)',
         'fe10_native_ptr32_load(arg0 + 0x30) != arg1')

    edit(wave, 'F(o, void*, 0x60) = buf;\n    DCFlushRange(buf, n);\n'
         '    u8* p = F(o, u8*, 0x60);',
         'fe10_native_ptr32_store(o + 0x60, buf);\n    DCFlushRange(buf, n);\n'
         '    u8* p = (u8*)buf;')
    edit(wave, 'u8* q = F(o, u8*, 0x60) + total;', 'u8* q = p + total;')
    for offset, value in (
        ('50', 'p'), ('58', 'p'), ('54', 'p + size'), ('5C', 'p + size'),
        ('40', 'q'), ('44', 'q + 0x1000'), ('48', 'q + 0x2000'), ('4C', 'q + 0x3000'),
    ):
        edit(wave, f'F(o, u8*, 0x{offset}) = {value};', f'fe10_native_ptr32_store(o + 0x{offset}, {value});')
    for offset in ('40', '44', '48', '4C'):
        edit(wave, f'*(f32*)(F(o, u8*, 0x{offset}) + k)',
             f'*(f32*)((u8*)fe10_native_ptr32_load(o + 0x{offset}) + k)')
    edit(wave, 'fn_80007F3C(F(o, void*, 0x30)), "waveB"',
         'fn_80007F3C(fe10_native_ptr32_load(o + 0x30)), "waveB"')
    edit(wave, 'void* tex = F(o, void*, 0x58);', 'void* tex = fe10_native_ptr32_load(o + 0x58);')
    fini = automatic('8017D7E0')
    edit(fini, 'fn_80078E24(M2C_FIELD(arg0, s32 *, 0x60));', 'fn_80078E24(fe10_native_ptr32_load(arg0 + 0x60));')
    for offset in ('40', '44', '48', '4C', '50', '54', '60'):
        edit(fini, f'M2C_FIELD(arg0, s32 *, 0x{offset}) = 0;',
             f'fe10_native_ptr32_store(arg0 + 0x{offset}, NULL);')
    tick = automatic('8017D7DC')
    edit(tick, 'M2C_UNK fn_8017D428(s32);', 'void fn_8017D428(u8 *);')
    edit(tick, 'fn_8017D7DC(s32 arg0)', 'fn_8017D7DC(u8 *arg0)')


def wave_fallback_source(source: str) -> str:
    """Decode the same fields when the separate wave-update replacement accesses them."""
    for offset, value in (('5c', 'oldTexture'), ('58', 'texture')):
        slot = f'self + 0x{offset}'
        assignment = f'*(unsigned char **)({slot}) = {value};'
        if source.count(assignment) != 1:
            raise ValueError(f'{WAVE_FALLBACK} no longer writes {slot}')
        source = source.replace(assignment, f'fe10_native_ptr32_store({slot}, {value});')
    for offset, pointer_type in (('30', 'void'), ('40', 'void'), ('44', 'void'), ('48', 'void'),
                                 ('4c', 'void'), ('58', 'unsigned char'), ('5c', 'unsigned char')):
        slot = f'self + 0x{offset}'
        load = f'*({pointer_type} **)({slot})'
        if load not in source:
            raise ValueError(f'{WAVE_FALLBACK} no longer reads {slot}')
        source = source.replace(load, f'({pointer_type} *)fe10_native_ptr32_load({slot})')
    return '#include "pointer_slots.h"\n' + source


def buffer_edits(edit: Edit) -> None:
    # Keep the scratch buffer's global slot four bytes wide at both ends of its lifetime.
    setup = automatic('80165820')
    teardown = automatic('801658A4')
    access = automatic('80165818')
    for path in (setup, teardown, access):
        edit(path, 'extern s32 lbl_804CB8C4;', 'extern u32 lbl_804CB8C4;')
    edit(setup, 'lbl_804CB8C4 = fn_80078CCC(fn_801148D8(lbl_803EC898, 6), lbl_8036B0D0 + 0xF, 0);',
         'lbl_804CB8C4 = fe10_c32(fn_80078CCC(fn_801148D8(lbl_803EC898, 6), lbl_8036B0D0 + 0xF, 0));')
    edit(teardown, 'fn_80078E24(void *, ...);', 'fn_80078E24(void *);')
    edit(teardown, 'fn_80078E24(lbl_804CB8C4, lbl_804183F0);', 'fn_80078E24(fe10_p32(lbl_804CB8C4));')
    edit(access, 's32 fn_80165818(void)', 'void *fn_80165818(void)')
    edit(access, 'return lbl_804CB8C4;', 'return fe10_p32(lbl_804CB8C4);')
    for name in ('80170F50', '80171E5C'):
        path = GAME / f'rQ_80163178/fn_{name}.cpp'
        edit(path, 'int fn_80165818(void);', 'void* fn_80165818(void);')
        # Both call the map-buffer reader with the returned allocation.
        old = 'fn_801148CC(Map*, p32arg);' if name == '80170F50' else 'fn_801148CC(Map*, int);'
        edit(path, old, 'fn_801148CC(Map*, void*);')

    bank = automatic('80106A28')
    edit(bank, 'fn_80106A28(s32 *arg0)', 'fn_80106A28(void **arg0)')
    edit(bank, 's32 temp_r0;', 'void *temp_r0;')
    edit(GAME / 'rF_8017F400/fn_801959A0.cpp', 'fn_80106A28(void*);', 'fn_80106A28(void**);')
    edit(GAME / 'rF_8017F400/fn_801959A0.cpp', 'fn_80106A28(lbl_804CB778);',
         'fn_80106A28((void**)lbl_804CB778);')


def message_edits(edit: Edit) -> None:
    # The audio lookup and playback use the caption's sound name as a native string.
    caption = GAME / 'rF_8017F400/fn_801AAF10.cpp'
    edit(caption, 'u32 snd;    /* 0x8C */', 'const char* snd;')
    edit(caption, 'u32 snd, void* parent, u8 mode', 'const char* snd, void* parent, u8 mode')
    edit(caption, '(const char*)d->snd', 'd->snd')
    edit(caption, 'fn_8024F704(p32arg);', 'fn_8024F704(const char*);')
    edit(caption, 'fn_80078CCC(0x19C, lbl_8036D55C, 0)', 'fn_80078CCC(sizeof(TData), lbl_8036D55C, 0)')
    edit(GAME / 'rB_8002E1C4/fn_80031984.c', 'fn_801ABBA8(const char* msg, unsigned int, void* a, int b);',
         'fn_801ABBA8(const char* msg, const char* sfx, void* a, u8 b);')
    for folder, name, first in (
        ('rB_8002E1C4', '80031B24', 'const char* msg'),
        ('rB_8002E1C4', '800314CC', 'const char* msg'),
        ('rB_8002E1C4', '80047164', 'void*'), ('rT_80026898', '80047164', 'void*'),
        ('rT_80026898', '800474C8', 'void*'), ('rI_801DD7D4', '802135E0', 'void*'),
    ):
        edit(GAME / f'{folder}/fn_{name}.cpp', f'fn_801ABBA8({first}, ptr32<const void>,',
             f'fn_801ABBA8({first}, const char*,')


def widget_edits(edit: Edit) -> None:
    for name in ('8004B3AC', '8004B574', '8004B590', '8004B7F8'):
        edit(automatic(name), f'fn_{name}(int a, int b)', f'fn_{name}(void *a, void *b)')

    panel = GAME / 'rO_80065D64/fn_8006E278.cpp'
    edit(panel, 'fn_801BCA94(int);', 'fn_801BCA94(void);')
    edit(panel, 'fn_801BCA94(u);', 'fn_801BCA94();')
    edit(panel, 'fn_80030CBC(p32arg);', 'fn_80030CBC(void*);')
    edit(panel, 'int* fn_80030CBC(void*);', 'void** fn_80030CBC(void*);')
    edit(panel, 'fn_8012BA20(p32arg, p32arg);', 'fn_8012BA20(void*, void*);')
    edit(panel, 'fn_80073374(int u,', 'fn_80073374(void* u,')
    edit(panel, 'fn_80073374((int)b,', 'fn_80073374(b,')
    edit(panel, 'u8 fn_801076D0(p32arg);', 'int fn_801076D0(void*);')
    edit(panel, 'fn_801076D0((int)u);', 'fn_801076D0(u);')

    for name in ('80225DB4', '802307F4'):
        path = GAME / f'rI_801DD7D4/fn_{name}.cpp'
        signature = 'p32arg' if name == '80225DB4' else 'int'
        edit(path, f'fn_801A1AC4(void*, void*, {signature}, f32, f32);',
             'fn_801A1AC4(void*, void*, const char*, f32, f32);')
        edit(path, f'fn_801A1DCC(void*, {signature}, f32, f32);',
             'fn_801A1DCC(void*, const char*, f32, f32);')
        edit(path, 'void* fn_8011A0A8(void*);', 'const char* fn_8011A0A8(void*);')
        edit(path, 'void* v = fn_8011A0A8(cur);', 'const char* v = fn_8011A0A8(cur);')
        edit(path, 'fn_801A1AC4(&lbl_8041EB20, s, (int)v,', 'fn_801A1AC4(&lbl_8041EB20, s, v,')
        edit(path, 'fn_801A1DCC(&lbl_8041EB20, (int)v,', 'fn_801A1DCC(&lbl_8041EB20, v,')
        edit(path, 'virtual int v48(); virtual u32 v4C(); virtual int v50(void*); virtual int v54();',
             'virtual const char* v48(); virtual u32 v4C(); virtual int v50(void*); virtual int v54();')
        edit(path, 'int v = a->v48();', 'const char* v = a->v48();')
    tooltip = GAME / 'rI_801DD7D4/fn_80225DB4.cpp'
    edit(tooltip, 'virtual int v48(); virtual u32 v4C(); };',
         'virtual const char* v48(); virtual u32 v4C(); };')
    edit(tooltip, 'int v = c->v48();', 'const char* v = c->v48();')
    edit(tooltip, 'virtual int v2C(); virtual int v30(); virtual u32 v34(); };',
         'virtual int v2C(); virtual const char* v30(); virtual u32 v34(); };')
    edit(tooltip, 'int v = ((FO2*)a)->v30();', 'const char* v = ((FO2*)a)->v30();')
    edit(tooltip, 'fn_801A1AC4(&lbl_8041EB20, s, (int)(lbl_80371CCC + 0x9d),',
         'fn_801A1AC4(&lbl_8041EB20, s, lbl_80371CCC + 0x9d,')


def animation_edits(edit: Edit) -> None:
    event = GAME / 'rE_800E5DE4'
    owner = event / 'fn_80101E38.cpp'
    edit(owner, 'MapUnit* u; void* a; void* b; u8 pad3C[4]; s16 h40;',
         'MapUnit* u; int animation; int duration; u8 pad3C[4]; s16 h40;')
    edit(owner, 'MapUnit* u, void* a, void* b, void* parent)',
         'MapUnit* u, int animation, int duration, void* parent)')
    edit(owner, 'q->a = a;\n    q->b = b;', 'q->animation = animation;\n    q->duration = duration;')
    edit(owner, 'fn_80102D70(MapUnit* u, char* name, void* b, void* parent)',
         'fn_80102D70(MapUnit* u, const char* name, int duration, void* parent)')
    edit(owner, 'extern FE10_PROTO ptr32<void> fn_800F0994(char*);',
         'extern FE10_PROTO int fn_800F0994(const char*);')
    edit(owner, 'return Make2CD8(u, fn_800F0994(name), b, parent);',
         'return Make2CD8(u, fn_800F0994(name), duration, parent);')
    for name in ('evproc.h', 'fn_800EAD10.c', 'fn_800EAEA4.c', 'fn_800EC0C8.c'):
        edit(event / name, 'fn_80102CD8(void*, void *, void *, void *);',
             'fn_80102CD8(void*, int, int, void*);')
    for name in ('800EA408', '800E8F10', '8013CCA4'):
        folder = event if name != '8013CCA4' else GAME / 'rL_80133EB4'
        edit(folder / f'fn_{name}.cpp', 'fn_80102CD8(void*, p32arg, p32arg, p32arg);',
             'fn_80102CD8(void*, int, int, void*);')
    for name, old in (
        ('800EA408', 'const char*, p32arg, p32arg'), ('800E8F10', 'const char*, p32arg, p32arg'),
        ('800EBE80', 'const char*, p32arg, p32arg'), ('800EBB74', 'const char*, p32arg, p32arg'),
        ('800EB988', 'const char*, int, int'), ('800ECCCC_c', 'char*, p32arg, p32arg'),
    ):
        edit(event / f'fn_{name}.cpp', f'fn_80102D70(void*, {old});',
             'fn_80102D70(void*, const char*, int, void*);')
    edit(event / 'fn_800ECCCC.c', 'fn_80102D70(void*, char*, void *, void *);',
         'fn_80102D70(void*, const char*, int, void*);')


def event_script_edits(edit: Edit) -> None:
    m2c = '#include "game/auto/m2c_prelude.h"'
    include = m2c + '\n#include "event_script_proc.h"'
    for name in ('800A2388', '800A3A64', '800A3B80'):
        path = automatic(name)
        edit(path, m2c, include)
        edit(path, 's8 *temp_r3;', 'EventScriptProc *temp_r3;')
        edit(path, 'temp_r3 + 0x30', 'temp_r3->name')
        edit(path, 'M2C_FIELD(temp_r3, s8 *, 0x4F)', 'temp_r3->name[sizeof(temp_r3->name) - 1]')
        edit(path, 'M2C_FIELD(temp_r3, s32 *, 0x50)', 'temp_r3->script')
        edit(path, 'M2C_FIELD(temp_r3, M2C_UNK **, 0x54)', 'temp_r3->vm')
        edit(path, 'M2C_FIELD(temp_r3, s8 *, 0x58)', 'temp_r3->pending')
    edit(automatic('800A3B80'), 'fn_800A3B80(s32 arg0)', 'fn_800A3B80(EventScriptProc *arg0)')
    edit(automatic('800A3B80'), 'arg0 + 0x30', 'arg0->name')
    reader = automatic('800A22A8')
    edit(reader, m2c, include)
    edit(reader, 'fn_800A22A8(s8 *arg0)', 'fn_800A22A8(EventScriptProc *arg0)')
    edit(reader, 'fn_800C357C() != 6', 'FE10_PTRINT(fn_800C357C()) != 6')
    edit(reader, 'fn_801D0E18(char *);', 'fn_801D0E18(void *);')
    edit(reader, 'M2C_FIELD(arg0, u8 *, 0x58)', 'arg0->pending')
    edit(reader, 'M2C_FIELD(arg0, s32 *, 0x54)', 'arg0->vm')
    edit(reader, 'M2C_FIELD(arg0, s32 *, 0x50)', 'arg0->script')


def resource_edits(edit: Edit) -> None:
    wave_edits(edit)
    buffer_edits(edit)
    message_edits(edit)
    widget_edits(edit)
    animation_edits(edit)
    event_script_edits(edit)
