"""Use native contracts for inventory, map effects, and process-tree visitors."""

from native_call_overlay import Edit, GAME, automatic


UI = GAME / 'rI_801DD7D4'
MAP = GAME / 'rL_80133EB4'
SCRIPT = GAME / 'rK_800CF8BC'
ITEM_FILTER = '#include "native_inventory_filter.h"'
UNIT = '#include "game/rH_80112B48/unit.h"'
COMBAT = '#include "combat_action_state.h"'
MAP_TYPES = '#include "game/rL_80133EB4/map3d.h"'
PROC_LAYOUT = '#include "proc_layout.h"'


def ui_tail_types_edits(edit: Edit) -> None:
    inventory_filters(edit)
    map_processes(edit)
    unit_list_predicate(edit)
    model_callback(edit)
    process_tree(edit)


def inventory_filters(edit: Edit) -> None:
    menu = UI / 'fn_801E9270.cpp'
    include = '#include "game/rI_801DD7D4/types.h"'
    edit(menu, include, include + '\n' + ITEM_FILTER + '\n' + UNIT)
    edit(menu, 'FE10_PROTO int fn_8012B120(void*, p32arg);\n', '')
    edit(menu, 'int fn_8012B120(void*, int);\n', '')
    edit(menu, 'extern "C" {', 'extern "C" {\nint fn_8012B120(Unit*, void*);')
    edit(menu, 'typedef struct Slot { u32 id; u8 pad[0x24]; } Slot;\n'
         'typedef struct UnitS { u8 pad[0x1bc]; Slot items[7]; } UnitS;', '')
    edit(menu, 'UnitS* x5c;', 'Unit* x5c;')
    edit(menu, 'u8 (*x74)(void*, void*);', 'Fe10InventoryFilter x74;')
    edit(menu, 'void* x78;\n} LMenu;', 'Unit* x78;\n} LMenu;\n'
         'FE10_INVENTORY_FILTER_OFFSET(LMenu);')
    edit(menu, 'Slot*', 'Inv*')
    edit(menu, '->items', '->inv')
    edit(menu, 's[i].id == 0', 's[i].item == 0')
    edit(menu, '*(u32*)((u8*)s + (k - 1) * 0x28) != 0', 's[k - 1].item != 0')
    edit(menu, '''int fn_801E9C08(LMenu* o, int* a) {
    if (o->x74 != NULL) {
        return o->x74(a, o->x78) != 0;
    }
    return fn_8012B120(o->x5c, *a);
}''', '''int fn_801E9C08(LMenu* o, Inv* item) {
    if (o->x74 != NULL) {
        return o->x74(item, o->x78) != 0;
    }
    return item && fn_8012B120(o->x5c, item->item);
}''')

    for symbol in ('801F4148', '801F7110', '801F2228'):
        path = UI / f'fn_{symbol}.cpp'
        headers = [ITEM_FILTER]
        if symbol == '801F4148':
            headers.append(UNIT)
        if symbol == '801F7110':
            headers.append(COMBAT)
        edit(path, include, include + '\n' + '\n'.join(headers))
        edit(path, 'void* x74;', 'Fe10InventoryFilter x74;')
        arg = {'801F4148': 'void*', '801F7110': 'u32', '801F2228': 'p32arg'}[symbol]
        edit(path, f'{arg} x78;', 'Unit* x78;')
        name = 'IM' if symbol == '801F2228' else 'LM'
        edit(path, f'}} {name};', f'}} {name};\nFE10_INVENTORY_FILTER_OFFSET({name});')
    writer = UI / 'fn_801F4148.cpp'
    edit(writer, '''#if TARGET_PC
FE10_PROTO int fn_8012C998(void*, p32arg);
FE10_PROTO int fn_8012C8BC(void*, p32arg);
#else
int fn_8012C998(void*, int);
int fn_8012C8BC(void*, int);
#endif''', '''int fn_8012C998(Unit*, u8*);
int fn_8012C8BC(Unit*, u8*);''')
    edit(writer, '    void* x0;\n    void* x4;', '    Unit* x0;\n    Unit* x4;')
    edit(writer, 'lmFilter(LM* m, void* f, void* a)', 'lmFilter(LM* m, Fe10InventoryFilter f, Unit* a)')
    edit(writer, 'typedef struct Slot { u32 id; u8 x4; u8 b7 : 1; u8 pad : 7; } Slot;\n', '')
    for callback in ('801F72A0', '801F7F28'):
        edit(writer, f'u8 fn_{callback}(Slot* s, void* a)', f'int fn_{callback}(Inv* s, Unit* a)')
    edit(writer, 'BOOL fn_801F77BC(Slot* s)', 'int fn_801F77BC(Inv* s, Unit*)')
    edit(writer, 's->id', 's->item')
    edit(writer, 's->b7', 's->equipped')

    writer = UI / 'fn_801F7110.cpp'
    edit(writer, 'void* fn_801FB050(void*);', 'int fn_801FB050(Inv*, Unit*);')
    edit(writer, 'lmFilter(LM* m, void* f, u32 v)', 'lmFilter(LM* m, Fe10InventoryFilter f, Unit* v)')
    edit(writer, 'lmFilter(m, fn_801FB050, *(u32*)lbl_803CA870);',
         'lmFilter(m, fn_801FB050, reinterpret_cast<CombatActionState*>(lbl_803CA870)->unit);')
    writer = UI / 'fn_801F2228.cpp'
    edit(writer, 'void fn_801F7F28(void* p, void* arg);', 'int fn_801F7F28(Inv*, Unit*);')
    edit(writer, 'setCB(IM* b, void (*f)(void*, void*), p32arg k) { b->x74 = (void*)f;',
         'setCB(IM* b, Fe10InventoryFilter f, Unit* k) { b->x74 = f;')
    edit(writer, 'setCB(w, fn_801F7F28, FE10_PTRINT(lbl_803CA870.unit));',
         'setCB(w, fn_801F7F28, lbl_803CA870.unit);')

    writer = UI / 'fn_801FB194.cpp'
    edit(writer, include, include + '\n' + ITEM_FILTER)
    edit(writer, 'void* x74;\n    u32 x78;\n} LM;', 'Fe10InventoryFilter x74;\n    Unit* x78;\n} LM;\n'
         'FE10_INVENTORY_FILTER_OFFSET(LM);')
    edit(writer, 'setF(LM* m, void* f, u32 a)', 'setF(LM* m, Fe10InventoryFilter f, Unit* a)')

    filter_source = UI / 'fn_801FB050.cpp'
    edit(filter_source, include, include + '\n' + UNIT)
    edit(filter_source, 'struct Inv { int id; u8 b4; u8 b0 : 3; u8 bit10 : 1; u8 b4_ : 4; };',
         'struct ItemFlags { u32 high, low; };')
    edit(filter_source, 'u64* fn_801116B8(Inv*);\nBOOL fn_801FB050(Inv* e)',
         'ItemFlags* fn_801116B8(Inv*);\nint fn_801FB050(Inv* e, Unit*)')
    edit(filter_source, 'e->id', 'e->item')
    edit(filter_source, '(*(u32*)fn_801116B8(e) & 0x20000)', '(fn_801116B8(e)->high & 0x20000)')
    edit(filter_source, '*fn_801116B8(e) & 4', 'fn_801116B8(e)->low & 4')


