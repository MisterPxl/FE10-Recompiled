"""Materialize the native-only edits as a Clang virtual file overlay."""

import json
from pathlib import Path
import re

from native_actor_tint_overlay import actor_tint_edits
from native_archive_overlay import archive_edits, archive_lock_edits
from native_audio_lifecycle_overlay import audio_lifecycle_edits
from native_audio_sdk_overlay import audio_sdk_edits
from native_nw4r_overlay import nw4r_edits
from native_nw4r_sap_approximation import sap_edits
from native_compat_overlay import compat_edits
from native_auto_result_types_overlay import auto_result_types_edits
from native_battle_animation_overlay import battle_animation_edits
from native_bitfield_exceptions_overlay import bitfield_exception_edits
from native_bitfield_overlay import bitfield_edits
from native_battle_scene_overlay import battle_scene_edits
from native_battle_terrain_overlay import battle_terrain_edits
from native_call_overlay import call_edits
from native_callback_overlay import callback_edits
from native_callback_types_overlay import callback_types_edits
from native_camera_draw_overlay import camera_draw_edits
from native_card_selector_overlay import card_selector_edits
from native_cmb_overlay import cmb_edits
from native_combat_effect_tail_overlay import combat_effect_tail_edits
from native_combat_state_overlay import combat_state_edits
from native_cursor_callback_overlay import cursor_callback_edits
from native_dialogue_render_overlay import dialogue_render_edits
from native_dol_records_overlay import dol_record_edits
from native_dol_dialogue import dialogue_edits
from native_dvd_overlay import dvd_edits
from native_range_drivers_overlay import range_driver_edits
from native_range_unit_overlay import range_unit_edits
from native_effect_layout_overlay import effect_layout_edits
from native_engine_types_overlay import engine_types_edits
from native_engine_tail_types_overlay import engine_tail_types_edits
from native_final_calls_overlay import final_call_edits
from native_gx_overlay import gx_edits
from native_link_ownership import native_source_ownership
from native_lifecycle_types_overlay import lifecycle_types_edits
from native_map_decor_overlay import map_decor_edits
from native_menu_lists_overlay import menu_list_edits
from native_menu_storage_overlay import menu_storage_edits
from native_movie_caption_overlay import movie_caption_edits
from native_unit_slot_overlay import unit_slot_edits
from native_misc_tail_types_overlay import misc_tail_types_edits
from native_odr_overlay import odr_edits
from native_pad_overlay import pad_edits
from native_clock_overlay import bus_clock_edits
from native_math_overlay import math_edits, return_width_edits
from native_static_init_overlay import (drive_status_edits, idle_edits, save_log_edits, scene_object_edits,
                                       static_init_edits)
from native_thread_overlay import thread_edits
from native_proc_callback_types_overlay import proc_callback_types_edits
from native_portrait_tail_types_overlay import portrait_tail_types_edits
from native_proc_group_overlay import proc_group_edits
from native_proc_commands_overlay import proc_command_edits
from native_proc_payload_overlay import proc_payload_edits
from native_float_abi_overlay import float_abi_edits
from native_proc_resource_overlay import proc_resource_edits
from native_remaining_core_overlay import remaining_core_edits
from native_remaining_engine_overlay import remaining_engine_edits
from native_remaining_interfaces_overlay import remaining_interfaces_edits
from native_remaining_scripts_overlay import remaining_scripts_edits
from native_remaining_ui_overlay import remaining_ui_edits
from native_render_queue_overlay import render_queue_edits
from native_resource_overlay import resource_edits
from native_roster_overlay import roster_edits
from native_save_overlay import save_edits
from native_scalar_compat_overlay import scalar_compat_edits
from native_script_resource_types_overlay import script_resource_types_edits
from native_script_tail_types_overlay import script_tail_types_edits
from native_small_call_types_overlay import small_call_types_edits
from native_support_tables_overlay import support_table_edits
from native_text_render_overlay import text_render_edits
from native_thp_overlay import thp_edits
from native_thread_types_overlay import SOURCE_CPP as THREAD_CPP_SOURCES, thread_types_edits
from native_ui_compile_overlay import NATIVE_CPP_SOURCES as UI_CPP_SOURCES, ui_compile_edits
from native_ui_tail_types_overlay import ui_tail_types_edits
from native_unit_references_overlay import unit_reference_edits
from native_vm_overlay import command_edits, vm_edits


