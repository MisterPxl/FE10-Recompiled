"""Verify the dialogue virtual tables and use their native address points."""

from native_call_overlay import Edit, GAME
from native_dol_vtables import verify_vtables


DIALOGUE_GETTERS = GAME / 'rO_80065D64/fn_8006C2D0.cpp'
HEADER = '#include "native_dol_dialogue.h"'

# The start of each CodeWarrior table, followed by its number of virtual slots.
# Clang's object vptr points at the first method, after the two null words.
VTABLES = {
    'lbl_8037FA80': ((0x8037FA80, 20),),
    'lbl_8037FAD8': ((0x8037FAD8, 20), (0x8037FB30, 20), (0x8037FB88, 35),
                     (0x8037FC1C, 35), (0x8037FCB0, 37), (0x8037FD4C, 35),
                     (0x8037FDE0, 35), (0x8037FE74, 35)),
    'lbl_8037FF08': ((0x8037FF08, 20),),
    'lbl_8037FF60': ((0x8037FF60, 35), (0x8037FFF8, 20)),
    'lbl_80383F28': ((0x80383F28, 34),),
}
ZERO_LAYOUTS = dict.fromkeys(('lbl_803CB7B8', 'lbl_803CB7C8', 'lbl_803CB7F0'), 48)


def dialogue_vtables(dol, segments, symbols, covered, relocations, function_exports):
    regions = verify_vtables(VTABLES, dol, segments, symbols, covered, relocations, function_exports)
    tables = {}
    for label, subtables in regions.items():
        for address, targets in subtables.items():
            name = label if address == symbols[label].address else f'fe10_dialog_vtable_{address:08X}'
            if 'fn_80024E80' in targets and label != 'lbl_80383F28':
                # The shared Wii accessor expects the list before the vptr.
                if 'fe10_dialog_item_at' not in function_exports:
                    raise ValueError(f'{label}: the native dialogue item accessor is missing')
                targets = ['fe10_dialog_item_at' if method == 'fn_80024E80' else method for method in targets]
            tables[name] = targets
    return tables