def unit_list_predicate(edit: Edit) -> None:
    for filename in ('fn_80213F8C.cpp', 'fn_wf.h', 'fn_shop.h'):
        path = UI / filename
        edit(path, 'void* a7c; int a80;', 'int (*a7c)(void*); int a80;')
    path = UI / 'fn_80213F8C.cpp'
    edit(path, 'void fn_80214618(void* p);', 'int fn_80214618(void* p);')
    for size, name in (('84', 'L84'), ('6c', 'L6C')):
        edit(path, f'({name}*)fn_80079150(0x{size})', f'({name}*)fn_80079150(sizeof({name}))')
    for filename in ('fn_80225DB4.cpp', 'fn_802307F4.cpp'):
        edit(UI / filename, 'void fn_8021FEC8(void* p);', 'int fn_8021FEC8(void* p);')
    edit(UI / 'fn_80225DB4.cpp', 'l->a7c = reinterpret_cast<void*>(fn_8021FEC8);',
         'l->a7c = fn_8021FEC8;')


def map_processes(edit: Edit) -> None:
    header = '#include "native_map_quake.h"'
    owner = MAP / 'fn_8013C094.cpp'
    edit(owner, MAP_TYPES, MAP_TYPES + '\n' + header)
    factory = '''#if TARGET_PC
extern FE10_PROTO void* fn_80081050(void*, p32arg);
#else
extern void* fn_80081050(void*, int);
#endif'''
    native_factory = 'extern void* fn_80081050(void*, void*);'
    edit(owner, factory, native_factory)
    edit(owner, '''#if TARGET_PC
extern FE10_PROTO void fn_8013CCA4(void*, Mesh*, p32arg, p32arg);
#else
extern void fn_8013CCA4(void*, Mesh*, int, int);
#endif''', 'struct SP;\nextern void fn_8013CCA4(SP*, Mesh*, void*, void*);')
    edit(owner, 'fn_8013CCA4(fn_800811E4(lbl_80386268, parent), m, a, b)',
         'fn_8013CCA4(static_cast<SP*>(fn_800811E4(lbl_80386268, parent)), m, a, b)')
    edit(owner, '''struct QuakeProc {
    u8 pad0[0x30];
    int count;   /* 0x30 */
    u32 angle;   /* 0x34 */
    int period;  /* 0x38 */
    int t;       /* 0x3C */
    f32 amp;     /* 0x40 */
    void* cam;   /* 0x44 */
};''', '')
    path = MAP / 'fn_8013A8D8.cpp'
    edit(path, MAP_TYPES, MAP_TYPES + '\n' + header)
    edit(path, 'struct Quake { u8 pad[0x30]; int x30, x34, x38, x3c; f32 x40; QO* x44; };', '')
    edit(path, 'fn_8013BEE4(Quake* q)', 'fn_8013BEE4(QuakeProc* q)')
    fields = {'x30': 'count', 'x34': 'angle', 'x38': 'period', 'x3c': 't', 'x40': 'amp'}
    for old, new in fields.items():
        edit(path, f'q->{old}', f'q->{new}')
    edit(path, 'q->x44->v08(&t);', 'static_cast<QO*>(q->cam)->v08(&t);')
    path = MAP / 'fn_8013B8D0.cpp'
    edit(path, MAP_TYPES, MAP_TYPES + '\n' + header)
    edit(path, 'struct H44 { u8 pad[0x44]; VO* x44; };\n', '')
    edit(path, 'void fn_8013C0F8(H44* h)', 'void fn_8013C0F8(QuakeProc* h)')
    edit(path, 'VO* o = h->x44;', 'VO* o = static_cast<VO*>(h->cam);')
    stone = MAP / 'fn_8013CCA4.cpp'
    edit(stone, MAP_TYPES, MAP_TYPES + '\n' + PROC_LAYOUT)
    edit(stone, 'struct SP { u8 pad[0x30]; Stone* s; };',
         'struct SP { u8 pad[FE10_PROC_PAYLOAD_OFFSET]; Stone* s; };')
    edit(stone, 'fn_80078D9C(-0x90, lbl_803697B4 + 0x2E, 0)',
         'fn_80078D9C(-static_cast<int>(sizeof(Stone)), lbl_803697B4 + 0x2E, 0)')

    small = MAP / 'fn_small.cpp'
    edit(small, factory, native_factory)
    for script in ('80386158', '803861A0'):
        edit(small, f'fn_80081050(lbl_{script}, parent)',
             f'fn_80081050(lbl_{script}, reinterpret_cast<void*>(static_cast<__UINTPTR_TYPE__>(parent)))')
    edit(small, 'fn_80081050(lbl_803863E8, 4)', 'fn_80081050(lbl_803863E8, reinterpret_cast<void*>(4))')
    material = '#include "actor_material.h"'
    effects = MAP / 'fn_801435E4.cpp'
    register = MAP / 'fn_80146BAC.cpp'
    for path in (small, effects, register, MAP / 'fn_80135554.cpp'):
        edit(path, MAP_TYPES, MAP_TYPES + '\n' + material)
    edit(small, '''#if TARGET_PC
extern FE10_PROTO void fn_8013602C(Sc*, p32arg, void*);
#else
extern void fn_8013602C(Sc*, int, void*);
#endif
extern void fn_801444B8(void);''', '''extern void fn_8013602C(Sc*, const char*, GMaterialHook);
extern void fe10_native_draw_map_fog(GActor*, void*, GMaterial*, void*);''')
    edit(small, 'fn_8013602C(fn_8013B9A8(), 0, fn_801444B8);',
         'fn_8013602C(fn_8013B9A8(), 0, fe10_native_draw_map_fog);')
    edit(register, 'extern void fn_801444B8(void);', '''extern void fn_801444B8(void);
void fe10_native_draw_map_fog(GActor*, void*, GMaterial*, void*) { fn_801444B8(); }''')
    edit(register, '(void*)fn_801444B8, 0, 0x40E0, 2',
         'reinterpret_cast<void*>(fe10_native_draw_map_fog), 0, 0x40E0, 2')
    edit(effects, 'extern void fn_8013602C(MapModel*, void*, void*);',
         'extern void fn_8013602C(MapModel*, const char*, GMaterialHook);')
    edit(effects, 'extern void fn_80147B58(void);', '''extern void fn_80147B58(void);
static void draw_map_effect(GActor*, void*, GMaterial*, void*) { fn_80147B58(); }''')
    edit(effects, 'fn_8013602C(fn_8013B9A8(), 0, (void*)fn_80147B58);',
         'fn_8013602C(fn_8013B9A8(), 0, draw_map_effect);')
    edit(effects, '(void*)fn_80147B58, 0, 0, 2', 'reinterpret_cast<void*>(draw_map_effect), 0, 0, 2')
    walk = MAP / 'fn_80135554.cpp'
    edit(walk, 'extern void fn_801CA190(MapGroup*, void*, void*);',
         'extern void fn_801CA190(MapGroup*, const char*, void*);')
    edit(walk, 'void fn_8013602C(MapModel* mm, void* a, void* b)',
         'void fn_8013602C(MapModel* mm, const char* name, GMaterialHook hook)')
    edit(walk, 'fn_801CA190(g, a, b);', 'fn_801CA190(g, name, reinterpret_cast<void*>(hook));')


