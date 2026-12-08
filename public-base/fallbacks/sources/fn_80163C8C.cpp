#ifndef COMMON_H
typedef signed char s8;
typedef unsigned char u8;
typedef signed short s16;
typedef unsigned short u16;
typedef signed long s32;
typedef unsigned long u32;
typedef unsigned long long u64;
#endif
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
extern void fn_8016F94C(void *, int, int, int, unsigned short, int, int, int);
extern unsigned char lbl_803EC898[88295];
extern unsigned char lbl_803CAB38[], lbl_804183F0[];
extern unsigned char lbl_803EC898[88295];
extern unsigned char lbl_80387308[16];
signed char fn_8012408C(void *);
int fn_80171378(short, short, void *);
unsigned short fn_801676D8(signed char x, signed char y);
void *fn_801181E8(void *, signed char, signed char);
int fn_801658E4(unsigned char *unit, signed char x, signed char y);
void fn_80165F94(unsigned char *unit, int mode, int cost);
#pragma dont_inline on
#pragma push
#pragma use_lmw_stmw on
#pragma push
#pragma use_lmw_stmw on
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma pop
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma dont_inline reset
extern unsigned char lbl_80387308[16];
#pragma dont_inline reset
#pragma dont_inline on
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma dont_inline reset
int fn_801658E4(unsigned char *unit, signed char x, signed char y);
extern unsigned char lbl_803EC898[88295];
#pragma push
#pragma use_lmw_stmw on
#pragma push
#pragma use_lmw_stmw on
#pragma pop
void *fn_8010B240(int);
#pragma push
#pragma use_lmw_stmw on
extern void *fn_8010B240(int);
void fn_80165F94(unsigned char *unit, int mode, int cost);
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma use_lmw_stmw on
#pragma use_lmw_stmw reset
unsigned short fn_801676D8(signed char x, signed char y);
#pragma use_lmw_stmw on
#pragma use_lmw_stmw on
#pragma push
#pragma dont_inline on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma use_lmw_stmw reset
#pragma use_lmw_stmw on
#pragma use_lmw_stmw reset
#pragma push
#pragma opt_common_subs off
#pragma cplusplus on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma dont_inline on
#pragma cplusplus on
#pragma push
#pragma use_lmw_stmw on
#pragma cplusplus on
#pragma cplusplus reset
#pragma pop
#pragma cplusplus reset
#pragma dont_inline reset
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma dont_inline on
#pragma cplusplus on
#pragma cplusplus reset
#pragma dont_inline reset
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma pop
#pragma push
#pragma use_lmw_stmw reset
#pragma use_lmw_stmw reset
#pragma cplusplus on

