void *fn_8012CECC(void *);
#pragma cplusplus on
#pragma cplusplus reset
static inline int FE10StateEntryCount(void *state)
{
    char *table = *(char **)((char *)state + 0xdc);
    if (table == 0) return 0;
    return (unsigned char)*(int *)(table + 4);
}
#pragma cplusplus on
#pragma cplusplus reset
static inline void *FE10GetIndexedEntry(void *object, int index) {
    char *state;
    char *table;
    if (index < 0) return 0;
    state = *(char **)((char *)object + 0xec);
    table = *(char **)(state + 0xdc);
    return *(void **)(table + index * 8 + 8);
}
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma dont_inline on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma optimization_level 1
#pragma pop
#pragma global_optimizer reset
#pragma scheduling reset
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma scheduling reset
#pragma cplusplus off
#pragma scheduling reset
#pragma push
#pragma dont_inline on
#pragma pop
#pragma push
#pragma global_optimizer off
#pragma use_lmw_stmw on
#pragma pop
#pragma use_lmw_stmw on
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma optimize_for_size off
#pragma use_lmw_stmw on
#pragma use_lmw_stmw reset
#pragma scheduling on
#pragma scheduling on
#pragma scheduling reset
#pragma push
#pragma use_lmw_stmw on
#pragma dont_inline on
#pragma scheduling on
#pragma global_optimizer off
#pragma push
#pragma use_lmw_stmw on
#pragma dont_inline on
#pragma scheduling on
#pragma global_optimizer off
#pragma pop
#pragma pop
#pragma scheduling on
#pragma scheduling reset
#pragma push
#pragma use_lmw_stmw on
#pragma dont_inline on
#pragma pop
#pragma push
#pragma dont_inline on
#pragma pop
#pragma push
#pragma scheduling 750
#pragma pop
#pragma scheduling on
#pragma push
#pragma use_lmw_stmw on
#pragma global_optimizer off
#pragma pop
#pragma scheduling reset
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma dont_inline on
#pragma pop
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma push
#pragma fp_contract on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma use_lmw_stmw on
#pragma dont_inline on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma use_lmw_stmw on
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma global_optimizer off
#pragma dont_inline on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma push
#pragma dont_inline on
#pragma pop
#pragma push
#pragma dont_inline off
#pragma auto_inline on
#pragma pop
#pragma push
#pragma use_lmw_stmw off
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma dont_inline on
#pragma dont_inline reset
#pragma push
#pragma optimization_level 3
#pragma pop
#pragma push
#pragma inline_depth(0)
#pragma pop
#pragma push
#pragma inline_depth(0)
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma inline_depth(0)
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma use_lmw_stmw on
#pragma use_lmw_stmw reset
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma push
#pragma opt_common_subs off
#pragma pop
#pragma push
#pragma opt_common_subs off
#pragma pop
void *fn_8012CECC(void *value);
#pragma cplusplus off
void *fn_8012CECC(void *);
#pragma optimization_level 0
#pragma optimization_level reset
void fn_8012E88C(void *object, int index, unsigned char value);
#pragma push
#pragma use_lmw_stmw off
#pragma opt_propagation off
#pragma pop

void fn_8012EEFC(unsigned char *object) {
    unsigned char *other;
    void *target;
    void *state;
    int index;
    int i, j;
    if (!*(int *)(*(unsigned char **)(object + 0xec) + 0xdc)) return;
    *(void **)(object + 0x2fc) = 0;
    for (i = 0; i < FE10StateEntryCount(*(void **)(object + 0xec)); i++) {
        other = i < 0 ? 0 : fn_8012CECC(FE10GetIndexedEntry(object, i));
        if (!other) continue;
        state = *(void **)(other + 0xec);
        target = *(void **)(object + 0xec);
        index = -1;
        for (j = 0; j < FE10StateEntryCount(state); j++) {
            if (FE10GetIndexedEntry(other, j) == target) {
                index = (signed char)j;
                break;
            }
        }
        if (index < 0) continue;
        fn_8012E88C(object, i, 0);
        fn_8012E88C(other, index, 0);
        if (*(void **)(other + 0x2fc) == *(void **)(object + 0xec)) *(void **)(other + 0x2fc) = 0;
    }
}
