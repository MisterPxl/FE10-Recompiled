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
extern unsigned char lbl_80425478[24];
void *fn_802BC2A4(void *, void *);
void *fn_80079150(unsigned int);
void fn_80079210(void *);
typedef struct FE10PtrVec8023CC7C { void **begin; unsigned int size; unsigned int cap; } FE10PtrVec8023CC7C;
static void FE10PtrVec8023CC7C_push(FE10PtrVec8023CC7C *v, void *p) {
    if (v->size < v->cap) { v->begin[v->size++] = p; return; }
    {
        unsigned int n = v->cap ? v->cap * 2 : 1;
        void **nb = (void **)fn_80079150(n * 4);
        unsigned int i;
        for (i = 0; i < v->size; i++) nb[i] = v->begin[i];
        nb[v->size++] = p;
        if (v->begin) fn_80079210(v->begin);
        v->begin = nb; v->cap = n;
    }
}
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus off
#pragma cplusplus on
#pragma cplusplus reset
extern unsigned char lbl_80425478[];
void *fn_802BC2A4(void *, void *);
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
#pragma cplusplus reset
void fn_80079210(void *);
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma dont_inline off
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
void *fn_80079150(unsigned int);
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
extern void fn_80079210(void *);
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
#pragma cplusplus on
#pragma cplusplus reset
extern void *fn_80079150(unsigned int);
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
#pragma pop
#pragma pop
#pragma push
#pragma cplusplus on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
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

void fn_8023CD24(signed char unit) {
    FE10PtrVec8023CC7C b = {0, 0, 0};
    FE10PtrVec8023CC7C a = {0, 0, 0};
    void **lock = (void **)(lbl_80425478 + 0x24);
    char *n;
    ((void (*)(void *))(*(void ***)lock)[2])(lock);
    if (*(unsigned short *)(lbl_80425478 + 8) > a.cap) {
        a.begin = (void **)fn_80079150(*(unsigned short *)(lbl_80425478 + 8) * 4);
        a.cap = *(unsigned short *)(lbl_80425478 + 8);
    }
    n = (char *)fn_802BC2A4(lbl_80425478, 0);
    while (n) {
        if (*(signed char *)(n + 0xc) != 0 && unit == *(signed char *)(n + 0x4b))
            FE10PtrVec8023CC7C_push(&a, n);
        n = (char *)fn_802BC2A4(lbl_80425478, n);
    }
    if (*(unsigned short *)(lbl_80425478 + 0x14) > b.cap) {
        b.begin = (void **)fn_80079150(*(unsigned short *)(lbl_80425478 + 0x14) * 4);
        b.cap = *(unsigned short *)(lbl_80425478 + 0x14);
    }
    n = (char *)fn_802BC2A4(lbl_80425478 + 0xc, 0);
    while (n) {
        if (*(signed char *)(n + 0xc) != 0 && unit == *(signed char *)(n + 0x4b) && !(*(unsigned int *)(n + 0x50) & 0x80000))
            FE10PtrVec8023CC7C_push(&b, n);
        n = (char *)fn_802BC2A4(lbl_80425478 + 0xc, n);
    }
    ((void (*)(void *))(*(void ***)lock)[4])(lock);
    if (a.begin) fn_80079210(a.begin);
    if (b.begin) fn_80079210(b.begin);
}