ROOT = Path(__file__).resolve().parents[3]
MEMORY_RANGES = ROOT / 'native-port/memory_ranges.h'
NATIVE_CPP_SOURCES = UI_CPP_SOURCES | THREAD_CPP_SOURCES
SCRIPT_DIRECTORY = Path('src/game/rD_8008E3B4')
SCRIPT_SOURCES = tuple(SCRIPT_DIRECTORY / name for name in (
    'script.h', 'fn_80092D04.cpp', 'fn_80092F74.cpp', 'fn_80095514.cpp'))
WII_CHECK = (
    '#define IsValidPtr(p) \\\n'
    '    (((u32)(p) >= 0x80000000 && (u32)(p) < 0x81800000) || '
    '((u32)(p) >= 0x90000000 && (u32)(p) < 0x98000000))'
)
NATIVE_CHECK = '#define IsValidPtr(p) fe10_native_memory_contains(FE10_PTRINT(p))'


def native_pointer_sources(
    tree: Path,
    clang: Path | None = None,
    workers: int | None = None,
) -> dict[Path, str]:
    game = Path('src/game')
    edits: dict[Path, str] = {}

    def edit(relative: Path, old: str, new: str) -> None:
        source = edits.get(relative)
        if source is None:
            source = (tree / relative).read_text(encoding='utf-8')
        if old not in source:
            raise SystemExit(f'{relative.as_posix()}: native edit no longer applies to {old!r}')
        edits[relative] = source.replace(old, new)

    for relative in SCRIPT_SOURCES:
        edit(relative, WII_CHECK, NATIVE_CHECK)

    # Keep the byte offsets, with pointer arguments at both ends of the C ABI.
    path = game / 'auto/80000000/fn_8000D0E0.c'
    edit(path, 's8 *arg0, s32 arg1, s32 arg2, s32 arg3) {',
         'void *arg0, void *node, u32 arg2, void *transform) {\n'
         '    u8 *arg1 = node;\n    u8 *arg3 = transform;')
    edits[path], copy_count = re.subn(r'(fn_8017F4(?:80|A0)\()(arg3[^,]*), (arg1[^,]*),',
                                    r'\1(u32 *)(\2), (u32 *)(\3),', edits[path])
    if copy_count != 10:
        raise SystemExit(f'{path.as_posix()}: expected ten copies of word-aligned blocks')
    edit(game / 'rA_800068A0/fn_8000C920.cpp',
         'fn_8000D0E0(NAnm* o, ptr32<const void>, u32 f, ptr32<const void>);',
         'fn_8000D0E0(void* o, void* node, u32 f, void* transform);')

    # Stream adapters originally used GPR-sized integers for buffer and stream addresses.
    for folder, names in {
        '80060000': ('80063BE0', '80063BF4', '80063C08', '80063C1C'),
        '80100000': ('801093EC', '801093FC'),
        '80110000': ('80111210', '80111220'),
        '80240000': ('8024CC5C', '8024CC70', '8024CC84', '8024CC98'),
    }.items():
        for name in names:
            path = game / f'auto/{folder}/fn_{name}.c'
            edit(path, '(s32 arg0, s32 arg1) {', '(void *buffer, void *arg1) {\n    u8 *arg0 = buffer;')
    for folder, name in (('80040000', '8004A424'), ('80100000', '80106CA8'), ('80100000', '8010E890')):
        edit(game / f'auto/{folder}/fn_{name}.c', '(s8 *arg0, s32 arg1) {',
             '(void *record, void *arg1) {\n    s8 *arg0 = record;')
    for name in ('8017DA3C', '8017DA48'):
        edit(game / f'auto/80170000/fn_{name}.c', f'fn_{name}(int a)', f'fn_{name}(void *a)')
    edit(game / 'auto/80240000/fn_8024C434.c', 'fn_8017DA48(int);', 'fn_8017DA48(void *);')
    for path, declarations in {
        'rC2_8005259C/fn_80062AE8.cpp': ('fn_8010E890(void* p, ptr32<const void>);',),
        'rH_80112B48/fn_801213D0.cpp': (
            'fn_801093EC(ptr32<const void>, ptr32<const void>);',
            'fn_801093FC(ptr32<const void>, ptr32<const void>);',
            'fn_80111210(ptr32<const void>, ptr32<const void>);',
            'fn_80111220(ptr32<const void>, ptr32<const void>);',
            'fn_80106CA8(void*, ptr32<const void>);'),
        'rS_8023FD30/fn_8024BCAC.cpp': ('fn_8004A424(void*, ptr32<const void>);',
                                      'fn_8017DA3C(ptr32<const void>);', 'fn_8017DA48(ptr32<const void>);'),
    }.items():
        for declaration in declarations:
            edit(game / path, declaration, declaration.replace('ptr32<const void>', 'void*'))

    # Proc parents share one slot with small root indices. Compare and index at host width.
    proc = game / 'rJ_800799AC'
    for name in ('fn_80081050.cpp', 'proc_pm.h'):
        edit(proc / name, '(u32)parent', 'FE10_PTRINT(parent)')
    for name in ('proc_inl.h', 'fn_80085FC4.cpp', 'fn_80087F78.cpp', 'fn_80088948.cpp'):
        edit(proc / name, '(u32)p->parent', 'FE10_PTRINT(p->parent)')
    edit(proc / 'fn_80081050.cpp', '(int)parent < 0', 'FE10_PTRINT(parent) >= 10')
    for name, script, index in (
        ('auto/800A0000/fn_800A2388.c', '80381BF0', 2),
        ('auto/800A0000/fn_800A29C4.c', '80381DD0', 4),
        ('auto/800A0000/fn_800A2CDC.c', '80381DE8', 3),
        ('auto/800A0000/fn_800A2D0C.c', '80381DFC', 3),
        ('auto/800A0000/fn_800A2D3C.c', '80381E10', 3),
        ('auto/800A0000/fn_800A3A64.c', '80381BF0', 2),
        ('auto/800A0000/fn_800A3B80.c', '80381BF0', 2),
        ('auto/800C0000/fn_800C92CC.c', '803829A0', 6),
        ('auto/800C0000/fn_800CDF44.c', '803832E0', 3),
        ('auto/80170000/fn_80174FC4.c', '80387810', 9),
        ('auto/80170000/fn_80175008.c', '80387860', 9),
        ('rB_8002E1C4/fn_800300B4.c', '80379448', 4),
        *((f'rE_800E5DE4/fn_{name}.c', '80385120', 3) for name in ('801006F0', '801010F0', '80101568')),
    ):
        edit(game / name, f'fn_80081050(lbl_{script}, {index})',
             f'fn_80081050(lbl_{script}, (void *)FE10_PTRINT({index}))')
    edit(game / 'rI_801DD7D4/fn_8021C278.cpp', 'lbl_8038F7BC, (int)par)',
         'lbl_8038F7BC, FE10_PTRINT(par))')

    # These tile metadata slots carry integral tags through an opaque pointer parameter.
    for path, coordinates, tags in (
        ('auto/80170000/fn_801727F8.c', 'arg1, arg2, 0', ('M2C_FIELD(arg0, u8 *, 8)',)),
        ('auto/80170000/fn_80172B18.c', 'arg1, arg2, 0', ('0xB', '0xC')),
        ('auto/80170000/fn_80172C10.c', 'var_r28, var_r29, 0', ('var_r30',)),
        ('auto/80170000/fn_80172DF4.c', 'arg1, arg2, 0', ('M2C_FIELD(arg0, s32 *, 4)',)),
        ('rB_8002E1C4/fn_8003B6D0.c', 'x, y, 0', ('self->x8',)),
        ('rB_8002E1C4/fn_8003B8B0.c', 'x, y, v', ('2',)),
        ('rB_8002E1C4/range.h', 't->x, t->y, t->xfc', ('mode',)),
        ('rB_8002E1C4/fn_8003B8EC.c', 'x, y, 0', ('1', '2')),
        ('rB_8002E1C4/fn_8003B8EC.c', 'x, y, v', ('(u8)fn_80120928(self->u, t)',)),
        ('rB_8002E1C4/fn_8003C4F0.c', 'p->x, p->y, 0', ('4',)),
    ):
        for tag in tags:
            call = f'fn_800CFC50(lbl_803E7320, {coordinates}, '
            edit(game / path, f'{call}{tag});', f'{call}(void *)FE10_PTRINT((u32)({tag})));')

    for name in ('801D23AC', '801D2C5C'):
        # fn_800D4228 returns a host pointer, distinct from the original 32-bit fields loaded nearby.
        edit(game / f'auto/801D0000/fn_{name}.c', 's32 temp_r3;', 'void *temp_r3;')

    # These cursors are host pointers. Retain the full address while aligning or adding displacements.
    for name in ('80108660', '8010B964', '8010C8EC'):
        edit(game / f'rP_80105B04/fn_{name}.cpp', '(((u32)s + 3) & ~3)',
             '((FE10_PTRINT(s) + 3) & ~FE10_PTRINT(3))')
    edit(game / 'rN_8025EEF0/fn_8026C1C8.cpp', '(((u32)r.cur + 0x13) & ~3)',
         '((FE10_PTRINT(r.cur) + 0x13) & ~FE10_PTRINT(3))')
    edit(game / 'rR_80175E5C/fn_801D0EC0.cpp', 'vm->pc = (u8*)(k + (int)vm->pc - 2);',
         'vm->pc += k - 2;')

    path = game / 'rH_80112B48/fn_80118F48.cpp'
    edit(path, 'extern FE10_P32(char) fn_80109A88(void*);', 'extern u32 fn_80109A88(void*);')
    edit(path, 'fn_801194FC(fn_80109A88(&r))', 'fn_801194FC((char*)fe10_p32(fn_80109A88(&r)))')
    edit(path, '(char*)p->unk0 + 4', '(char*)p->unk0.get() + 4')

    # Menu process fields at 0x40 and 0x4c occupy four bytes each in the Wii layout.
    # The consumers at 0x4c pass a process pointer and the ones at 0x40 look up a named window.
    auto = game / 'auto/801D0000'
    for path in sorted((tree / auto).glob('fn_801D*.c')):
        relative = path.relative_to(tree)
        source = edits.get(relative) or path.read_text(encoding='utf-8')
        updated = re.sub(r'(fn_800893(?:C4|D4|AC)\()M2C_FIELD\(arg0, s32 \*, 0x4C\)',
                         r'\1fe10_native_ptr32_load(arg0 + 0x4C)', source)
        updated = re.sub(r'(fn_800893C4\()\*\(s32\*\)\((arg0|p)\s*\+\s*0x4C\)',
                         r'\1fe10_native_ptr32_load(\2 + 0x4C)', updated)
        updated = re.sub(r'fn_800D4228\(M2C_FIELD\((arg0|temp_r3), s32 \*, 0x40\)\)',
                         r'fn_800D4228((char *)fe10_native_ptr32_load(\1 + 0x40))', updated)
        if updated != source:
            edits[relative] = updated
    for name in ('801D237C', '801D2E60', '801D31DC'):
        path = auto / f'fn_{name}.c'
        edit(path, '*(s32*)(arg0 + 0x40)', 'fe10_native_ptr32_load(arg0 + 0x40)')
        edit(path, 's32 v', 'void *v')
    for name in ('801D2F8C', '801D30B8'):
        path = auto / f'fn_{name}.c'
        edit(path, 't = *(s32*)(p+0x40);', 't = fe10_native_ptr32_load(p + 0x40);')
        edit(path, 's32 t;', 'void *t;')
    for name in ('801D23AC', '801D2C5C'):
        path = auto / f'fn_{name}.c'
        edit(path, 'M2C_FIELD(arg0, M2C_UNK **, 0x40) = temp_r31;',
             'fe10_native_ptr32_store(arg0 + 0x40, temp_r31);')
        edit(path, 'M2C_FIELD(arg0, M2C_UNK **, 0x40)', 'fe10_native_ptr32_load(arg0 + 0x40)')
    edit(auto / 'fn_801D390C.c', 'M2C_FIELD(arg0, s8 **, 0x4C)', 'fe10_native_ptr32_load(arg0 + 0x4C)')
    edit(game / 'rR_80175E5C/fn_801D41FC.cpp', 'F(p, void*, 0x4C) = m;',
         'fe10_native_ptr32_store(p + 0x4C, m);')
    archive_edits(tree, edit)
    call_edits(edit)
    callback_edits(edit)
    resource_edits(edit)
    vm_edits(edit)
    command_edits(edit)
    roster_edits(edit)
    remaining_core_edits(edit)
    remaining_scripts_edits(edit)
    remaining_engine_edits(edit)
    remaining_interfaces_edits(edit)
    effect_layout_edits(edit)
    combat_state_edits(edit)
    remaining_ui_edits(edit)
    cmb_edits(edit)
    unit_reference_edits(edit)
    battle_scene_edits(edit)
    battle_terrain_edits(edit)
    proc_resource_edits(edit)
    render_queue_edits(edit)
    dialogue_render_edits(edit)
    menu_storage_edits(edit)
    battle_animation_edits(edit)
    proc_group_edits(edit)
    proc_command_edits(edit)
    text_render_edits(edit)
    card_selector_edits(edit)
    archive_lock_edits(edit)
    dvd_edits(edit)
    map_decor_edits(edit)
    actor_tint_edits(edit)
    support_table_edits(edit)
    script_resource_types_edits(edit)
    ui_compile_edits(edit)
    engine_types_edits(edit)
    callback_types_edits(edit)
    lifecycle_types_edits(edit)
    audio_lifecycle_edits(edit)
    audio_sdk_edits(edit)
    nw4r_edits(edit)
    sap_edits(edit)
    compat_edits(edit)
    auto_result_types_edits(edit)
    thread_types_edits(edit)
    camera_draw_edits(edit)
    scalar_compat_edits(edit)
    small_call_types_edits(edit)
    proc_callback_types_edits(edit)
    portrait_tail_types_edits(edit)
    misc_tail_types_edits(edit)
    engine_tail_types_edits(edit)
    ui_tail_types_edits(edit)
    script_tail_types_edits(edit)
    cursor_callback_edits(edit)
    combat_effect_tail_edits(edit)
    menu_list_edits(edit)
    final_call_edits(edit)
    dol_record_edits(edit)
    dialogue_edits(edit)
    pad_edits(edit)
    thread_edits(edit)
    math_edits(edit)
    return_width_edits(edit)
    static_init_edits(edit)
    scene_object_edits(edit)
    save_log_edits(edit)
    drive_status_edits(edit)
    idle_edits(edit)
    bus_clock_edits(tree, edit)
    range_driver_edits(edit)
    range_unit_edits(edit)
    gx_edits(edit)
    save_edits(edit)
    thp_edits(edit)
    movie_caption_edits(edit)
    unit_slot_edits(edit)
    display = game / 'rJ_800799AC/fn_8008BDDC.cpp'
    edit(display, '#define BUS_CLOCK (*(u32*)0x800000F8)',
         '#include "os_clock.h"\n#define BUS_CLOCK FE10_WII_BUS_CLOCK_HZ')
    # Clang passes the four GXColor channels by value on Windows x64.
    edit(display, '#include "game/rJ_800799AC/types.h"',
         '#include "game/rJ_800799AC/types.h"\n#include "native_render_color.h"')
    edit(display, 'void fn_80304C74(u32* color, u32 z);', 'void fn_80304C74(fe10_rgba color, u32 z);')
    edit(display, 'u32 c = 0;\n        fn_80304C74(&c, 0xFFFFFF);',
         'fe10_rgba c = {0};\n        fn_80304C74(c, 0xFFFFFF);')
    edit(display, 'void fn_8032FAD0(void);',
         'bool fe10_aurora_begin_frame(void);\nvoid fe10_aurora_end_frame(void);\nvoid fn_8032FAD0(void);')
    edit(display, '    fn_8032FAD0();\n    switch',
         '    fn_8032FAD0();\n    if (!fe10_aurora_begin_frame())\n'
         '        OSPanic("video.cpp", 0xf6, "DisplayInit: Aurora could not begin a frame");\n    switch')
    edit(display, '    fn_80304EE4(fn_802356B4(), 1);',
         '    fn_80304EE4(fn_802356B4(), 1);\n    fe10_aurora_end_frame();')
    demo_video = game / 'rI_801DD7D4/fn_80234F1C.cpp'
    edit(demo_video, '    lines = fn_80304BA8(fn_80304978(lbl_804CBF28->a6, lbl_804CBF28->a8));\n'
         '    fn_80304770(0, 0, lbl_804CBF28->a4, lbl_804CBF28->a6);',
         '    fn_80304770(0, 0, lbl_804CBF28->a4, lbl_804CBF28->a6);\n'
         '    lines = fn_80304BA8(fn_80304978(lbl_804CBF28->a6, lbl_804CBF28->a8));')
    scene = game / 'rQ_80163178/fn_801658E4.cpp'
    edit(scene, '#include "game/rQ_80163178/common.h"',
         '#include "game/rQ_80163178/common.h"\n#include "native_render_color.h"')
    edit(scene, 'void fn_80304C74(int*, int);', 'void fn_80304C74(fe10_rgba, u32);')
    edit(scene, 'void fn_8017534C(u8* p) {\n    int c;', 'void fn_8017534C(u8* p) {')
    edit(scene, 'c = 0;\n    fn_80304C74(&c, 0xFFFFFF);',
         'fe10_rgba c = {0};\n    fn_80304C74(c, 0xFFFFFF);')
    graphics = game / 'rA_800068A0/fn_80017D6C.c'
    edit(graphics, 'extern void fn_80304C74(GColor*, u32);', 'extern void fn_80304C74(GColor, u32);')
    edit(graphics, 'fn_80304C74(&c, 0xFFFFFF);', 'fn_80304C74(c, 0xFFFFFF);')
    demo = game / 'rI_801DD7D4/fn_802352C8.cpp'
    edit(demo, '#include "game/rI_801DD7D4/types.h"',
         '#include "game/rI_801DD7D4/types.h"\n#include "memory_ranges.h"')
    edit(demo, 'extern u32 lbl_804CBF20, lbl_804CBF30, lbl_804CBF2C, lbl_804CBF34, lbl_804CBF3C;\n'
         'extern void* lbl_804CBF40;',
         'extern u32 lbl_804CBF20, lbl_804CBF2C, lbl_804CBF3C, lbl_804CBF40;\n'
         'extern void *lbl_804CBF30, *lbl_804CBF34;')
    edit(demo, '    lbl_804CBF30 = RUP32(lbl_804CBF20 + 0x80000);\n'
         '    lbl_804CBF2C = sz;\n    lbl_804CBF34 = RUP32(lbl_804CBF30 + sz);\n'
         '    OSSetMEM1ArenaLo(RUP32(lbl_804CBF34 + sz));',
         '    const u32 first = RUP32(lbl_804CBF20 + 0x80000);\n'
         '    const u32 second = RUP32(first + sz);\n'
         '    OSSetMEM1ArenaLo(RUP32(second + sz));\n'
         '    lbl_804CBF2C = sz;\n'
         '    lbl_804CBF30 = fe10_native_archive_decode(first);\n'
         '    lbl_804CBF34 = fe10_native_archive_decode(second);')
    edit(demo, '        lbl_804CBF40 = MEMCreateExpHeapEx(k, 0x780000, 4);\n'
         '        if (lbl_804CBF40 == NULL)',
         '        h = MEMCreateExpHeapEx(k, 0x780000, 4);\n'
         '        lbl_804CBF40 = fe10_native_archive_encode(h);\n'
         '        if (h == NULL)')
    edit(demo, 'void fn_800785FC(const char*, u32);', 'int fn_800785FC(const char*, u32);')

    # All users of the game's recursive heap mutex share the Windows lock.
    for folder, name, suffix, header in (
        ('rJ_800799AC', '80077F98', 'cpp', 'game/rJ_800799AC/types.h'),
        ('rJ_800799AC', '800785FC', 'cpp', 'game/rJ_800799AC/types.h'),
        ('rJ_800799AC', '80079088', 'cpp', 'game/rJ_800799AC/types.h'),
        ('auto/80070000', '80078CCC', 'c', 'game/auto/m2c_prelude.h'),
        ('auto/80070000', '80078D9C', 'c', 'game/auto/m2c_prelude.h'),
    ):
        heap = game / f'{folder}/fn_{name}.{suffix}'
        edit(heap, f'#include "{header}"', f'#include "{header}"\n#include "windows_arenas.h"')
        edit(heap, 'fn_8031DD44(lbl_803CD8A8 + 4);', 'fe10_native_game_heap_lock();')
        edit(heap, 'fn_8031DE20(lbl_803CD8A8 + 4);', 'fe10_native_game_heap_unlock();')
    heap_create = game / 'rJ_800799AC/fn_800785FC.cpp'
    edit(heap_create, 'fn_802910CC(h->name, name, 0xB);', '__builtin_strncpy(h->name, name, 0xB);')
    edit(game / 'auto/80070000/fn_80079990.c',
         '    fn_8031DD0C(&lbl_803CD8A8[1], lbl_80380888);\n', '')
    proc_payload_edits(tree, edits)
    float_abi_edits(tree, edits)
    native_source_ownership(tree, edits)
    # Bit-field exceptions (WStr, small-string flag), then bit-field reversal, then ODR isolation last
    # so Clang inspects the exact source text that the native build will compile.
    bitfield_exception_edits(tree, edits)
    bitfield_edits(tree, edits)
    odr_edits(tree, edits, clang=clang, workers=workers)
    return edits


def create_overlay(
    tree: Path,
    out: Path,
    clang: Path | None = None,
    workers: int | None = None,
) -> tuple[Path, dict[str, Path]]:
    files: dict[str, Path] = {}
    for relative, source in native_pointer_sources(tree, clang=clang, workers=workers).items():
        patched = out / 'native-overlay' / relative
        patched.parent.mkdir(parents=True, exist_ok=True)
        patched.write_text(source, encoding='utf-8', newline='\n')
        files[relative.as_posix()] = patched

    overlay = out / 'native-overlay.json'
    overlay.write_text(json.dumps({
        'version': 0,
        'use-external-names': False,
        'roots': [{'type': 'file', 'name': (tree / relative).as_posix(), 'external-contents': path.as_posix()}
                  for relative, path in files.items()],
    }, indent=2) + '\n', encoding='utf-8')
    return overlay, files
