void fn_80263E5C(void);
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
int fn_80290DDC(char *, const char *, ...);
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
extern const char lbl_80372C90[640];
extern void *fn_800D4188(void *, void *);
#pragma cplusplus on
#pragma cplusplus reset
#ifndef COMMON_H
typedef unsigned char u8;
typedef unsigned long u32;
#endif
extern const float lbl_804D00A0, lbl_804D0124, lbl_804D0154, lbl_804D00F4, lbl_804D00F8;
extern void *lbl_804CC000;
extern unsigned char *lbl_804CC004;
#pragma cplusplus on
#pragma cplusplus reset
void fn_800C4240(void *);
const char *fn_80076F54(const void *);
int fn_800C3FD0(void *);
void *fn_800C6118(void *, int, int, int, void *);
void fn_80083DC4(void *, int);
void fn_80081A90(void *);
extern void *lbl_804CB5B8;
void fn_80083DC4(void *, int);
void fn_80081A90(void *);
extern void *lbl_804CB5B8;
void fn_80083DC4(void *, int);
void fn_80081A90(void *);
extern void *lbl_804CB5B8;
void fn_80083DC4(void *, int);
void fn_80081A90(void *);
extern void *lbl_804CB5B8;
#pragma push
#pragma scheduling on
#pragma optimization_level 4
#pragma peephole on
#pragma fp_contract on
#pragma pop
void *fn_8025F1D4(void *ptr, int destroy);
#pragma dont_inline on
#pragma dont_inline reset
#pragma push
#pragma scheduling off
#pragma pop
#pragma dont_inline fn_8025F1D4
#pragma push
#pragma use_lmw_stmw on
#pragma pop
extern const float lbl_804D00A4, lbl_804D00A8, lbl_804D00AC;
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma optimization_level 4
#pragma scheduling on
#pragma pop
int fn_80290DDC(char *, const char *, ...);
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
void fn_80263E5C(void);
#pragma pop
#pragma cplusplus on
struct FE10DlgInput80260DB0 {
    virtual void s04(); virtual void s08(); virtual void s0C(); virtual void s10();
    virtual void s14(); virtual void s18(); virtual void s1C(); virtual void s20();
    virtual void s24(); virtual void s28(); virtual void s2C(); virtual void s30();
    virtual void s34(); virtual int getPressed(); virtual void s3C(); virtual void s40();
    virtual int getFlags();
};
#pragma cplusplus reset
extern const float lbl_804D00A4, lbl_804D00A8;
int fn_800C7F90(void);
void fn_80263E5C(void);
typedef struct { unsigned char pad0[0x40]; float x, y; unsigned char pad48[0x1c]; unsigned char flag; } FE10DlgObj80260DB0;
static inline void FE10DlgRefresh80260DB0(void) {
    char buf[64];
    unsigned char *e = lbl_804CC004 + *(short *)(lbl_804CC004 + 0x18) * 0x24;
    unsigned char *t;
    unsigned char *name;
    unsigned char *obj;
    if (*(void **)(lbl_804CC004 + 0x74)) {
        fn_800C4240(*(void **)(lbl_804CC004 + 0x74));
        *(void **)(lbl_804CC004 + 0x74) = 0;
    }
    t = lbl_804CC004;
    if (*(short *)(t + 0x18) == 0 && *(int *)(t + 4) == 1) {
        name = (unsigned char *)fn_80076F54(**(void ***)(*(unsigned char **)(t + 0x10) + *(short *)(e + 0x28) * 4));
        if (name) {
            fn_800C3FD0(*(void **)(name + 0x10));
            *(void **)(lbl_804CC004 + 0x74) = fn_800C6118(*(void **)(name + 0x10), 0, 0, 0x640e, lbl_804CC000);
        }
    }
    e = lbl_804CC004 + *(short *)(lbl_804CC004 + 0x18) * 0x24;
    if (*(void **)(lbl_804CC004 + 0x7c)) {
        fn_80081A90(*(void **)(lbl_804CC004 + 0x7c));
        *(void **)(lbl_804CC004 + 0x7c) = 0;
    }
    t = lbl_804CC004;
    if (*(short *)(t + 0x18) == 1 && *(int *)(t + 4) == 1) {
        int v = *(int *)(*(unsigned char **)(*(unsigned char **)(t + 0x10) + *(short *)(e + 0x28) * 4) + 0xc);
        if (v) {
            fn_80290DDC(buf, lbl_80372C90 + 0x11c, v);
            *(void **)(lbl_804CC004 + 0x7c) = fn_800D4188(buf, lbl_804CC000);
            {
                FE10DlgObj80260DB0 *o = *(FE10DlgObj80260DB0 **)(lbl_804CC004 + 0x7c);
                o->x = lbl_804D00A4;
                o->y = lbl_804D00A8;
                o = *(FE10DlgObj80260DB0 **)(lbl_804CC004 + 0x7c);
                o->flag = 0;
            }
            *(lbl_804CC004 + 0x70) = 12;
        }
    }
}
const char *fn_80076F54(const void *);
#pragma push
#pragma global_optimizer off
#pragma use_lmw_stmw on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma scheduling 750
#pragma pop
#pragma push
#pragma global_optimizer off
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
void fn_80083DC4(void *, int);
int fn_80290DDC(char *,const char *,...);
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma push
#pragma opt_common_subs off
#pragma pop
#pragma cplusplus on
#pragma use_lmw_stmw on
#pragma scheduling 750
#pragma use_lmw_stmw reset
#pragma cplusplus reset
#pragma cplusplus on
#pragma use_lmw_stmw reset
#pragma cplusplus reset
#pragma cplusplus reset
#pragma push
#pragma scheduling 750
#pragma cplusplus on
#pragma use_lmw_stmw on
#pragma cplusplus reset
#pragma cplusplus on
#pragma use_lmw_stmw on
#pragma use_lmw_stmw reset
#pragma cplusplus reset
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma global_optimizer on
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
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma scheduling 750
#pragma pop
#pragma push
#pragma scheduling on
#pragma pop
#pragma optimization_level 2
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma push
#pragma scheduling 750
#pragma pop
#pragma use_lmw_stmw on
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma optimization_level 4
#pragma global_optimizer on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
extern void fn_80083DC4(void *, int);
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma scheduling on
#pragma optimization_level 4
#pragma peephole on
#pragma pop
#pragma push
#pragma scheduling on
#pragma pop
#pragma optimization_level 4
#pragma optimization_level 2
#pragma optimization_level 0
#pragma push
#pragma peephole off
#pragma pop
#pragma push
#pragma optimization_level 4
#pragma global_optimizer off
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma scheduling on
#pragma optimization_level 4
#pragma peephole on
#pragma cplusplus on
#pragma cplusplus reset
#pragma pop
#pragma push
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma scheduling reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma scheduling reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma scheduling reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma scheduling reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma scheduling reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma scheduling reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma scheduling reset
#pragma cplusplus on

