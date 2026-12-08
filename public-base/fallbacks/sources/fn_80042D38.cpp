#ifndef COMMON_H
typedef signed char s8;
typedef unsigned char u8;
typedef signed short s16;
typedef unsigned short u16;
typedef unsigned long u32;
typedef unsigned long long u64;
#endif
extern unsigned char *fn_80060728(void *);
extern int fn_80114D00(void *);
extern unsigned char lbl_803EC898[];
extern unsigned char *lbl_804CB814;
extern unsigned char *lbl_804CB810;
int fn_8011799C(void *, int, int);
void fn_8010E41C(void *, int);
extern unsigned char lbl_803CAB38[2440];
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma optimization_level 3
#pragma optimization_level reset
#pragma scheduling on
#pragma optimization_level 3
#pragma optimization_level reset
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma optimization_level 3
#pragma optimization_level reset
#pragma optimization_level 3
#pragma optimization_level reset
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma scheduling reset
int fn_80114D00(void *);
#pragma optimization_level 3
#pragma use_lmw_stmw on
#pragma use_lmw_stmw reset
#pragma optimization_level reset
#pragma optimization_level 3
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
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma optimization_level 3
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma optimization_level 3
#pragma optimization_level reset
#pragma optimization_level 4
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma push
#pragma optimization_level reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma optimization_level reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma optimization_level reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma optimization_level reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma optimization_level reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma optimization_level reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma optimization_level reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma optimization_level reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma optimization_level reset
#pragma optimization_level reset
#pragma optimization_level reset
#pragma cplusplus on

