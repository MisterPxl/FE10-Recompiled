#ifndef COMMON_H
typedef signed char s8;
typedef unsigned char u8;
typedef signed short s16;
typedef unsigned short u16;
typedef signed long s32;
typedef unsigned long u32;
typedef unsigned long long u64;
typedef int BOOL;
#endif
int fn_801658E4(void *, signed char, signed char);
extern unsigned char *lbl_804CB810;
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
extern unsigned char lbl_803CA870[], lbl_803EC898[];
extern int fn_8012408C(void *);
extern unsigned char lbl_803CA870[304];
#pragma push
#pragma use_lmw_stmw on
#pragma pop
void fn_80160610(int, signed char, signed char, void *, int, int, signed char, int, void *);
#pragma push
#pragma dont_inline on
#pragma use_lmw_stmw on
#pragma pop
extern unsigned char lbl_803EC898[88295];
#pragma push
#pragma optimization_level 1
#pragma pop
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma cplusplus on
#pragma push
#pragma use_lmw_stmw on
#pragma cplusplus on
#pragma push
#pragma use_lmw_stmw on
#pragma cplusplus on
#pragma push
#pragma use_lmw_stmw on
#pragma cplusplus on
#pragma cplusplus reset
#pragma pop
#pragma dont_inline on
#pragma cplusplus reset
#pragma pop
#pragma cplusplus reset
#pragma pop
#pragma cplusplus reset
#pragma pop
#pragma use_lmw_stmw on
#pragma scheduling reset
#pragma use_lmw_stmw off
unsigned int fn_80165818(void);
void fn_801148CC(void *, int);
int fn_801658E4(void *, signed char, signed char);
#pragma push
#pragma use_lmw_stmw on
#pragma cplusplus on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma cplusplus on
#pragma pop
#pragma use_lmw_stmw on
#pragma use_lmw_stmw reset
#pragma use_lmw_stmw on
#pragma push
#pragma use_lmw_stmw on
#pragma cplusplus on
#pragma cplusplus reset
#pragma pop
extern unsigned char lbl_803CA870[304];
#pragma push
#pragma scheduling on
#pragma pop
#pragma scheduling reset
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma use_lmw_stmw reset
#pragma use_lmw_stmw reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma use_lmw_stmw reset
#pragma use_lmw_stmw reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma use_lmw_stmw reset
#pragma use_lmw_stmw reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma use_lmw_stmw reset
#pragma use_lmw_stmw reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma use_lmw_stmw reset
#pragma use_lmw_stmw reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma use_lmw_stmw reset
#pragma use_lmw_stmw reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma use_lmw_stmw reset
#pragma use_lmw_stmw reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma use_lmw_stmw reset
#pragma use_lmw_stmw reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma use_lmw_stmw reset
#pragma use_lmw_stmw reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma use_lmw_stmw reset
#pragma use_lmw_stmw reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma use_lmw_stmw reset
#pragma use_lmw_stmw reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma use_lmw_stmw reset
#pragma use_lmw_stmw reset
#pragma use_lmw_stmw reset
#pragma cplusplus on

