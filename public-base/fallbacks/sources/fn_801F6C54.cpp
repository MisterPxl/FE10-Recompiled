#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma cplusplus on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma cplusplus on
#pragma pop
#pragma push
#pragma cplusplus on
#pragma pop
#pragma push
#pragma cplusplus on
#pragma pop
#pragma push
#pragma cplusplus on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus off
void fn_80079210(void *);
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus off
void fn_80079210(void *);
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus off
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma cplusplus on
#pragma pop
#pragma cplusplus on
#pragma cplusplus off
#pragma cplusplus on
#pragma cplusplus off
#pragma cplusplus on
#pragma cplusplus off
#pragma cplusplus on
#pragma cplusplus off
#pragma cplusplus on
#pragma cplusplus off
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus off
#pragma cplusplus on
#pragma cplusplus off
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
struct FE10UnitView3C80 { virtual void slot0()=0; virtual void slot1()=0; virtual void slot2()=0; virtual void slot3()=0; virtual void slot4()=0; virtual void slot5()=0; virtual void slot6()=0; virtual void slot7()=0; virtual void slot8()=0; virtual void slot9()=0; virtual void slot10()=0; virtual void setUnit(void *)=0; };
struct FE10InventoryView3C80 { virtual void slot0()=0; virtual void slot1()=0; virtual void slot2()=0; virtual void slot3()=0; virtual void slot4()=0; virtual void slot5()=0; virtual void slot6()=0; virtual void slot7()=0; virtual void slot8()=0; virtual void slot9()=0; virtual void slot10()=0; virtual int selected()=0; virtual void extra0()=0; virtual void extra1()=0; virtual void extra2()=0; virtual void extra3()=0; virtual void extra4()=0; virtual void populate(void *,void *)=0; };
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#ifndef COMMON_H
typedef unsigned char u8;
#endif
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
extern unsigned char lbl_8038D690[40];
void fn_80079210(void *);
#pragma cplusplus on
#pragma cplusplus reset
typedef struct FE10Ref54 FE10Ref54;
typedef struct FE10RefVtable54 { void *unk0, *unk4; void (*destroy)(FE10Ref54 *, int); int (*compare)(FE10Ref54 *, FE10Ref54 *, int); } FE10RefVtable54;
struct FE10Ref54 { FE10RefVtable54 *vtable; int refs; };
typedef struct FE10Node54 { struct FE10Node54 *prev, *next; FE10Ref54 *value; } FE10Node54;
#pragma push
#pragma dont_inline off
#pragma pop
typedef struct FE10SearchIter { struct FE10Node54 *current; struct FE10Node54 *node; } FE10SearchIter;
#pragma cplusplus on
#pragma cplusplus reset
typedef struct FE10SortKeyDDD4 { char pad[0xe]; unsigned short priority; } FE10SortKeyDDD4;
typedef struct FE10SortItemDDD4 { FE10SortKeyDDD4 *key; unsigned char order; } FE10SortItemDDD4;
typedef struct FE10SortNodeDDD4 { struct FE10SortNodeDDD4 *prev, *next; FE10SortItemDDD4 *value; } FE10SortNodeDDD4;
typedef struct FE10SortListDDD4 { int count; FE10SortNodeDDD4 sentinel; } FE10SortListDDD4;
typedef struct FE10SortHeaderDB90 { int count; struct { FE10SortNodeDDD4 *prev, *next; } sentinel; } FE10SortHeaderDB90;
#pragma cplusplus on
static inline void FE10InventoryClamp3C80(short *selection, FE10SortHeaderDB90 *lists) {
    int i;
    for (i=0; i<12; ++i) {
        if ((unsigned int)selection[i] >= (unsigned int)lists[i].count)
            selection[i] = lists[i].count - 1;
    }
}
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
extern void *fn_80081194(const void *, void *);
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
extern void fn_80079210(void *);
extern int fn_80083B78(void *);
#pragma cplusplus on
#pragma cplusplus reset
#pragma dont_inline on
void fn_80079210(void *ptr);
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma scheduling on
#pragma cplusplus on
#pragma cplusplus reset
extern unsigned char lbl_803CA870[304];
#pragma cplusplus on
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus reset
#pragma cplusplus on
#pragma push
#pragma dont_inline off
#pragma pop
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma scheduling on
#pragma push
#pragma use_lmw_stmw on
#pragma peephole on
#pragma optimization_level 3
#pragma pop
#pragma push
#pragma cplusplus on
#pragma cplusplus on
#pragma cplusplus reset
#pragma pop
#pragma push
#pragma cplusplus on
#pragma cplusplus on
#pragma cplusplus reset
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma dont_inline off
#pragma cplusplus on
#pragma cplusplus on
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus reset
#pragma cplusplus reset
#pragma dont_inline on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
void fn_80079210(void *ptr);
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma cplusplus on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma cplusplus on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma cplusplus on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma cplusplus on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma optimization_level 2
#pragma optimization_level reset
#pragma cplusplus on
#pragma push
#pragma use_lmw_stmw on
#pragma auto_inline on
#pragma dont_inline off
#pragma inline_depth(4)
#pragma inline_recursion on
#pragma pop
#pragma cplusplus reset
#pragma dont_inline off
#pragma cplusplus on
#pragma push
#pragma opt_dead_assignments off
#pragma pop
#pragma cplusplus reset
#pragma dont_inline on
#pragma optimization_level 2
#pragma optimization_level reset
#pragma peephole reset
#pragma push
#pragma dont_inline off
#pragma pop
#pragma push
#pragma opt_propagation off
#pragma dont_inline off
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma dont_inline reset
void fn_801E5890(void *obj);
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma optimization_level 3
#pragma optimization_level reset
#pragma optimization_level reset
#pragma optimization_level 2
#pragma optimization_level reset
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma scheduling on
#pragma scheduling reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma use_lmw_stmw on
#pragma scheduling on
#pragma push
#pragma cplusplus on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma scheduling on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma cplusplus on
#pragma pop
#pragma push
#pragma cplusplus on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
extern void *fn_80081194(const void *, void *);
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma cplusplus on
#pragma dont_inline off
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
void fn_80079210(void*);
#pragma push
#pragma optimization_level 3
#pragma dont_inline off
#pragma use_lmw_stmw on
#pragma use_lmw_stmw reset
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma use_lmw_stmw on
#pragma dont_inline off
#pragma optimization_level 3
#pragma dont_inline reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma optimization_level 1
#pragma opt_propagation off
#pragma dont_inline off
#pragma use_lmw_stmw on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus reset
#pragma push
#pragma dont_inline off
#pragma cplusplus on
#pragma pop
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma cplusplus on
#pragma push
#pragma dont_inline off
#pragma cplusplus on
#pragma pop
#pragma push
#pragma dont_inline off
#pragma optimization_level 1
#pragma pop
#pragma pop
#pragma push
#pragma dont_inline off
#pragma cplusplus on
#pragma push
#pragma dont_inline off
#pragma cplusplus on
#pragma pop
#pragma pop
void fn_801FDC38(FE10SortListDDD4 *,unsigned char *);
void *memcpy(void *,const void *,unsigned long);
void fn_801FEA10(void *,void *);
void fn_801FE76C(void *,int);
#pragma cplusplus on
#pragma dont_inline off
#pragma scheduling on
#pragma scheduling reset
#pragma dont_inline reset
#pragma cplusplus reset
#pragma push
#pragma dont_inline off
#pragma cplusplus on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma dont_inline off
#pragma cplusplus on
#pragma cplusplus reset
#pragma pop
#pragma push
#pragma cplusplus on
#pragma pop
#pragma dont_inline off
#pragma dont_inline on
#pragma cplusplus on
#pragma cplusplus reset
#pragma dont_inline off
#pragma dont_inline on
#pragma cplusplus on
#pragma dont_inline off
#pragma dont_inline reset
#pragma cplusplus reset
#pragma dont_inline off
#pragma dont_inline on
#pragma cplusplus on
#pragma cplusplus reset
#pragma scheduling on
#pragma scheduling reset
#pragma scheduling on
#pragma scheduling reset
#pragma scheduling on
#pragma scheduling reset
#pragma scheduling on
#pragma scheduling reset
#pragma scheduling on
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma push
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma optimization_level reset
#pragma auto_inline reset
#pragma inline_depth reset
#pragma fp_contract reset
#pragma peephole reset
#pragma optimize_for_size reset
#pragma opt_propagation reset
#pragma opt_common_subs reset
#pragma opt_lifetimes reset
#pragma opt_dead_assignments reset
#pragma opt_strength_reduction reset
#pragma opt_loop_invariants reset
#pragma opt_unroll_loops reset
#pragma opt_dead_code reset
#pragma push
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma optimization_level reset
#pragma auto_inline reset
#pragma inline_depth reset
#pragma fp_contract reset
#pragma peephole reset
#pragma optimize_for_size reset
#pragma opt_propagation reset
#pragma opt_common_subs reset
#pragma opt_lifetimes reset
#pragma opt_dead_assignments reset
#pragma opt_strength_reduction reset
#pragma opt_loop_invariants reset
#pragma opt_unroll_loops reset
#pragma opt_dead_code reset
#pragma pop
#pragma pop
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma scheduling on
#pragma pop
#pragma push
#pragma cplusplus on
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma cplusplus on
#pragma cplusplus on
#pragma cplusplus reset
#pragma pop
#pragma pop
#pragma push
#pragma dont_inline off
void fn_801FDC38(FE10SortListDDD4 *list, unsigned char *compare);
#pragma pop
#pragma pop
#pragma push
#pragma cplusplus on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
extern void fn_801FE76C(void *obj, int n) __asm__("fn_801FE76C");
void fn_801FEA10(void *object, void *unit);
#pragma cplusplus reset
#pragma push
#pragma use_lmw_stmw on
#pragma dont_inline off
#pragma optimization_level 3
#pragma opt_propagation off
#pragma opt_dead_code off
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma push
#pragma optimization_level 1
#pragma pop
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma cplusplus on
#pragma pop
#pragma push
#pragma scheduling on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma optimization_level 4
#pragma cplusplus reset
#pragma cplusplus on
#pragma push
#pragma optimization_level 1
#pragma pop
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma cplusplus on
#pragma pop
#pragma push
#pragma cplusplus on
#pragma pop
#pragma push
#pragma dont_inline off
#pragma auto_inline off
#pragma scheduling on
#pragma global_optimizer off
#pragma push
#pragma optimization_level reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma pop
#pragma push
#pragma scheduling on
#pragma push
#pragma global_optimizer reset
#pragma pop
#pragma pop
#pragma push
#pragma dont_inline off
#pragma pop
#pragma cplusplus on
#pragma push
#pragma optimization_level 3
#pragma pop
#pragma cplusplus reset
#pragma optimization_level 3
#pragma optimization_level reset
#pragma cplusplus on
#pragma optimization_level 4
#pragma global_optimizer on
#pragma scheduling on
#pragma cplusplus reset
#pragma scheduling reset
#pragma global_optimizer reset
#pragma optimization_level reset
#pragma push
#pragma use_lmw_stmw on
#pragma dont_inline on
#pragma global_optimizer on
#pragma scheduling on
#pragma cplusplus on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma optimization_level 1
#pragma cplusplus on
#pragma cplusplus reset
#pragma pop
#pragma push
#pragma cplusplus on
#pragma cplusplus reset
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
extern void fn_80079210(void*);
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma cplusplus on
#pragma pop
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma push
#pragma optimization_level 3
#pragma opt_propagation off
#pragma opt_dead_code off
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus reset
#pragma cplusplus on
#pragma use_lmw_stmw on
#pragma use_lmw_stmw reset
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma global_optimizer off
#pragma cplusplus on
#pragma push
#pragma scheduling on
#pragma pop
#pragma pop
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma push
#pragma cplusplus on
#pragma pop
#pragma push
#pragma cplusplus on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma optimization_level 3
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma push
#pragma cplusplus on
#pragma pop
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus off
#pragma cplusplus on
#pragma push
#pragma cplusplus on
#pragma cplusplus on
#pragma cplusplus reset
#pragma pop
#pragma cplusplus off
#pragma push
#pragma global_optimizer off
#pragma use_lmw_stmw on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus reset
#pragma cplusplus off
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma push
#pragma scheduling off
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus off
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma cplusplus on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma cplusplus on
#pragma pop
#pragma cplusplus off
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma scheduling off
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus on
#pragma cplusplus off
#pragma cplusplus on
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus reset
#pragma cplusplus reset
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma optimization_level 2
#pragma pop
#pragma cplusplus on
#pragma push
#pragma auto_inline off
#pragma inline_max_size(20000)
#pragma inline_depth(16)
#pragma pop
#pragma cplusplus reset
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma scheduling reset
#pragma scheduling on
#pragma scheduling reset
#pragma scheduling off
#pragma scheduling reset
#pragma cplusplus on
#pragma cplusplus off
#pragma push
#pragma cplusplus on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma cplusplus on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus off
#pragma cplusplus on
#pragma cplusplus off
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus off
#pragma push
#pragma cplusplus on
#pragma cplusplus on
#pragma cplusplus on
#pragma cplusplus reset
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma peephole off
#pragma optimization_level 2
#pragma dont_inline off
#pragma cplusplus on
#pragma cplusplus reset
#pragma pop
#pragma push
#pragma cplusplus on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma cplusplus on
#pragma push
#pragma dont_inline off
#pragma cplusplus on
#pragma cplusplus reset
#pragma pop
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma dont_inline off
#pragma cplusplus on
#pragma cplusplus reset
#pragma pop
#pragma push
#pragma global_optimizer off
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma cplusplus off
#pragma push
#pragma optimization_level reset
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus off
#pragma push
#pragma optimization_level 1
#pragma pop
#pragma cplusplus off
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma cplusplus on
#pragma pop
#pragma cplusplus on
#pragma cplusplus off
#pragma pop
#pragma cplusplus on
#pragma push
#pragma optimization_level 4
#pragma cplusplus on
#pragma pop
#pragma cplusplus on
#pragma cplusplus on
#pragma scheduling on
#pragma scheduling reset
#pragma cplusplus off
#pragma scheduling reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma peephole reset
#pragma cplusplus on
#pragma cplusplus off
#pragma cplusplus reset
#pragma cplusplus reset
#pragma optimization_level 4
#pragma scheduling on
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma cplusplus on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma push
#pragma optimization_level 2
#pragma pop
#pragma auto_inline on
#pragma dont_inline off
#pragma inline_depth(4)
#pragma use_lmw_stmw on
#pragma use_lmw_stmw reset
#pragma auto_inline off
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma use_lmw_stmw on
#pragma cplusplus on
#pragma cplusplus reset
#pragma pop
#pragma push
#pragma optimization_level 1
#pragma cplusplus on
#pragma push
#pragma cplusplus on
#pragma cplusplus reset
#pragma pop
#pragma push
#pragma optimization_level 1
#pragma cplusplus on
#pragma cplusplus reset
#pragma pop
#pragma push
#pragma optimization_level 1
#pragma cplusplus on
#pragma cplusplus reset
#pragma pop
#pragma cplusplus reset
#pragma pop
#pragma cplusplus on
#pragma cplusplus on
#pragma cplusplus off
#pragma cplusplus off
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma push
#pragma dont_inline off
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma optimization_level 2
#pragma scheduling on
#pragma scheduling reset
#pragma optimization_level reset
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma cplusplus off
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma auto_inline on
#pragma dont_inline off
#pragma push
#pragma use_lmw_stmw on
#pragma inline_depth(8)
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma auto_inline on
#pragma dont_inline off
#pragma inline_depth(4)
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma inline_depth(4)
#pragma inline_recursion on
#pragma cplusplus on
#pragma use_lmw_stmw on
#pragma cplusplus reset
#pragma cplusplus on
#pragma use_lmw_stmw on
#pragma cplusplus on
#pragma use_lmw_stmw on
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus reset
#pragma cplusplus off
#pragma use_lmw_stmw reset
#pragma pop
#pragma scheduling reset
#pragma scheduling on
#pragma cplusplus off
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma cplusplus on
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma use_lmw_stmw on
#pragma cplusplus off
#pragma cplusplus off
#pragma cplusplus off
#pragma push
#pragma scheduling off
#pragma peephole off
#pragma pop
#pragma cplusplus on
#pragma use_lmw_stmw on
#pragma push
#pragma cplusplus on
#pragma push
#pragma cplusplus on
#pragma use_lmw_stmw on
#pragma pop
#pragma cplusplus off
#pragma use_lmw_stmw reset
#pragma push
#pragma cplusplus on
#pragma use_lmw_stmw on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma inline_depth reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma scheduling reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma inline_depth reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma scheduling reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma inline_depth reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma scheduling reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma inline_depth reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma scheduling reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma inline_depth reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma scheduling reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma inline_depth reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma scheduling reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma inline_depth reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma scheduling reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma inline_depth reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma scheduling reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma inline_depth reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma scheduling reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma inline_depth reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma scheduling reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma inline_depth reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma scheduling reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma inline_depth reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma scheduling reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma inline_depth reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma scheduling reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma inline_depth reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma scheduling reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma inline_depth reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma scheduling reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma inline_depth reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma scheduling reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma inline_depth reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma scheduling reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma inline_depth reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma scheduling reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma inline_depth reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma scheduling reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma inline_depth reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma scheduling reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma inline_depth reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma scheduling reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma inline_depth reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma scheduling reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma inline_depth reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma scheduling reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma inline_depth reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma scheduling reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma inline_depth reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma scheduling reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma inline_depth reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma scheduling reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma inline_depth reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma scheduling reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma inline_depth reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma scheduling reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma inline_depth reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma scheduling reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma inline_depth reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma scheduling reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma inline_depth reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma scheduling reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma inline_depth reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma scheduling reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma inline_depth reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma scheduling reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma inline_depth reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma scheduling reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma inline_depth reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma scheduling reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma inline_depth reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma scheduling reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma inline_depth reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma scheduling reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma inline_depth reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma scheduling reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma inline_depth reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma scheduling reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma cplusplus on
#pragma pop
#pragma push
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma inline_depth reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma scheduling reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma inline_depth reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma scheduling reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma inline_depth reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma scheduling reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma inline_depth reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma scheduling reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma inline_depth reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma scheduling reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma inline_depth reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma scheduling reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma inline_depth reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma scheduling reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma inline_depth reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma scheduling reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma inline_depth reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma scheduling reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma auto_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma inline_depth reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma scheduling reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on