def model_callback(edit: Edit) -> None:
    header = '#include "native_model_parameters.h"'
    source = SCRIPT / 'fn_800DF0B8.cpp'
    edit(source, '    void* o9C;\n', '')
    edit(source, 'void fn_800DEF6C(void*);', 'void fe10_native_follow_unit_animation(void*);')
    edit(source, 'o->d->o9C = fn_800DEF6C;', 'fe10_native_follow_unit_animation(o);')
    edit(SCRIPT / 'fn_800DC770.cpp', 'void fn_800DEF6C(MProc* p) {', 'void fn_800DEF6C(ModelProc* p) {')
    edit(SCRIPT / 'fn_800DC770.cpp', header, header + '\nstruct ModelProc;')
    edit(SCRIPT / 'fn_800DC770.cpp', 'void fn_800E48C8(MProc*, const Vec*);', 'void fn_800E48C8(ModelProc*, const Vec*);')
    edit(SCRIPT / 'fn_800DC770.cpp', 'void fn_800E49AC(MProc*, f32);', 'void fn_800E49AC(ModelProc*, f32);')
    edit(SCRIPT / 'fn_800DC770.cpp', 'fn_800E48C8(p, &a);', 'fn_800E48C8(reinterpret_cast<ModelProc*>(p), &a);')
    edit(SCRIPT / 'fn_800DC824.cpp', 'void fn_800DEF6C(MProc* p);', '')
    owner = SCRIPT / 'fn_800E1E00.cpp'
    edit(owner, 'void* fe10_native_model_data(void* proc) {', '''void fn_800DEF6C(ModelProc*);

void fe10_native_follow_unit_animation(void* proc) {
    static_cast<ModelProc*>(proc)->d->cb9C = fn_800DEF6C;
}

void* fe10_native_model_data(void* proc) {''')


