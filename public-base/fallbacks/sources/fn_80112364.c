typedef struct FE10Obj80112324 { unsigned short *data; unsigned char unk4; unsigned char pad0:2, useStats:1, pad3:5; signed char pad6[0x18]; signed char stat[4]; } FE10Obj80112324;
extern const float lbl_804CDC58;
extern const float lbl_804CDC58;
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma fp_contract on
#pragma fp_contract on
#pragma push
#pragma use_lmw_stmw on
#pragma cplusplus on
#pragma cplusplus reset
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma cplusplus on
#pragma cplusplus reset
#pragma pop
#pragma push
#pragma cplusplus on
#pragma cplusplus reset
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma use_lmw_stmw on
#pragma cplusplus on
#pragma cplusplus reset
#pragma pop
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma inline_depth reset
#pragma optimization_level reset
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma optimization_level reset
#pragma cplusplus on
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma optimization_level 4
#pragma pop
#pragma push
#pragma optimization_level 4
#pragma push
#pragma use_lmw_stmw on
#pragma push
#pragma use_lmw_stmw on
#pragma dont_inline on
#pragma pop
#pragma dont_inline on
#pragma dont_inline reset
#pragma pop
#pragma push
#pragma dont_inline on
#pragma use_lmw_stmw on
#pragma global_optimizer off
#pragma push
#pragma dont_inline on
#pragma use_lmw_stmw on
#pragma pop
#pragma pop
#pragma push
#pragma dont_inline on
#pragma push
#pragma dont_inline on
#pragma use_lmw_stmw on
#pragma global_optimizer off
#pragma global_optimizer on
#pragma global_optimizer off
#pragma pop
#pragma pop
#pragma pop
#pragma push
#pragma optimization_level 4
#pragma pop
#pragma push
#pragma optimization_level 4
#pragma optimization_level 4
#pragma push
#pragma use_lmw_stmw on
#pragma optimization_level 4
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma pop
#pragma push
#pragma optimization_level 4
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma push
#pragma global_optimizer off
#pragma use_lmw_stmw on
#pragma pop
#pragma pop
#pragma pop
#pragma push
#pragma optimization_level 3
#pragma pop
#pragma push
#pragma optimization_level 3
#pragma pop
#pragma push
#pragma optimization_level 4
#pragma push
#pragma optimization_level 4
#pragma push
#pragma peephole off
#pragma pop
#pragma pop
#pragma pop
#pragma push
#pragma inline_depth(0)
#pragma pop
#pragma push
#pragma optimization_level 1
#pragma pop
#pragma dont_inline on
#pragma dont_inline reset
#pragma push
#pragma optimize_for_size on
#pragma pop
#pragma dont_inline on
#pragma dont_inline reset
#pragma optimization_level 4
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma dont_inline on
#pragma dont_inline reset
#pragma optimization_level 3
#pragma optimization_level reset
#pragma push
#pragma optimization_level reset
#pragma push
#pragma optimization_level 4
#pragma pop
#pragma push
#pragma scheduling on
#pragma push
#pragma scheduling reset
#pragma pop
#pragma pop
#pragma optimization_level 4

int fn_80112364(FE10Obj80112324 *o, signed char a, signed char b, signed char c, signed char d) {
    int total;
    unsigned int lv;
    unsigned short *dp;
    if (a < 0) a = o->useStats ? o->stat[0] : 0;
    dp = o->data; lv = 0; if (dp) lv = dp[8];
    total = (int)((float)(a * a) * (lbl_804CDC58 * (float)(lv * o->unk4)));
    if (b < 0) b = o->useStats ? o->stat[1] : 0;
    dp = o->data; lv = 0; if (dp) lv = dp[8];
    b = b / 5;
    total += (int)((float)(b * b) * (lbl_804CDC58 * (float)(lv * o->unk4)));
    if (c < 0) c = o->useStats ? o->stat[2] : 0;
    dp = o->data; lv = 0; if (dp) lv = dp[8];
    c = c / 3;
    total += (int)((float)(c * c) * (lbl_804CDC58 * (float)(lv * o->unk4)));
    if (d < 0) d = o->useStats ? o->stat[3] : 0;
    dp = o->data; lv = 0; if (dp) lv = dp[8];
    total += (int)((float)(d * d) * (lbl_804CDC58 * (float)(lv * o->unk4)));
    return total;
}