namespace rd_fn_80042C84 {
#ifndef RT_TYPES_H__rd_fn_80042C84
typedef unsigned char u8;
typedef signed char s8;
typedef unsigned short u16;
typedef signed short s16;
typedef unsigned int u32;
typedef unsigned long long u64;
typedef struct GameState {
    u8 pad0[0x11];
    u8 side;  /* 0x11: phase */
    u16 f12;  /* 0x12 */
    u8 sideOn[4]; /* 0x14 */
    u8 pad18[0x9a - 0x18];
    s8 s9a;
    s8 s9b;
    u8 f9c;
    u8 pad9d[0xb0 - 0x9d];
    u32 fb0;
    u32 fb4;
    u16 fb8;
    u16 fba;
    u32 fbc;
    u8 padc0[0x144 - 0xc0];
    char* names[0x80];  /* 0x144 */
    u32 hashes[0x80];   /* 0x344 */
    u8 bits[0x10];      /* 0x544 */
    u8 x554[0x988 - 0x554]; /* 0x554 */
} GameState;
typedef struct Slot {
    u8* data; /* 0x00: d+0x12 type, d+0x16 might */
    u8 uses;  /* 0x04 */
    u8 f80 : 1; /* 0x05 flag bits, MSB first */
    u8 f40 : 1;
    u8 f20 : 1;
    u8 f10 : 1;
    u8 f08 : 1;
    u8 f04 : 1;
    u8 f02 : 1;
    u8 f01 : 1;
    u8 pad6[0x28 - 6];
} Slot;
typedef struct SkillEnt {
    u8* d;  /* d+0x1F: cost */
    u8 b4;
    u8 b5;
    u8 pad[2];
} SkillEnt;
typedef struct Hp {
    u16 hi : 6;
    u16 n : 3;
    u16 lo : 7;
} Hp;
typedef struct Unit {
    u8 pad0[0xe8];
    struct Unit* next; /* 0xE8 */
    void* ec; /* 0xEC */
    u8 padf0[0xf4 - 0xf0];
    union { u8* f4; int f4x; }; /* 0xF4 */
    struct Unit* f8; /* 0xF8 */
    u8 fc; /* 0xFC */
    u8 padfd[0x102 - 0xfd];
    s8 x102; /* 0x102 map x */
    s8 y103; /* 0x103 map y */
    u8 pad104[0x108 - 0x104];
    u32 f108; /* 0x108 */
    u32 f10c; /* 0x10C */
    union {
        u8 x110[4]; /* 0x110 */
        Hp h;
    };
    s8 s114;    /* 0x114 */
    u8 pad115[0x12c - 0x115];
    union {
        u8 x12c[0x1bc - 0x12c]; /* 0x12C */
        SkillEnt skills[18];
    };
    Slot items[7]; /* 0x1BC */
    u8 pad2d4[0x37c - 0x2d4];
    s16 f37c; /* 0x37C */
    u8 pad37e[0x386 - 0x37e];
    s16 f386; /* 0x386 */
    u16 f388; /* 0x388 */
    u8 pad38a[0x38f - 0x38a];
    u8 f38f; /* 0x38F */
    u8 pad390[0x3f0 - 0x390];
    struct Unit* u3f0; /* 0x3F0 */
} Unit;
#define FLAGS__rd_fn_80042C84(u) (*(u64*)&(u)->f108)
#endif
#pragma use_lmw_stmw on
extern GameState lbl_803CAB38 __asm__("lbl_803CAB38");
extern u8 lbl_803EC898[] __asm__("lbl_803EC898");
extern Unit** lbl_804CB814 __asm__("lbl_804CB814");
extern u8* lbl_804CB810 __asm__("lbl_804CB810");
extern "C" int fn_8011799C(void*, int, int);
extern "C" u32* fn_80060728(void*);
extern "C" void fn_8010E41C(char*, int);
struct Group { Unit* head; u8 pad[8]; };
static inline Unit* unitAt(u8 id) {
    return id ? (Unit*)(lbl_804CB810 + (id - 1) * 0x3f0) : 0;
}
extern "C" const float lbl_804CCDE8;
extern "C" void fn_80102E10(void *, int, float, int, int);

extern "C" void fn_80042D38(void)
{
    u8 active[12], eligible[12];
    int i;
    for (i = 0; i < 4; ++i) {
        if (lbl_803CAB38.sideOn[i] && ((fn_80060728(&lbl_803CAB38)[1] >> 28) & 3) == 2) {
            int count = 0;
            Unit *head = ((Group *)lbl_804CB814)[i].head, *u;
            for (u=head; u; ) {
                u32 flags = u->f10c;
                u = u->next;
                if (!(flags & 1)) ++count;
            }
            if (!count) for (u=head; u; ) {
                Unit *next = u->next;
                { u64 mask = ~1ULL; FLAGS__rd_fn_80042C84(u) &= mask; }
                u = next;
            }
        }
    }
    fn_8010E41C((char *)active, 3);
    for (i=1; i<=254; ++i) {
        Unit *u = unitAt(i);
        if (u->ec && active[u->f4[8]]) {
            if (((fn_80060728(&lbl_803CAB38)[1] >> 28) & 3) != 2)
                { u64 mask = ~1ULL; FLAGS__rd_fn_80042C84(u) &= mask; }
            if (!((fn_80060728(&lbl_803CAB38)[0] >> 12) & 1) && fn_8011799C(lbl_803EC898, u->x102, u->y103))
                fn_80102E10(u, 16, lbl_804CCDE8, 0, 0);
            { u64 mask = ~0x800ULL; FLAGS__rd_fn_80042C84(u) &= mask; }
        }
    }
    fn_8010E41C((char *)eligible, 0);
    for (i=1; i<=254; ++i) {
        Unit *u = unitAt(i);
        unsigned char *person = (u8 *)u->ec;
        if (person && eligible[u->f4[8]]) {
            unsigned char value = ((u8 *)u)[0x379];
            value = (s8)value < 0 ? person[0xe3] : value;
            *(u16 *)&u->f37c += value;
            { u64 mask = ~0ULL; FLAGS__rd_fn_80042C84(u) &= mask; }
        }
    }
    fn_80114D00(lbl_803EC898);
}
}
