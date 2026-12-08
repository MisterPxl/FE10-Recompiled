#pragma cplusplus on
#pragma cplusplus reset
static inline void fe10_find_out(char **out, char *node, char *end, int off, signed char key) {
    while ((node = *(char **)(node + 4)) != end) {
        char *entry = *(char **)(node + 8);
        int found = 0;
        if (*(signed char *)entry >= 0 && *(signed char *)(entry + off) == key) found = 1;
        if (found) { *out = node; return; }
    }
    *out = end;
}
#pragma auto_inline on
#pragma push
#pragma cplusplus on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
extern int* lbl_804CB9BC;
#pragma pack(push, 1)
#pragma pack(pop)
#pragma dont_inline reset
#pragma dont_inline on
#pragma dont_inline reset
#pragma dont_inline on
#pragma dont_inline reset
#pragma dont_inline on
#pragma dont_inline on
#pragma dont_inline reset
#pragma dont_inline on
#pragma push
#pragma fp_contract on
#pragma scheduling on
#pragma pop
#pragma push
#pragma scheduling on
#pragma pop
#pragma push
#pragma dont_inline off
#pragma fp_contract on
#pragma push
#pragma scheduling reset
#pragma pop
#pragma pop
#pragma push
#pragma dont_inline off
#pragma fp_contract on
#pragma pop
#pragma scheduling on
#pragma push
#pragma cplusplus on
#pragma pop
#pragma push
#pragma scheduling on
#pragma pop
#pragma scheduling reset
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
#pragma global_optimizer off
#pragma pop
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma scheduling on
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma dont_inline off
#pragma inline_depth(8)
#pragma dont_inline on
#pragma dont_inline off
#pragma push
#pragma global_optimizer off
#pragma dont_inline on
#pragma pop
#pragma push
#pragma peephole off
#pragma pop
#pragma push
#pragma optimization_level 2
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma scheduling on
#pragma scheduling reset
#pragma push
#pragma scheduling on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma global_optimizer off
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma dont_inline on
#pragma pop
#pragma push
#pragma scheduling on
#pragma push
#pragma scheduling on
#pragma pop
#pragma pop
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma scheduling on
#pragma pop
#pragma optimization_level 3
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma optimization_level 3
#pragma optimization_level reset
#pragma optimization_level 3
#pragma optimization_level reset
#pragma scheduling on
#pragma scheduling reset
#pragma dont_inline on
#pragma dont_inline reset
#pragma push
#pragma global_optimizer off
#pragma use_lmw_stmw on
#pragma cplusplus on
#pragma pop
#pragma scheduling off
#pragma scheduling reset
#pragma optimization_level 3
#pragma push
#pragma fp_contract on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma optimization_level 2
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma optimization_level 2
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma fp_contract on
#pragma pop
#pragma optimization_level 3
#pragma optimization_level 3
#pragma optimization_level reset
#pragma push
#pragma auto_inline off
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
#pragma push
#pragma scheduling on
#pragma push
#pragma scheduling on
#pragma pop
#pragma push
#pragma optimization_level 2
#pragma scheduling on
#pragma pop
#pragma push
#pragma scheduling on
#pragma pop
#pragma use_lmw_stmw on
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma cplusplus on
#pragma cplusplus reset
#pragma dont_inline on
#pragma use_lmw_stmw off
#pragma push
#pragma cplusplus on
#pragma pop
#pragma dont_inline reset
#pragma use_lmw_stmw reset
#pragma pop
#pragma push
#pragma fp_contract on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset

int fn_801B09D0(void **obj, int delta)
{
    char *g = (char *)lbl_804CB9BC;
    int mode = *(int *)(g + 0x24);
    char *list = *(char **)(g + 0x18);
    char *first = *(char **)(list + 8);
    char *end = list + 4;
    char *it;
    char *n;
    int i;
    switch (mode) {
    case 0:
        fe10_find_out(&it, first, end, 2, (signed char)(unsigned char)(delta + *(unsigned char *)(*(char **)((char *)*obj + 8) + 2)));
        break;
    case 1:
        fe10_find_out(&it, first, end, 1, (signed char)(unsigned char)(delta + *(unsigned char *)(*(char **)((char *)*obj + 8) + 1)));
        break;
    case 2:
        fe10_find_out(&it, first, end, 4, (signed char)(unsigned char)(delta + *(unsigned char *)(*(char **)((char *)*obj + 8) + 4)));
        break;
    default:
        break;
    }
    i = 0;
    for (n = first; n != it; n = *(char **)(n + 4)) i++;
    return i;
}
