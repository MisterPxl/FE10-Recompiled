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
void fn_80165E18(void *, int, int);
unsigned char fn_8010E398(void *, void *);
int fn_801658E4(void *, signed char, signed char);
extern unsigned char *lbl_804CB810;
extern const short lbl_8036B278[][2];
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
extern unsigned char lbl_80387338[16], lbl_80387308[16];
#pragma cplusplus on
#pragma cplusplus reset
extern unsigned char lbl_803CA870[], lbl_803EC898[];
extern void *fn_80171494(void *, int, void *, void *, void *);
void fn_80039708(void *, signed char, signed char);
extern unsigned char lbl_803CA870[304];
extern unsigned char lbl_803E7320[4616];
#pragma push
#pragma use_lmw_stmw on
#pragma pop
void fn_80165F94();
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
unsigned char fn_8010E398(void *, void *);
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

namespace rd_fn_8016D27C {
#ifndef RQ_TYPES_H__rd_fn_8016D27C
#ifndef RQ_BASE_H__rd_fn_8016D27C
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
class Filter {
public:
    virtual int check(Unit*);
    virtual int at(int, int, int);
};
struct ListHdr { int n; };
struct Filt {
    void* vt;
    Unit* u;
};
extern Unit* lbl_804CB810 __asm__("lbl_804CB810");
extern "C" int fn_8010E398(void*, void*);
static inline Unit* UnitGet(int id) {
    id = (u8)id;
    if (id) {
        return &lbl_804CB810[id - 1];
    }
    return 0;
}
extern ListHdr lbl_803E7320[] __asm__("lbl_803E7320");
extern s16 lbl_8036B278[] __asm__("lbl_8036B278");
extern u8 lbl_80387308[] __asm__("lbl_80387308");
extern "C" void fn_80165E18(Unit*, int, int);
extern "C" int fn_801658E4(Unit*, s8, s8);
extern "C" void fn_800CFB34(ListHdr*);
extern "C" void fn_80039708(void*, int, int);
static inline BOOL SameT(Unit* a, Unit* b, int w) {
    return (u8)fn_8010E398(a->team, b->team) == w;
}
static inline s16 C2(Map* m, int x, int y) { return m->cost2S[(s8)x + (s8)y * 0x40]; }
static inline u8 T0(Map* m, int x, int y) { return m->ter[0][(s8)x + (s8)y * 0x40]; }
static inline int Cnt(Map* m, Unit* u, s16 y, s16 x, Filt& g) {
    int n = 0;
    s16* d;
    g.u = u;
    g.vt = lbl_80387308;
    for (d = lbl_8036B278; *d != 0x7FFF; d += 2) {
        int py = y + d[1];
        int px = x + d[0];
        BOOL o = 0;
        if (px < m->x0 || m->x1 - 1 < px || py < m->y0 || m->y1 - 1 < py) {
            o = 1;
        }
        if (!o && T0(m, px, py) && ((Filter*)&g)->check(UnitGet(T0(m, px, py)))) {
            n++;
        }
    }

    return n;
}
struct PanelRange { void *vt; Unit *unit; u8 mode; };
extern "C" void fn_80165F94(Unit*,int,int);
extern "C" void fn_80166110(Unit*,int,int);
extern "C" u8 lbl_803877D0[];

extern "C" BOOL fn_80171494(Unit *u, u8 mode, u32 flags, s16 *outX, s16 *outY) {
    Map *m;
    s16 best = 0x7fff, bestTerrain = -1;
    int by, bx;
    int y,x;
    Filt filter;
    PanelRange range, finalRange;
    fn_80165F94(u,6,lbl_803EC898.w*lbl_803EC898.h);
    if(flags&0x100) fn_80166110(u,7,((Map*)::lbl_803EC898)->w*lbl_803EC898.h);
    else fn_80165E18(u,7,((Map*)::lbl_803EC898)->w*lbl_803EC898.h);
    if(flags&8) mode &= ~1;
    if(flags&16) mode &= ~2;
    m=(Map*)::lbl_803EC898;
    u32 emptyOnly=flags&1, checkTeam=flags&2, checkNeighbors=flags&4;
    for(y=lbl_803EC898.y0;y<=lbl_803EC898.y1-1;++y) {
        for(x=lbl_803EC898.x0;x<=lbl_803EC898.x1-1;++x) {
            if(C2(m,x,y)<0) continue;
            if(m->b5S[(s8)y*64+(s8)x]) continue;
            if(fn_801658E4(u,(s8)x,(s8)y)) continue;
            if(emptyOnly && T0(&lbl_803EC898,x,y)) continue;
            if(checkTeam && T0(&lbl_803EC898,x,y) && SameT(u,UnitGet(T0(&lbl_803EC898,x,y)),1)) continue;
            if(checkNeighbors && Cnt(m,u,y,x,filter)) continue;
            range.vt=lbl_803877D0; range.unit=u; range.mode=mode;
            fn_800CFB34(lbl_803E7320);
            fn_80039708(&range,(s8)x,(s8)y);
            if(lbl_803E7320->n) {
                int terrain=lbl_803EC898.costS[(s8)x+(s8)y*64];
                s16 cost=C2(&lbl_803EC898,x,y);
                if(T0(&lbl_803EC898,x,y)) terrain=-1;
                if(cost<best) {
                    if(terrain<0 && bestTerrain>=0) continue;
                    best=cost; bestTerrain=terrain; bx=x; by=y;
                } else if(terrain>=0 && bestTerrain<0) {
                    best=cost; bestTerrain=terrain; bx=x; by=y;
                }
            }
        }
    }
    if(best!=0x7fff) {
        finalRange.vt=lbl_803877D0; finalRange.unit=u; finalRange.mode=mode;
        fn_800CFB34(lbl_803E7320);
        fn_80039708(&finalRange,(s8)bx,(s8)by);
        *outX=bx; *outY=by;
        return 1;
    }
    fn_800CFB34(lbl_803E7320);
    return 0;
}
}