def dialogue_edits(edit: Edit) -> None:
    edit(DIALOGUE_GETTERS, '#include "game/rO_80065D64/trap.h"',
         '#include "game/rO_80065D64/trap.h"\n' + HEADER)
    edit(DIALOGUE_GETTERS, 'extern u8 lbl_8037FA70[];\n', '')
    edit(DIALOGUE_GETTERS, 'void fn_8006C2D0(u8** p) {\n    *p = lbl_8037FA70 + 0xC0;\n}',
         'void fn_8006C2D0(Fe10DialogEntry* entry) {\n'
         '    entry->vtable = fe10_dialog_vtable_8037FB30;\n}')
    edit(DIALOGUE_GETTERS, 'extern void* fn_800D0864(char*);', 'const char* fn_800D0864(const char*);')
    edit(DIALOGUE_GETTERS, 'void* fn_8006C30C(G* g) { return fn_800D0864(g->sC); }',
         'const char* fn_8006C30C(Fe10DialogMenu* menu) { return fn_800D0864(menu->content.text); }')
    for address in ('8006C32C', '8006C334'):
        edit(DIALOGUE_GETTERS, f'void* fn_{address}(G* g) {{ return fn_800D0864(g->s4); }}',
             f'const char* fn_{address}(Fe10DialogEntry* entry) {{ return fn_800D0864(entry->text); }}')
    for address, field in (('8006C314', 'h10'), ('8006C33C', 'hE'), ('8006C344', 'hC')):
        edit(DIALOGUE_GETTERS, f'int fn_{address}(G2* g) {{ return g->{field}; }}',
             f'int fn_{address}(Fe10DialogMenu* menu) {{ return menu->metrics.{field}; }}')
    edit(DIALOGUE_GETTERS, 'int fn_8006C35C(G2* g)', 'int fn_8006C35C(Fe10DialogMenu* g)')
    for field in ('h10', 'h12'):
        edit(DIALOGUE_GETTERS, f'g->{field}', f'g->metrics.{field}')
    edit(DIALOGUE_GETTERS, 'struct G { u32 f0; char* s4; u32 f8; char* sC; s16 hC_; };\n'
         'struct G2 { u32 f0; char* s4; u32 f8; s16 hC; s16 hE; s16 h10; s16 h12; };\n', '')

    choice = DIALOGUE_GETTERS.with_name('fn_8006AA70.cpp')
    messages = DIALOGUE_GETTERS.with_name('fn_8006BDCC.cpp')
    cursor = DIALOGUE_GETTERS.with_name('fn_8006AA70_cursor.cpp')
    multiline = DIALOGUE_GETTERS.with_name('fn_8006B528.cpp')
    message_layout = DIALOGUE_GETTERS.with_name('fn_8006B870.cpp')
    for path in (choice, messages, cursor, multiline, message_layout):
        edit(path, '#include "game/rO_80065D64/menu.h"',
             '#include "game/rO_80065D64/menu.h"\n' + HEADER)
        edit(path, 'extern Obj8 lbl_804CB570;\nextern Obj8 lbl_804CB578;\n'
             'struct Pos16 { u8 pad[0xC]; void* fC; u8 pad10[0x10]; };\n'
             'extern Pos16 lbl_803CB7B8;\nextern Pos16 lbl_803CB7C8;\nextern Pos16 lbl_803CB7F0;\n'
             'extern void* fn_800D5448(Pos16*, void*, int);',
             'extern void* fn_800D5448(Fe10DialogMenu*, void*, int);')
        edit(path, '#define lbl_803CB7B8m (*(MsgTab*)&lbl_803CB7B8)\n'
             '#define fn_800D5448b(a, b, c) ((Widget*)fn_800D5448((Pos16*)(a), (b), (c)))\n', '')
    for label in ('803CB7B8', '803CB7C8', '803CB7F0'):
        edit(choice, f'lbl_{label}.fC = b;', f'lbl_{label}.content.text = b;')
    caller = GAME / 'rD_8008E3B4/fn_80092D04.cpp'
    for address in ('8006B080', '8006B3C4', '8006B81C'):
        edit(choice, f'void* fn_{address}(void* a, void* b, u32 c, u32 d)',
             f'void* fn_{address}(void* a, const char* b, const char* c, const char* d)')
        edit(caller, f'void fn_{address}(void* parent, char* s, int a, int b);',
             f'void* fn_{address}(void* parent, const char* s, const char* a, const char* b);')
    for label, field in (('804CB570', 'c'), ('804CB578', 'd')):
        edit(choice, f'lbl_{label}.b = {field};', f'lbl_{label}.text = {field};')

    for source, fields in (
        (choice, {'lines': 'content.lines', 'rows': 'rows'}),
        (DIALOGUE_GETTERS.with_name('fn_8006A834.cpp'), {'cols': 'cols'}),
        (cursor, {'cols': 'cols'}),
        (multiline, {'lines': 'content.lines'}),
        (message_layout, {'rows': 'rows', 'sC': 'metrics.hC', 'sE': 'metrics.hE'}),
    ):
        if source == DIALOGUE_GETTERS.with_name('fn_8006A834.cpp'):
            edit(source, '#include "game/rO_80065D64/menu.h"',
                 '#include "game/rO_80065D64/menu.h"\n' + HEADER)
        for field, member in fields.items():
            edit(source, f'm->{field}', f'reinterpret_cast<Fe10DialogMenu*>(m)->{member}')

    edit(messages, '/* lbl_803CB7B8 is the pooled .bss of this translation unit. The original addresses the message entries (+0x50) and\n'
         '   the entry pointer table (+0x70) through their own base registers, so they are separate file statics. sHead stands\n'
         '   for the 0x50 bytes of statics in front of them (the widget templates fn_8006AA70.cpp reaches as lbl_803CB7B8). */\n'
         'static u8 sHead[0x50];\nstatic MsgEnt sEnt[4];\n'
         'static MsgEnt* sTab[6];\nstatic u8 sTpl88[0x10];\nstatic u8 sTpl98[0x10];',
         '')
    edit(messages, 'MsgEnt* e = sEnt;', 'Fe10DialogEntry* e = fe10_dialog_entries;')
    edit(messages, 'MsgEnt** t = sTab;', 'Fe10DialogEntry** t = fe10_dialog_entry_list;')
    for index in range(4):
        edit(messages, f'e[{index}].s =', f'e[{index}].text =')
    edit(messages, 'fn_800D5448b(sTpl88,', 'fn_800D5448(&fe10_dialog_box_88,')
    edit(messages, 'fn_800D5448b(sTpl98,', 'fn_800D5448(&fe10_dialog_box_98,')
    edit(messages, 'Widget* w = fn_800D5448(&fe10_dialog_box_88, fn_8009E898(), 0);',
         'Widget* w = static_cast<Widget*>(fn_800D5448(&fe10_dialog_box_88, fn_8009E898(), 0));')


def dialogue_init_fallback(source: str) -> str:
    if 'void fn_8006C19C(void) {' not in source:
        raise ValueError('fn_8006C19C: unexpected fallback source')
    return '#include "native_dol_dialogue_init.inc"\n'