namespace rd_fn_80260B48 {
#ifndef RN_8025EEF0_CALLS_H__rd_fn_80260B48
#ifndef RN_8025EEF0_TYPES_H__rd_fn_80260B48
typedef unsigned char u8;
typedef unsigned int u32;
class Pad {
public:
    virtual void v08(); virtual void v0C(); virtual void v10(); virtual void v14();
    virtual u32 v18(); virtual void v1C(); virtual u32 v20(); virtual void v24();
    virtual void v28(); virtual void v2C(); virtual void v30(); virtual u32 v34();
    virtual void v38();
    virtual u32 v3C();   /* held/repeat */
    virtual void v40(); virtual void v44();
    virtual u32 v48();   /* pressed */
};
extern Pad* lbl_804CB5B8 __asm__("lbl_804CB5B8");
#endif
extern "C" void fn_80083DC4(void* p, int label);     /* Proc_Goto */
#endif
extern u8* lbl_804CC004 __asm__("lbl_804CC004");
extern "C" void fn_80253EE4(void *, float);

extern "C" void fn_80260E58(void) {
    int flags = ((FE10DlgInput80260DB0 *)lbl_804CB5B8)->getFlags();
    int pressed = ((FE10DlgInput80260DB0 *)lbl_804CB5B8)->getPressed();
    int old;
    unsigned char *g = lbl_804CC004;
    if (flags & 0x400) {
        if (*(int *)(g + 0x14) > 0) {
            *(int *)(g + 4) = 1;
            FE10DlgRefresh80260DB0();
            fn_80253EE4((void *)(lbl_80372C90 + 0x123), lbl_804D00A0);
        }
        return;
    }
    if (flags & 0x800) {
        if (fn_800C7F90() == 0) {
            fn_80083DC4(lbl_804CC000, 3);
            fn_80253EE4((void *)(lbl_80372C90 + 0x133), lbl_804D00A0);
        }
        return;
    }
    old = *(short *)(g + 0x18);
    if (old == 0) {
        if (flags & 0x800008) {
            *(short *)(g + 0x1e) = *(short *)(g + 0x1a);
            *(short *)(g + 0x20) = *(short *)(g + 0x1c);
            *(short *)(g + 0x22) = 0x46;
            *(short *)(g + 0x24) = 0x5a;
            *(short *)(g + 0x26) = 4;
            *(short *)(g + 0x18) = 1;
            fn_80263E5C();
            FE10DlgRefresh80260DB0();
        }
    } else {
        if (flags & 0x800008) {
            int s = old - 1;
            *(short *)(g + 0x1e) = *(short *)(g + 0x1a);
            *(short *)(g + 0x20) = *(short *)(g + 0x1c);
            *(short *)(g + 0x22) = 0x46;
            *(short *)(g + 0x24) = s * 0x18 + 0x42;
            *(short *)(g + 0x26) = 4;
            *(short *)(g + 0x18) = s;
            fn_80263E5C();
            FE10DlgRefresh80260DB0();
        }
    }
    {
        int state = *(short *)(g + 0x18);
        if (state == 1) {
            if (flags & 0x400004) {
                unsigned char *h = lbl_804CC004;
                *(short *)(h + 0x1e) = *(short *)(h + 0x1a);
                *(short *)(h + 0x20) = *(short *)(h + 0x1c);
                *(short *)(h + 0x22) = 0x46;
                *(short *)(h + 0x24) = 0x42;
                *(short *)(h + 0x26) = 4;
                *(short *)(h + 0x18) = 0;
                fn_80263E5C();
                FE10DlgRefresh80260DB0();
            }
        } else {
            if (pressed & 0x400004) {
                unsigned char *h = lbl_804CC004;
                int s = state + 1;
                *(short *)(h + 0x1e) = *(short *)(h + 0x1a);
                *(short *)(h + 0x20) = *(short *)(h + 0x1c);
                *(short *)(h + 0x22) = 0x46;
                *(short *)(h + 0x24) = s * 0x18 + 0x42;
                *(short *)(h + 0x26) = 4;
                *(short *)(h + 0x18) = s;
                fn_80263E5C();
                FE10DlgRefresh80260DB0();
            }
        }
    }
    if (old != *(short *)(g + 0x18)) {
        fn_80253EE4((void *)(lbl_80372C90 + 0x143), lbl_804D00A0);
    }
}
}