namespace rd_fn_801F69A4 {
typedef unsigned char u8;
extern u8 lbl_803CA870[0x10] __asm__("lbl_803CA870");
#pragma push
#pragma use_lmw_stmw on
#pragma cplusplus on
#pragma dont_inline off
#pragma scheduling on

extern "C" void fn_801F6C54(void *arg) {
char *view;
char *unit;
char *self=(char *)arg;
int i,j;
FE10SortHeaderDB90 *list;
FE10SortNodeDDD4 *node,*end;
short saved1[12],saved2[12];
unsigned char compare;
FE10SearchIter pred,copy;
char *right=*(char **)(self+0x50);
char *left=*(char **)(self+0x4c);
((FE10UnitView3C80 *)left)->setUnit(*(void **)lbl_803CA870);
((FE10UnitView3C80 *)right)->setUnit(*(void **)(lbl_803CA870+4));
view=*(char **)(self+0x54);
{ char *entry;
unit=*(char **)lbl_803CA870;
memcpy(saved1,view+0x70,24);
fn_801FEA10(view,unit);
entry=unit+0x1bc;
for(i=0;i<7;i++,entry+=0x28) {
if(!entry || !*(int *)entry) break;
((FE10InventoryView3C80 *)view)->populate(entry,unit);
}
memcpy(view+0x70,saved1,24);
}
FE10InventoryClamp3C80((short *)(view+0x70),(FE10SortHeaderDB90 *)(view+0x98));
{ char *entry;
unit=*(char **)(lbl_803CA870+4);
memcpy(saved2,view+0x70,24);
fn_801FEA10(view,unit);
entry=unit+0x1bc;
for(i=0;i<7;i++,entry+=0x28) {
if(!entry || !*(int *)entry) break;
((FE10InventoryView3C80 *)view)->populate(entry,unit);
}
memcpy(view+0x70,saved2,24);
}
FE10InventoryClamp3C80((short *)(view+0x70),(FE10SortHeaderDB90 *)(view+0x98));
{ int offset=0;
i=0;
do {compare=0;fn_801FDC38((FE10SortListDDD4 *)(view+offset+0x98),&compare); offset+=12;}while(++i!=12);
}
i=12;
for(int item=0;item<7;item++) {
char *entry;
entry=*(char **)lbl_803CA870+item*0x28;
entry+=0x1bc;
if(!*(int *)entry)continue;
for(j=0;j<i;j++) {
list=&((FE10SortHeaderDB90 *)(view+0x98))[j];end=(FE10SortNodeDDD4 *)&list->sentinel;
pred.node=(FE10Node54 *)entry;
copy=pred;
node=list->sentinel.next;
while(node!=end && node->value!=(FE10SortItemDDD4 *)copy.node)node=node->next;
if(node!=(FE10SortNodeDDD4 *)&list->sentinel) {
{ FE10SortNodeDDD4 *next=node->next; node->prev->next=next; }
{ FE10SortNodeDDD4 *prev=node->prev; node->next->prev=prev; }
fn_80079210(node);
list->count--;
if((unsigned int)((short *)(view+0x70))[j]>=(unsigned int)list->count)((short *)(view+0x70))[j]=list->count-1;
break;
}
}
}
j=((FE10InventoryView3C80 *)view)->selected();
fn_801FE76C(view,((short *)(view+0x70))[j]);
fn_801E5890(self);
fn_80081194(lbl_8038D690,self);
fn_80083B78(self);
}
}
