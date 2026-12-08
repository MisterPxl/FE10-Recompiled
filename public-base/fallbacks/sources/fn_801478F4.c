void fn_8017F464(void *, unsigned int, unsigned int);
extern void DCFlushRange(void *, unsigned int);
extern unsigned short lbl_804CB872, lbl_804CB874;
extern unsigned char lbl_804CB871;
void DCFlushRange(void *, unsigned int);
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
extern void *lbl_80413F00[4];
extern unsigned int fn_8013B9A8(void);
#pragma push
#pragma inline_depth(3)
#pragma pop
#pragma use_lmw_stmw on
#pragma cplusplus on
#pragma cplusplus reset
#pragma use_lmw_stmw on
#pragma use_lmw_stmw reset
#pragma always_inline on
#pragma always_inline reset
#pragma use_lmw_stmw on
#pragma use_lmw_stmw reset
#pragma use_lmw_stmw on
#pragma use_lmw_stmw reset
#pragma dont_inline on
#pragma use_lmw_stmw on
#pragma use_lmw_stmw reset
#pragma dont_inline reset
#pragma dont_inline on
#pragma use_lmw_stmw on
#pragma push
#pragma pop
#pragma push
#pragma dont_inline off
#pragma scheduling on
#pragma pop
#pragma push
#pragma dont_inline off
#pragma pop
#pragma push
#pragma dont_inline off
#pragma pop
#pragma push
#pragma peephole on
#pragma pop
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma push
#pragma inline_depth(3)
#pragma pop
#pragma scheduling on
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma dont_inline reset
#pragma push
#pragma scheduling on
#pragma peephole on
#pragma pop
#pragma push
#pragma scheduling on
#pragma peephole on
#pragma pop
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma push
#pragma dont_inline off
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma dont_inline off
#pragma pop
#pragma push
#pragma dont_inline on
#pragma push
#pragma opt_loop_invariants off
#pragma pop
#pragma dont_inline fn_8013B9A8
unsigned int fn_8013B9A8(void);
#pragma dont_inline on
#pragma push
#pragma pop
#pragma use_lmw_stmw on
#pragma use_lmw_stmw reset
#pragma dont_inline reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma use_lmw_stmw on
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma use_lmw_stmw on
#pragma push
#pragma dont_inline on
#pragma push
#pragma dont_inline on
#pragma pop
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma dont_inline off
#pragma cplusplus on
#pragma cplusplus reset
#pragma pop
#pragma dont_inline fn_8013B9A8
#pragma use_lmw_stmw on
#pragma use_lmw_stmw off
#pragma use_lmw_stmw reset
extern unsigned int fn_8013B9A8(void);
#pragma dont_inline fn_8013B9A8
#pragma push
#pragma dont_inline on
#pragma pop
#pragma push
#pragma dont_inline on
#pragma pop
#pragma push
#pragma dont_inline off
#pragma pop
#pragma push
#pragma dont_inline off
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus reset
#pragma scheduling on
#pragma scheduling reset
#pragma dont_inline fn_8013B9A8
#pragma push
#pragma peephole off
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
#pragma fp_contract on
#pragma fp_contract reset
#pragma pop
#pragma push
#pragma fp_contract on
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma auto_inline on
#pragma dont_inline off
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma peephole reset
#pragma push
#pragma optimization_level 3
#pragma pop
#pragma scheduling reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma peephole reset
#pragma peephole on
#pragma peephole reset
void fn_8017F464(void *, unsigned int, unsigned int);

void fn_801478F4(unsigned char *src) {
    unsigned int *out;
    unsigned int word;
    int y, x, k, j;
    short w, h;
    if (src == 0) {
        fn_8017F464(lbl_80413F00[lbl_804CB871], 0, 0x2000);
        return;
    }
    out = (unsigned int *)lbl_80413F00[lbl_804CB871];
    w = *(short *)&lbl_804CB872;
    h = *(short *)&lbl_804CB874;
    word = 0;
    for (y = 0; y < h; y += 8) {
        for (x = 0; x < w; x += 8) {
            for (k = 0; k < 8; k += 2) {
                unsigned char *p = src + x + (y + k) * w;
                unsigned char *q = src + x + (y + k + 1) * w;
                for (j = 0; j < 8; j++) {
                    word = (word << 4) | ((p[j] >> 4) & 0xf);
                }
                *out = word;
                for (j = 0; j < 8; j++) {
                    word = (word << 4) | ((q[j] >> 4) & 0xf);
                }
                out[1] = word;
                out += 2;
            }
        }
    }
    DCFlushRange(lbl_80413F00[lbl_804CB871], 0x2000);
}
