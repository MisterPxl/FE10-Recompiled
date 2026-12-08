void *fn_8012CECC(void *);
#pragma cplusplus on
#pragma cplusplus reset
int fn_8012E9B4(void *, void *);
#pragma cplusplus on
#pragma cplusplus reset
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
int fn_8012E9B4(void *object, void *other);
#pragma push
#pragma use_lmw_stmw off
#pragma opt_propagation off
#pragma pop

void fn_8012EDA0(unsigned char *object, void *id) {
    unsigned char *other = fn_8012CECC(id);
    signed char slot;
    signed char slot2;
    if (!*(int *)(*(unsigned char **)(object + 0xec) + 0xdc)) return;
    if (*(void **)(object + 0x2fc) == *(void **)(other + 0xec)) {
        *(void **)(object + 0x2fc) = 0;
        *(void **)(other + 0x2fc) = 0;
    }
    slot = fn_8012E9B4(object, other);
    slot2 = fn_8012E9B4(other, object);
    fn_8012E88C(object, slot, 0);
    fn_8012E88C(other, slot2, 0);
}
