typedef struct { unsigned char r, g, b, a; } FE10Color80110CF8;
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
typedef struct FE10Flags80108620 {
    unsigned char unk_0[5];
    unsigned char unk_5_high : 2;
    unsigned char unk_5_bit5 : 1;
    unsigned char unk_5_low : 5;
} FE10Flags80108620;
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
void fn_8010830C(unsigned char *, void *, unsigned char *, void *);
extern const unsigned char lbl_804CDC08, lbl_804CDC09, lbl_804CDC0A, lbl_804CDC0B;
static inline const FE10Color80110CF8 *resolveDrawColor801082CC(FE10Flags80108620 *item, FE10Color80110CF8 *fallback)
{
    if (item->unk_5_bit5) {
        if (item->unk_5_bit5) return (const FE10Color80110CF8 *)((unsigned char *)item + 0x22);
        return resolveDrawColor801082CC(item, fallback);
    }
    fallback->r = lbl_804CDC08; fallback->g = lbl_804CDC09;
    fallback->b = lbl_804CDC0A; fallback->a = lbl_804CDC0B;
    return fallback;
}
extern const unsigned char lbl_804CDC08, lbl_804CDC09, lbl_804CDC0A, lbl_804CDC0B;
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
#pragma inline_depth 0
#pragma inline_depth reset
#pragma push
#pragma fp_contract reset
#pragma fp_contract reset
#pragma optimization_level reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma fp_contract reset
#pragma fp_contract reset
#pragma optimization_level reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma fp_contract reset
#pragma fp_contract reset
#pragma optimization_level reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma fp_contract reset
#pragma fp_contract reset
#pragma optimization_level reset
#pragma cplusplus on

namespace rd_fn_801080CC {
#pragma use_lmw_stmw on
#pragma use_lmw_stmw on
#pragma use_lmw_stmw on
extern "C" const unsigned char lbl_804CDC18, lbl_804CDC19, lbl_804CDC1A, lbl_804CDC1B;
extern "C" const float lbl_804CDC1C, lbl_804CDC20;
long long OSGetTime(void);
extern "C" float fn_8001EF44(int, int, float, float);
extern "C" void fn_80013C54(void *, int, void *, void *, void *);
extern "C" void *fn_80011E28(void);
extern "C" void fn_80021CB4(void *, int, int, int);
extern "C" void fn_80021EF8(void *, int);
extern "C" void fn_800140A0(void *, void *);
extern "C" void fn_80013CF0(void *, void *, void *);
extern "C" void fn_800125A8(void *, int, void *, void *);

extern "C" void fn_8010830C(unsigned char *self, void *ctx, unsigned char *params, void *arg)
{
    FE10Flags80108620 *item = *(FE10Flags80108620 **)(self + 0x88);
    FE10Color80110CF8 color, saved;
    if (params[6]) fn_80013C54(self, 0, ctx, params, arg);
    else {
        void *state = fn_80011E28();
        fn_80021CB4(state, 255, 255, 4);
        fn_80021EF8(state, 4);
    }
    color.r = lbl_804CDC18; color.g = lbl_804CDC19; color.b = lbl_804CDC1A; color.a = lbl_804CDC1B;
    if (item) {
        const FE10Color80110CF8 *chosen;
        FE10Color80110CF8 fallback;
        if (item->unk_5_bit5) chosen = resolveDrawColor801082CC(item, &fallback);
        else chosen = resolveDrawColor801082CC(item, &fallback);
        color = *chosen;
    } else {
        int ms = OSGetTime() / ((*(unsigned int *)0x800000F8 >> 2) / 1000);
        color.r = (int)fn_8001EF44(1000, ms, lbl_804CDC1C, lbl_804CDC20);
        color.g = color.b = 128;
    }
    saved = *(FE10Color80110CF8 *)(self+8);
    self[8]=color.r; self[9]=color.g; self[10]=color.b;
    fn_800140A0(self,ctx);
    fn_80013CF0(self,ctx,params);
    fn_800125A8(self,0,ctx,params);
    self[8]=saved.r; self[9]=saved.g; self[10]=saved.b; self[11]=saved.a;
}
}