def process_tree(edit: Edit) -> None:
    api = '#include "native_proc_traversal.h"'
    path = GAME / 'rD_8008E3B4/fn_800A1D40.cpp'
    include = '#include "game/rD_8008E3B4/evflags.h"'
    edit(path, include, include + '\n' + api)
    edit(path, 'void* fn_80085708(const char* name);', 'Proc* fn_80085708(const char* name);')
    edit(path, 'void fn_80085BB0(void* p, void* f);\nvoid fn_800A28D8(s8* p);',
         'void fn_80085BB0(Proc*, Fe10ProcVisit);\nvoid fn_800A28D8(Proc*);')
    edit(path, 'static inline void* evParent(void)\n{\n    void* p;', 'static inline void* evParent(void)\n{\n    Proc* p;')
    edit(path, '    fn_80085BB0(p, fn_800A28D8);', '    if (p) fn_80085BB0(p, fn_800A28D8);')

    source = automatic('800A28D8')
    edit(source, '''#include "game/auto/m2c_prelude.h"
extern s8 *lbl_804CB628;

void fn_800A28D8(s8 *arg0) {
    s8 *temp_r4;
    s8 *var_r5;

    if ((s32) M2C_FIELD(arg0, u8 *, 0x2D) != 0) {
        goto block_8;
    }
    var_r5 = arg0;
    goto loop_5;
block_2:
    if ((u32) temp_r4 < 0x400U) {
        goto block_6;
    }
    if (!(M2C_FIELD(var_r5, u8 *, 0x2C) & 4)) {
        goto block_8;
    }
    var_r5 = temp_r4;
loop_5:
    temp_r4 = M2C_FIELD(var_r5, s8 **, 0x18);
    if (temp_r4 != NULL) {
        goto block_2;
    }
block_6:
    lbl_804CB628 = arg0;
    return;
block_8:
    return;
}''', '''#include "proc_layout.h"

struct Proc;
extern struct Proc* lbl_804CB628;

void fn_800A28D8(struct Proc* proc) {
    const unsigned char* current = (const unsigned char*)proc;
    enum { flags = FE10_PROC_PAYLOAD_OFFSET - 4, lockCount = FE10_PROC_PAYLOAD_OFFSET - 3 };
    if (current[lockCount]) return;

    for (;;) {
        const unsigned char* parent;
        __builtin_memcpy(&parent, current + FE10_PROC_PARENT_OFFSET, sizeof(parent));
        if ((__UINTPTR_TYPE__)parent < 0x400U) break;
        if (!(current[flags] & 4)) return;
        current = parent;
    }
    lbl_804CB628 = proc;
}''')