namespace rd_fn_8016FA34 {
#ifndef RQ_TYPES_H__rd_fn_8016FA34
#ifndef RQ_BASE_H__rd_fn_8016FA34
typedef unsigned char u8;
typedef signed char s8;
typedef unsigned short u16;
typedef signed short s16;
typedef unsigned int u32;
typedef signed int s32;
typedef unsigned long long u64;
typedef int BOOL;
#endif
struct Person;
struct Job;
struct Inv {
    u8* item;     /* 0x00 */
    u8 uses;      /* 0x04 */
    u8 pad5[0x28 - 5];
};
struct Unit {
    u8 pad0[0xE4];
    Unit* prev;     /* 0xE4 */
    Unit* next;     /* 0xE8 */
    Person* person; /* 0xEC */
    Job* job;       /* 0xF0 */
    u8* team;       /* 0xF4 */
    u8* actor;      /* 0xF8 */
    u8 tid;         /* 0xFC */
    u8 padFD[5];
    s8 x;           /* 0x102 */
    s8 y;           /* 0x103 */
    u8 pad104[4];
    union {
        u64 flags;      /* 0x108 */
        struct {
            u32 flags108;
            u32 flags10C;
        };
    };
    u8 pad110[4];
    s8 hp;          /* 0x114 */
    u8 pad115[2];
    u8 b117;        /* 0x117 */
    u8 pad118[0x12C - 0x118];
    u8 skills[0x90]; /* 0x12C */
    Inv inv[7];     /* 0x1BC */
    u8 pad2D4[0x390 - 0x2D4];
    u8 ai[0x10];    /* 0x390 */
    u32 w3A0;       /* 0x3A0 */
    u8 pad3A4[0x10];
    u32 w3B4;       /* 0x3B4 */
    u8 pad3B8[4];
    u8 b3BC;        /* 0x3BC */
    u8 pad3BD;
    s16 h3BE;       /* 0x3BE */
    int w3C0;       /* 0x3C0 */
    u8 pad3C4[0xC];
    u8 m3D0[0x20];  /* 0x3D0 */
};
struct Map {
    s32 w;
    s32 h;
    s8 x0, y0, x1, y1;     /* 0x00008 */
    u8 padC;
    union {
        u8 ter[5][0x1000]; /* 0x0000D */
    };
    u8 pad500D;
    u16 border[0x40];      /* 0x0500E */
    u16 flags[0x1000];     /* 0x0508E */
    u16 border2[0x40];     /* 0x0708E */
    union {
        u16 cost[0x1000];  /* 0x0710E */
        s16 costS[0x1000];
    };
    u16 border3[0x40];     /* 0x0910E */
    union {
        u16 cost2[0x1000]; /* 0x0918E */
        s16 cost2S[0x1000];
    };
    union {
        u16 g3[0x1000];    /* 0x0B18E */
        s16 g3S[0x1000];
    };
    union {
        u16 g4[0x1000];    /* 0x0D18E */
        s16 g4S[0x1000];
    };
    union {
        u16 g5[0x1000];    /* 0x0F18E */
        u8 b5[0x2000];
        s8 b5S[0x2000];
    };
    u16 g6[0x1000];        /* 0x1118E */
    u16 g7[0x1000];        /* 0x1318E */
    u8 pad1518E[2];
    union {
        u16* cur;          /* 0x15190 */
        s16* curS;
    };
};
extern Map lbl_803EC898 __asm__("lbl_803EC898");
#endif
#pragma use_lmw_stmw on
#pragma auto_inline off
extern Unit* lbl_804CB810 __asm__("lbl_804CB810");
static inline Unit* UnitGet(int id) {
    id = (u8)id;
    if (id) {
        return &lbl_804CB810[id - 1];
    }
    return 0;
}
#define ABS__rd_fn_8016FA34(a) ((a) < 0 ? -(a) : (a))
extern "C" void fn_80160610(u8, int, int, Unit*, int, int, int, int, int);
extern "C" void fn_80165B48(int, int, Unit*, int, int);
extern "C" void fn_80165CB0(int, int, Unit*, int, int);
extern "C" s8 fn_8012408C(Unit*);
extern "C" int fn_801658E4(Unit*, s8, s8);
extern "C" u16 fn_801676D8(int, int);
extern "C" void fn_80165AD4(int, int, int, u8*, int, int);
extern "C" int fn_80165818(void);
extern "C" void fn_801148CC(void*, int);
static inline s16 CostAt(int ux, s16 uy, int x, int y) {
    if (lbl_803EC898.costS[(s8)x + (s8)y * 0x40] < 0) {
        return 0x7FFF;
    }
    return lbl_803EC898.cost2S[(s8)ux + (s8)uy * 0x40];
}

extern "C" void fn_8016FEE8(Unit* u, int x_, int y_, void* o, int mv, u8 act, u16 thr, int fl, u8 f9, int rng) {
    int ux = (s8)u->x;
    int uy = (s8)u->y;
    s16 d;
    u16 bd;
    s16 d24;
    s16 bx;
    s16 by;
    s16 ax;
    s16 ay;
    s16 cx;
    s16 cy;
    s16 b22;
    int x0;
    int y0;
    int x1;
    int y1;
    int x;
    int y;
    if (fl) {
        fn_80165B48(x_, y_, u, 7, lbl_803EC898.w * lbl_803EC898.h);
    } else {
        fn_80165CB0(x_, y_, u, 7, lbl_803EC898.w * lbl_803EC898.h);
    }
    d = CostAt(ux, uy, x_, y_);
    bd = 0xFFFF;
    d24 = -1;
    bx = -1;
    b22 = 0x7FFF;
    if (rng < 0) {
        rng = fn_8012408C(u);
    }
    x0 = ux - rng;
    if (x0 < lbl_803EC898.x0) {
        x0 = lbl_803EC898.x0;
    }
    y0 = uy - rng;
    if (y0 < lbl_803EC898.y0) {
        y0 = lbl_803EC898.y0;
    }
    x1 = ux + rng;
    if (x1 > lbl_803EC898.x1 - 1) {
        x1 = lbl_803EC898.x1 - 1;
    }
    y1 = uy + rng;
    if (y1 > lbl_803EC898.y1 - 1) {
        y1 = lbl_803EC898.y1 - 1;
    }
    for (y = y0; y <= y1; y++) {
        for (x = x0; x <= x1; x++) {
            if (rng >= ABS__rd_fn_8016FA34(ux - x) + ABS__rd_fn_8016FA34(uy - y)) {
                if (((Map*)&lbl_803EC898)->costS[(s8)x + (s8)y * 0x40] >= 0 && ((Map*)&lbl_803EC898)->b5S[(s8)x + (s8)y * 0x40] == 0 && !fn_801658E4(u, (s8)x, (s8)y)) {
                    u8 t = ((Map*)&lbl_803EC898)->ter[0][(s8)x + (s8)y * 0x40];
                    if ((t == 0 || t == u->tid) && ((Map*)&lbl_803EC898)->cost2S[(s8)x + (s8)y * 0x40] >= 0) {
                        BOOL ok = 1;
                        int ix0 = x - mv;
                        int iy0 = y - mv;
                        int ix1 = x + mv;
                        int iy1 = y + mv;
                        int ix;
                        int iy;
                        if (ix0 < lbl_803EC898.x0) ix0 = lbl_803EC898.x0;
                        if (iy0 < lbl_803EC898.y0) iy0 = lbl_803EC898.y0;
                        if (ix1 > lbl_803EC898.x1 - 1) ix1 = lbl_803EC898.x1 - 1;
                        if (iy1 > lbl_803EC898.y1 - 1) iy1 = lbl_803EC898.y1 - 1;
                        for (iy = iy0; iy <= iy1; iy++) {
                            for (ix = ix0; ix <= ix1; ix++) {
                                if (mv >= ABS__rd_fn_8016FA34(x - ix) + ABS__rd_fn_8016FA34(y - iy)) {
                                    u8 id = ((Map*)&lbl_803EC898)->ter[0][(s8)ix + (s8)iy * 0x40];
                                    if (id) {
                                        Unit* v = o ? UnitGet(id) : 0;
                                        if ((*(int (**)(void*, Unit*))(*(int*)o + 8))(o, v)) {
                                            fn_801148CC(&lbl_803EC898, fn_80165818());
                                            fn_80165AD4(ix, iy, 0, u->team, 0xC, lbl_803EC898.w * lbl_803EC898.h);
                                            if (lbl_803EC898.cost2S[(s8)ix + (s8)iy * 0x40] <= mv) {
                                                ok = 0;
                                            }
                                        }
                                    }
                                }
                            }
                        }
                        if (ok) {
                            if (thr < fn_801676D8((s8)x, (s8)y)) {
                                if (bd > fn_801676D8((s8)x, (s8)y)) {
                                    bd = fn_801676D8((s8)x, (s8)y);
                                    ax = x;
                                    ay = y;
                                }
                            } else {
                                int c = lbl_803EC898.cost2S[(s8)x + (s8)y * 0x40];
                                if ((s16)d < c) {
                                    if (b22 > c) {
                                        b22 = c;
                                        cx = x;
                                        cy = y;
                                    }
                                } else if (c < d || fn_801676D8((s8)x, (s8)y) < d24) {
                                    d = c;
                                    d24 = fn_801676D8((s8)x, (s8)y);
                                    by = y;
                                    bx = x;
                                }
                            }
                        }
                    }
                }
            }
        }
    }
    if (bx != -1) {
        fn_80160610(act, (s8)bx, (s8)by, 0, (s8)bx, (s8)by, -1, 0, 0);
    } else if (f9 && b22 != 0x7FFF) {
        fn_80160610(act, (s8)cx, (s8)cy, 0, (s8)cx, (s8)cy, -1, 0, 0);
    } else if (f9 && bd != 0xFFFF) {
        fn_80160610(act, (s8)ax, (s8)ay, 0, (s8)ax, (s8)ay, -1, 0, 0);
    }
}
}
