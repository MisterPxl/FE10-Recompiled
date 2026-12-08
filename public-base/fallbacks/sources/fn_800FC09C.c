#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma dont_inline off
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
extern float fn_8001EBC8(int, float, float, float, float);
extern float lbl_804CDA88;
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma push
#pragma dont_inline off
#pragma pop
#pragma push
#pragma dont_inline off
#pragma pop
#pragma cplusplus reset
extern unsigned char lbl_80367BA4[];
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma scheduling on
#pragma pop
#pragma push
#pragma scheduling on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma use_lmw_stmw on
#pragma use_lmw_stmw off
#pragma push
#pragma optimization_level 3
#pragma pop
#pragma push
#pragma scheduling on
#pragma pop
#pragma push
#pragma optimization_level 3
#pragma pop
#pragma push
#pragma opt_propagation off
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma push
#pragma peephole off
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma dont_inline on
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma scheduling 7400
#pragma pop
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma dont_inline reset
#pragma push
#pragma scheduling on
#pragma push
#pragma scheduling on
#pragma pop
#pragma pop
#pragma dont_inline on
void *fn_800F0AF4(int index);
#pragma dont_inline reset
const char *fn_800F0B04(const void *key);
#pragma push
#pragma inline_depth(3)
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma scheduling 750
#pragma cplusplus on
#pragma cplusplus reset
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma scheduling on
#pragma cplusplus reset
#pragma pop
#pragma dont_inline on
#pragma dont_inline reset
extern float lbl_804CDA98, lbl_804CDA9C, lbl_804CDAA0, lbl_804CDAA4, lbl_804CDAA8, lbl_804CDAAC;
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma push
#pragma dont_inline off
#pragma pop
unsigned char *fn_800F416C(unsigned char *object);
extern unsigned char lbl_80367BA4[];
#pragma push
#pragma dont_inline on
#pragma pop
#pragma dont_inline on
#pragma dont_inline reset
#pragma push
#pragma dont_inline on
#pragma global_optimizer off
#pragma push
#pragma optimization_level 3
#pragma pop
#pragma pop
#pragma push
#pragma dont_inline on
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma dont_inline off
#pragma inline_depth 1
#pragma push
#pragma dont_inline on
#pragma pop
#pragma push
#pragma dont_inline on
#pragma push
#pragma dont_inline on
#pragma pop
#pragma pop
#pragma pop
#pragma push
#pragma dont_inline on
#pragma optimization_level 2
#pragma pop
#pragma push
#pragma scheduling on
#pragma pop
#pragma push
#pragma scheduling 750
#pragma pop
#pragma push
#pragma scheduling on
#pragma pop
#pragma push
#pragma scheduling on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma scheduling off
#pragma pop
#pragma scheduling on
#pragma scheduling on
#pragma scheduling reset
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma dont_inline on
#pragma pop
#pragma cplusplus reset
extern float lbl_804CDB3C, lbl_804CDB40;
double __fabs(double);
#pragma push
#pragma dont_inline on

int fn_800FC09C(unsigned char *obj, float angle) {
    const char *name;
    const char *str;
    int turn;
    float a, b;
    int d, r;
    if (*(short *)(obj + 0xda) >= 0) name = fn_800F0AF4(*(short *)(obj + 0xda));
    else {
        str = (const char *)fn_800F416C(obj);
        if (!str || !*str) name = fn_800F0B04(lbl_80367BA4 + 0x11);
        else {
            str = fn_800F0B04(str);
            if (!str) str = fn_800F0B04(lbl_80367BA4 + 0x11);
            name = str;
        }
    }
    turn = (unsigned short)(*(unsigned char *)(*(unsigned char **)(name + 0x10) + 0x15) * 10);
    a = angle - (int)(angle / lbl_804CDA9C) * 360;
    b = lbl_804CDA98 * *(short *)(obj + 0xc4) - (int)(lbl_804CDA98 * *(short *)(obj + 0xc4) / lbl_804CDA9C) * 360;
    d = (int)(float)__fabs(a - b);
    if (d > 180) d = 360 - d;
    r = (int)fn_8001EBC8(2, lbl_804CDA88, (float)turn, lbl_804CDB3C, (float)d);
    r = (int)((float)r / lbl_804CDB40);
    if (r < 4) r = 4;
    return r;
}
