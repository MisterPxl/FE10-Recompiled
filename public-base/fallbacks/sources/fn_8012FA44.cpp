#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
extern float lbl_804CDD74;
#pragma cplusplus on
#pragma cplusplus reset
extern unsigned char lbl_804CB819;
extern unsigned char lbl_804CB818;
struct Cam;
extern Cam *lbl_804CB81C;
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
#pragma cplusplus off
#pragma optimization_level 0
#pragma optimization_level reset
#pragma push
#pragma use_lmw_stmw off
#pragma opt_propagation off
#pragma pop
#pragma scheduling off
void fn_8012F558(float *object);
#pragma scheduling reset
void fn_8012F580(float *p, float value);
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma fp_contract on
#pragma pop
extern float lbl_804CDD84;
extern unsigned char lbl_804133B8[0x154];
#pragma cplusplus on
struct FE10Cam8012FA04 {
    char pad00[0x6c];
    virtual void v08(); virtual void v0C(); virtual void v10(); virtual void v14();
    virtual float getValue(int);
    virtual void update();
};
#pragma cplusplus reset
void *fn_8000F470(void);
#pragma cplusplus on
static inline void fe10_init8012FA04(float *o) {
    int i;
    ((int *)o)[7] = 0;
    *(void **)o = fn_8000F470();
    o[4] = lbl_804CDD74;
    o[1] = lbl_804CDD74;
    o[5] = lbl_804CDD84;
    o[2] = lbl_804CDD84;
    o[3] = ((FE10Cam8012FA04 *)o)->getValue(((int *)o)[7]);
    fn_8012F580(o, o[3]);
    lbl_804CB818 = 0;
    lbl_804CB819 = 0;
    for (i = 14; i < 23; i++) o[i] = lbl_804CDD74;
    fn_8012F558(o);
}
#pragma cplusplus reset
extern unsigned char lbl_804CB820;
#pragma cplusplus on

extern "C" void fn_8012FA44(void) {
    unsigned char *base = lbl_804133B8;
    float *a = (float *)base;
    float *b = (float *)(base + 0x70);
    float *c = (float *)(base + 0xe4);
    fe10_init8012FA04(a);
    fe10_init8012FA04(b);
    fe10_init8012FA04(c);
    lbl_804CB820 = 0;
    lbl_804CB81C = (Cam *)a;
}