namespace rd_fn_80163178 {
#ifndef RQ_TYPES_H__rd_fn_80163178
#ifndef RQ_BASE_H__rd_fn_80163178
typedef unsigned char u8;
typedef signed char s8;
typedef unsigned short u16;
typedef signed short s16;
typedef unsigned int u32;
typedef signed int s32;
typedef unsigned long long u64;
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
struct AiCfg {
    u8 b0;       /* 0x00 */
    u8 b1;       /* 0x01 */
    u8 flags;    /* 0x02 */
    u8 pad3[5];
    int op;      /* 0x08 */
    int padC;
    int res[5];  /* 0x10 */
    Unit* order[0x80]; /* 0x24 */
    Unit** cursor; /* 0x224 */
    u8 pad228[4];
    u8 done;     /* 0x22C */
    u8 pad22D[0x250 - 0x22D];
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
extern AiCfg lbl_804183F0 __asm__("lbl_804183F0");
#endif
#pragma use_lmw_stmw on
struct Filt {
    void* vt;
    Unit* u;
    Filt(void* v, Unit* w) {
        u = w;
        vt = v;
    }
};
extern u8 lbl_80387308[] __asm__("lbl_80387308");
extern "C" void fn_80165F94(Unit*, int, int);
extern "C" void fn_8016F94C(Unit*, int, int, int, u16, int, int, int);
extern "C" short lbl_8036B060[4][2];
extern "C" unsigned char *fn_8010B240(unsigned char);
extern "C" int fn_8011799C(Map *, int, int);
extern "C" unsigned char fn_80118098(Map *, int, int);
extern "C" signed char fn_8012408C(Unit *);
extern "C" int fn_801658E4(Unit *, signed char, signed char);
extern "C" void *fn_801181E8(Map *, int, int);
extern "C" unsigned short fn_801676D8(signed char, signed char);
extern "C" int fn_80171378(short, short, Filt *);

extern "C" unsigned char fn_80163C8C(Unit *unit, unsigned short limit)
{
    if ((lbl_804183F0.flags & 2) || (unit->w3B4 & 0x07000000)) {
        return 0;
    } else {
    Map *map = &lbl_803EC898;
    int bestScore = 0x7fffffff;
    int bestCost = 255;
    short originX, originY, bestX, bestY;
    int radius, minX, minY, maxX, maxY, x, y;
    fn_80165F94(unit, 6, -1);
    originX = (signed char)unit->x;
    originY = (signed char)unit->y;
    radius = fn_8012408C(unit);
    minX = originX - radius;
    if (minX < lbl_803EC898.x0) minX = lbl_803EC898.x0;
    minY = originY - radius;
    if (minY < lbl_803EC898.y0) minY = lbl_803EC898.y0;
    maxX = originX + radius;
    if (maxX > lbl_803EC898.x1 - 1) maxX = lbl_803EC898.x1 - 1;
    maxY = originY + radius;
    if (maxY > lbl_803EC898.y1 - 1) maxY = lbl_803EC898.y1 - 1;
    for (y = minY; y <= maxY; ++y) {
        int dy = originY - y;
        int negativeDy = -dy;
        int rowIndex = (signed char)y * 64;
        unsigned char *halfwordRow = (unsigned char *)&lbl_803EC898 + rowIndex * 2;
        unsigned char *byteRow = (unsigned char *)&lbl_803EC898 + rowIndex;
        for (x = minX; x <= maxX; ++x) {
            int vertical = dy;
            if (vertical < 0) vertical = negativeDy;
            int dx = originX - x;
            int cell = (signed char)x + (signed char)y * 64;
            unsigned int direction;
            int score;
            short cost;
            if (radius < (dx < 0 ? -dx : dx) + vertical) continue;
            if (((short *)(halfwordRow + 0x710e))[(signed char)x] < 0) continue;
            if (((signed char *)byteRow)[0xf18e + (signed char)x]) continue;
            if (fn_801658E4(unit, (signed char)x, (signed char)y)) continue;
            if (byteRow[0xd + (signed char)x]) continue;
            void *adjacent = 0;
            for (direction = 0; direction < 4; ++direction) {
                int nx = (short)x + lbl_8036B060[direction][0];
                int ny = (short)y + lbl_8036B060[direction][1];
                if (fn_8011799C(&lbl_803EC898, (signed char)nx, (signed char)ny)) {
                    unsigned char id = fn_80118098(&lbl_803EC898, (signed char)nx, (signed char)ny);
                    if ((*(unsigned char **)((unsigned char *)fn_8010B240(id) + 8))[7] & 0x40) {
                        adjacent = fn_8010B240(id);
                        break;
                    }
                }
            }
            if (!adjacent && !(*(unsigned char **)((unsigned char *)fn_801181E8(map, (signed char)x, (signed char)y) + 8))[6])
                continue;
            if (limit < fn_801676D8((signed char)x, (signed char)y)) continue;
            Filt target(lbl_80387308, unit);
            score = fn_80171378((short)x, (short)y, &target);
            if (score > bestScore) continue;
            cost = map->curS[cell];
            if (cost >= bestCost) continue;
            bestCost = (unsigned char)cost;
            bestX = x;
            bestY = y;
            bestScore = score;
        }
    }
    if (bestScore != 0x7fffffff && map->ter[0][(signed char)bestX + (signed char)bestY * 64] != unit->tid)
        fn_8016F94C(unit, bestX, bestY, 1, 0xffff, 0, 0, -1);
    return lbl_804183F0.done;
    }
}
}
