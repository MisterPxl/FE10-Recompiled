"""Use the live unit allocation and field layout in the map-range drivers."""

from native_call_overlay import Edit, GAME


RANGE = GAME / 'rB_8002E1C4'
TYPES = '#include "game/rB_8002E1C4/types.h"'
UNIT = '#include "game/rH_80112B48/unit.h"'
HEADER = '#include "range_map_unit.h"'

FULL_VIEW = '''struct MapUnit {
    u8 pad[0xf4];
    void* xf4;
    MapUnit* xf8;
    u8 xfc;
    u8 padfd[0x102 - 0xfd];
    s8 x;
    s8 y;
    u8 pad104[0x10c - 0x104];
    u32 x10c;
};
'''
POSITION_VIEW = '''struct MapUnit {
    u8 pad[0x102];
    s8 x;
    s8 y;
};
'''
HEALTH_VIEW = '''typedef struct MapUnit {
    u8 pad[0x102];
    s8 x;     /* 0x102 */
    s8 y;     /* 0x103 */
    u8 pad104[0x114 - 0x104];
    s8 x114;    /* current HP */
} MapUnit;
'''


def range_driver_edits(edit: Edit) -> None:
    walker = RANGE / 'fn_800392FC.cpp'
    edit(walker, TYPES, HEADER)
    edit(walker, 'struct MapUnit;\n', '')
    edit(walker, '''extern u8* lbl_804CB810;

static inline MapUnit* byId(u8 id) {
    return id ? (MapUnit*)(lbl_804CB810 + (id - 1) * 0x3f0) : 0;
}
''', '')
    edit(walker, 'byId(', 'UnitGet(')
    edit(walker, '''/* Functor runners over the map. The functor's vtable is at +0: slot +8 visits a
 * unit, slot +0xC visits a tile. Direction flags are 8 up, 2 right, 4 down, 1 left. */''',
         '''/* The native vptr starts at visitUnit, followed by visitTile.
 * Direction flags are 8 up, 2 right, 4 down, 1 left. */''')

    for view, sources in (
        (FULL_VIEW, ('fn_800399B0.cpp', 'fn_80039AE4.cpp', 'fn_80039C40.cpp', 'fn_80039F2C.cpp')),
        (POSITION_VIEW, ('fn_8003A3BC.cpp', 'fn_8003AA60.cpp', 'fn_8003B298.cpp')),
        (HEALTH_VIEW, ('fn_8003A1FC.c', 'fn_8003AFF8.c', 'fn_8003B514.c')),
    ):
        for source in sources:
            path = RANGE / source
            edit(path, TYPES, HEADER)
            edit(path, view, '')

    for source in ('fn_80039AE4.cpp', 'fn_80039C40.cpp', 'fn_8003A3BC.cpp'):
        path = RANGE / source
        edit(path, 'extern u8* lbl_804CB810;\n', '')
        edit(path, '''static inline MapUnit* GetUnit(u8 id)
{
    if (id != 0) {
        return (MapUnit*)(lbl_804CB810 + (id - 1) * 0x3f0);
    }
    return 0;
}
''', '')
        edit(path, 'GetUnit(id)', 'UnitGet(id)')

    carried = RANGE / 'fn_800399B0.cpp'
    for old, new in (('->x10c', '->flags10C'), ('->xf4', '->team'), ('->xfc', '->padFC'),
                     ('u->xf8', 'fe10_range_carried_unit(u)'), ('t->xf8', 'fe10_range_carried_unit(t)')):
        edit(carried, old, new)
    edit(RANGE / 'fn_80039F2C.cpp', 'f.u->xf8', 'fe10_range_carried_unit(f.u)')
    edit(RANGE / 'fn_8003B514.c', 'f.u->x114', 'f.u->hp')

    # This map-action consumer includes statefn.h, which declares its own opaque MapUnit.
    # Keep that interface opaque and use Unit for the indexed target.
    action = RANGE / 'fn_8003F7A0.cpp'
    edit(action, '#include "game/rB_8002E1C4/statefn.h"\n}', '#include "game/rB_8002E1C4/statefn.h"\n}\n'
         + UNIT + '\n#include "unit_side_list.h"')
    edit(action, 'extern u8* lbl_804CB810;\n', '')
    edit(action, '''static inline u8* GetUnit(u8 id)
{
    if (id != 0) {
        return lbl_804CB810 + (id - 1) * 0x3f0;
    }
    return 0;
}

''', '')
    edit(action, '    u8* u;\n    s8 x = lbl_803CAB38.x934;',
         '    s8 x = lbl_803CAB38.x934;')
    edit(action, '    u = GetUnit(lbl_803EC898.grid[idx]);',
         '    Unit* u = UnitGet(lbl_803EC898.grid[idx]);')
    edit(action, '((u8*)*(void**)(u + 0xf4))[8]', 'fe10_unit_side_index(u->team)')
    edit(action, 'void fn_80026C44(BState* b, MapUnit* a, u8* d);',
         'void fn_80026C44(BState* b, MapUnit* a, Unit* d);')
    edit(action, 'void fn_8003DD6C(void* p, u8* u, int a, int b, int c);',
         'void fn_8003DD6C(void* p, Unit* u, int a, int b, int c);')
