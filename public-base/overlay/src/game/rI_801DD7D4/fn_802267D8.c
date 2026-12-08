/* fn_802267D8: matched in our reconstruction of revision 0 (unit text_801DD72C), absent from the public
 * project. Extracted by tools/public_base/public_base_export.py with the declarations it needs; checked with
 * tools/check_func.py against both revisions. */
extern void *lbl_8038F588[], *lbl_8038F548[], *lbl_8038C260[];
extern int lbl_804CB7A8;
void *fn_8010B22C(void *);
extern int *fn_8011A158(void *);
extern unsigned int lbl_804CB700;
#ifndef COMMON_H
typedef signed char s8;
typedef unsigned char u8;
typedef signed short s16;
typedef unsigned short u16;
typedef signed long s32;
typedef unsigned long u32;
typedef signed long long s64;
typedef unsigned long long u64;
typedef float f32;
typedef double f64;
typedef int BOOL;
#endif
int fn_801E7A28();
void *fn_80079150(unsigned int);
extern char *lbl_804CB814;
int fn_8002460C(void);
extern const char lbl_8036F03C[];
extern int fn_801E5640(void *, int, int);
extern int fn_801E5734();
extern unsigned char lbl_8038CEA8[], lbl_8036EF28[];
extern unsigned char lbl_8038CAF0[];
typedef struct { short x, y; } FE10ShortPair;
extern void fn_801E459C(void *, void *, FE10ShortPair *, int);
extern void fn_801E495C();
extern void *lbl_8038C294[];
extern unsigned char lbl_803CA870[304];
#pragma cplusplus on
extern "C" void fn_801E2F40(void *self, void *key);
#pragma cplusplus reset
void fn_801E5448(void *self, void *key);
int fn_801E5640(void *object, int id, int recursive);
int fn_801E5734();
extern void *lbl_8038CB1C[];
extern void *lbl_8038CD64[];
extern void *lbl_8038CD98[];
extern void *lbl_8038CA88[];
void fn_801EA538(char *p, char *v);
extern void fn_801E5448(void *, void *);
extern void *fn_80079150(unsigned int);
extern void fn_801E2F40(void *, void *);
extern void *lbl_8038CB1C[], *lbl_8038CD64[], *lbl_8038C294[], *lbl_8038CD98[], *lbl_8038CA88[];
extern int fn_8002460C(void);
int fn_801E5640(void *, int, int);
int fn_801E5640(void*, int, int);
extern void *lbl_8038FA04[];
#pragma cplusplus on
extern "C" void fn_802236D8(char *self);
extern "C" void *fn_80223998(char *p);
#pragma cplusplus off
extern unsigned char lbl_8038CD00[], lbl_8038FE60[], lbl_8038C9C8[], lbl_8038FB10[];
unsigned char fn_80226BF0(void);
extern void *fn_8010B22C(void *);
void fn_801E495C(void *, int, short *, int);
#pragma cplusplus on
namespace rd_fn_801F19A0 {
/* fn_801F19A0: builds the four widgets of a unit-list screen (0x84 unit list, 0x7c selector,
   0x50 caption, 0x50 detail box) and fills the list from both unit chains.
   Lever (m37): the caption text pointer as a cast self-copy local right before its store
   (`char* s = lbl_8036F03C + 1; s = (char*)(void*)s;`) swaps the r0/r5 volatile pair. */
#ifndef RI_WF_H__rd_fn_801F19A0
#define RI_WF_H__rd_fn_801F19A0
/* Widget base and common derived constructors, written as inlines. Field names are guesses. */
#ifndef RI_801DD7D4_TYPES_H__rd_fn_801F19A0
#define RI_801DD7D4_TYPES_H__rd_fn_801F19A0

typedef unsigned char u8;
typedef signed char s8;
typedef unsigned short u16;
typedef signed short s16;
typedef unsigned int u32;
typedef signed int s32;
typedef unsigned long long u64;
typedef signed long long s64;
typedef float f32;
typedef double f64;
typedef int BOOL;
#define TRUE__rd_fn_801F19A0 1
#define FALSE__rd_fn_801F19A0 0

#ifndef NULL__rd_fn_801F19A0
#define NULL__rd_fn_801F19A0 0
#endif

/* Input-blocked test used widely in this region. The original reads the global
   twice with no CSE before branching, which volatile plus two locals reproduces.
   The global is probably not really volatile. */
#ifdef __cplusplus
extern "C" {
#endif
extern volatile u32 lbl_804CB700;
#ifdef __cplusplus
}
#endif
static inline BOOL inputBlocked(void) {
    u32 f1 = lbl_804CB700;
    u32 f2 = lbl_804CB700;
    BOOL b = FALSE__rd_fn_801F19A0;
    if ((f1 & 0x10) && !(f2 & 0x20)) {
        b = TRUE__rd_fn_801F19A0;
    }
    return b;
}

#endif

#ifndef RI_VOBJ_H__rd_fn_801F19A0
#define RI_VOBJ_H__rd_fn_801F19A0
/* Generic stand-ins for classes whose virtual tables are only known by slot.
   VO4 has its vptr at +4 (first member is a word), VO0 at +0.
   vXX is the method at vtable byte offset 0xXX. Return types and parameters are
   what the matched callers need; they are not recovered source declarations. */
class VO4 {
public:
    u32 x0;
    virtual int v08();
    virtual int v0C();
    virtual int v10();
    virtual int v14();
    virtual int v18();
    virtual int v1C();
    virtual int v20();
    virtual int v24();
    virtual int v28();
    virtual int v2C();
    virtual int v30();
    virtual int v34();
    virtual int v38();
    virtual int v3C();
    virtual int v40();
    virtual int v44();
    virtual int v48();
    virtual int v4C();
    virtual int v50();
    virtual int v54();
    virtual int v58();
    virtual int v5C();
    virtual int v60();
    virtual int v64();
    virtual int v68();
    virtual int v6C();
    virtual f32 v70();
    virtual int v74();
    virtual int v78();
    virtual int v7C();
    virtual int v80();
    virtual int v84();
    virtual int v88();
    virtual int v8C();
    virtual int v90(int);
    virtual int v94();
    virtual int v98();
    virtual int v9C();
    virtual int vA0(void*);
    virtual int vA4();
    virtual int vA8();
    virtual int vAC();
    virtual int vB0();
    virtual int vB4();
    virtual int vB8();
    virtual int vBC();
    virtual int vC0();
    virtual int vC4();
    virtual int vC8();
    virtual int vCC();
    virtual int vD0();
    virtual int vD4();
    virtual int vD8();
    virtual int vDC();
    virtual int vE0();
    virtual int vE4();
    virtual int vE8();
    virtual int vEC();
    virtual int vF0();
    virtual int vF4();
    virtual int vF8();
    virtual int vFC();
    virtual int v100();
    virtual int v104();
    virtual int v108();
    virtual int v10C();
    virtual int v110();
    virtual int v114();
    virtual int v118();
    virtual int v11C();
    virtual int v120();
    virtual int v124();
    virtual int v128();
    virtual int v12C();
    virtual int v130();
    virtual int v134();
    virtual int v138();
    virtual int v13C();
    virtual int v140();
    virtual int v144();
    virtual int v148();
    virtual int v14C();
    virtual int v150();
    virtual int v154();
    virtual int v158();
    virtual int v15C();
    virtual int v160();
    virtual int v164();
    virtual int v168();
    virtual int v16C();
    virtual int v170();
    virtual int v174();
    virtual int v178();
    virtual int v17C();
    virtual int v180();
    virtual int v184();
    virtual int v188();
    virtual int v18C();
    virtual int v190();
    virtual int v194();
    virtual int v198();
    virtual int v19C();
    virtual int v1A0();
    virtual int v1A4();
    virtual int v1A8();
    virtual int v1AC();
    virtual int v1B0();
    virtual int v1B4();
    virtual int v1B8();
    virtual int v1BC();
    virtual int v1C0();
    virtual int v1C4();
    virtual int v1C8();
    virtual int v1CC();
    virtual int v1D0();
    virtual int v1D4();
    virtual int v1D8();
    virtual int v1DC();
    virtual int v1E0();
    virtual int v1E4();
    virtual int v1E8();
    virtual int v1EC();
    virtual int v1F0();
    virtual int v1F4();
    virtual int v1F8();
    virtual int v1FC();
};

class VO0 {
public:
    virtual int v08();
    virtual int v0C();
    virtual int v10();
    virtual f32 v14();
    virtual int v18();
    virtual int v1C();
    virtual int v20();
    virtual int v24();
    virtual int v28();
    virtual int v2C();
    virtual int v30();
    virtual int v34(int);
    virtual int v38();
    virtual int v3C();
    virtual int v40();
    virtual int v44();
    virtual int v48(int);
    virtual int v4C(int);
    virtual int v50();
    virtual int v54();
    virtual int v58(int);
    virtual int v5C();
    virtual int v60(int);
    virtual int v64();
    virtual int v68(int);
    virtual int v6C();
    virtual int v70(int);
    virtual int v74(void*);
    virtual int v78();
    virtual int v7C();
};

/* same as VO0, every slot takes no arguments */
class VO0N {
public:
    virtual int v08();
    virtual int v0C();
    virtual int v10();
    virtual int v14();
    virtual int v18();
    virtual int v1C();
    virtual int v20();
    virtual int v24();
    virtual int v28();
    virtual int v2C();
    virtual int v30();
    virtual int v34();
    virtual int v38();
    virtual int v3C();
    virtual int v40();
    virtual int v44();
    virtual int v48();
    virtual int v4C();
    virtual int v50();
    virtual int v54();
    virtual int v58();
    virtual int v5C();
    virtual int v60();
    virtual int v64();
    virtual int v68();
    virtual int v6C();
    virtual int v70();
    virtual int v74();
    virtual int v78();
    virtual int v7C();
};
#endif

extern "C" {
void* fn_80079150(u32);
void fn_801E5448(void*, void*);
void* fn_801E7A28(void*);
void fn_801E459C(void*, void*, void*, int);
void fn_801E2F40(void*, void*);
extern u8 lbl_8038CB1C[], lbl_8038CAF0[], lbl_8038CD00[], lbl_8038F588[], lbl_8038C294[], lbl_8038C260[];
extern u8 lbl_8038C9C8[], lbl_8038F4F8[], lbl_8038F740[], lbl_8038F4C0[], lbl_8038F548[], lbl_8038CC9C[];
extern u8 lbl_8038FA04[], lbl_8038CAC0[];
extern void** lbl_804CB814;
}
struct WF {
    void* vt; int rc; s16 id; s16 x0, y0, x1, y1; s16 ix0, iy0, ix1, iy1;
    s16 a1a, a1c, tx, ty; u8 c[4]; s16 a26, a28; f32 sx, sy, sz; u32 flags; void* a3c;
};
static inline void wfInit(WF* w, s16 x0, s16 y0, s16 x1, s16 y1, s16 ix1, s16 iy1, s16 a26, int fl) {
    w->rc = 0;
    w->vt = lbl_8038CB1C;
    w->id = -1;
    w->x0 = x0; w->y0 = y0; w->x1 = x1; w->y1 = y1;
    w->ix0 = 0; w->iy0 = 0; w->ix1 = ix1; w->iy1 = iy1;
    w->a1a = 0; w->a1c = 0; w->tx = 0; w->ty = 0;
    w->c[0] = 0xff; w->c[1] = 0xff; w->c[2] = 0xff; w->c[3] = 0xff;
    w->a26 = a26; w->a28 = 0;
    w->sx = 1.0f; w->sy = 1.0f; w->sz = 1.0f;
    w->flags = fl; w->a3c = 0;
}
struct LN { void* prev; void* next; };
struct G40 { WF w; int a40; LN l44; };
static inline void lnInit(LN* l) { l->next = l; l->prev = l; }
static inline void gInit(G40* g, s16 x0, s16 y0, s16 x1, s16 y1, s16 ix1, s16 iy1, s16 a26, int fl) {
    wfInit(&g->w, x0, y0, x1, y1, ix1, iy1, a26, fl);
    g->w.vt = lbl_8038CAF0;
    g->a40 = 0;
    lnInit(&g->l44);
}
class Lst { public: virtual int v08(); virtual int v0C(); virtual int v10(); virtual int v14(); virtual int v18(); virtual int v1C();
 virtual int v20(); virtual int v24(); virtual int v28(); virtual int v2C(); virtual int v30(void*); virtual int v34(); virtual int v38(void*); };
struct L84 { WF w; int a40; LN l44; int a4c; u8 a50, a51; s16 a52; u8 p54[2]; s16 a56, a58, a5a, a5c, a5e; f32 a60; s16 a64; u8 p66[0xa]; int a70; LN l74; void* a7c; int a80; void* a84; };
static inline void l84Init(L84* o, s16 x0, s16 y0, s16 x1, s16 y1, s16 ix1, s16 iy1, s16 a26, int fl) {
    gInit((G40*)o, x0, y0, x1, y1, ix1, iy1, a26, fl);
    o->w.vt = lbl_8038CD00;
    o->a4c = 0;
    o->a50 = 1;
    o->a51 = 0;
    o->a52 = 0;
    o->a56 = -0x8000;
    o->a58 = -0x8000;
    o->a5a = 0;
    o->a5c = 3;
    o->a5e = 0x1e;
    o->a60 = 0.0f;
    o->a64 = 0;
    o->a70 = 0;
    {LN* l = &o->l74; l->next = l; l->prev = l;}
    o->a7c = 0;
    ((Lst*)o)->v2C();
}
struct Eff { void* vt; int a4; int a8; u8 ac, ad; u8 pe[6]; s16 a14; u8 p16[2]; f32 a18, a1c; u8 c[4]; f32 a24; };
struct L6C { WF w; void* a40; Eff e; };
static inline void l6cInit(L6C* o, s16 x0, s16 y0, s16 x1, s16 y1, s16 ix1, s16 iy1, s16 a26, int fl) {
    wfInit(&o->w, x0, y0, x1, y1, ix1, iy1, a26, fl);
    o->w.vt = lbl_8038F588;
    Eff* m = &o->e;
    m->vt = lbl_8038C294;
    m->a4 = 0;
    m->a8 = 2;
    m->ac = 1;
    m->ad = 1;
    m->a14 = 0;
    m->a18 = 1.0f;
    m->a1c = 1.0f;
    m->c[0] = 0x80; m->c[1] = 0x80; m->c[2] = 0x80; m->c[3] = 0xff;
    m->a24 = 0.0f;
    ((VO0N*)m)->v0C();
    m->vt = lbl_8038C260;
    ((VO0N*)m)->v0C();
    ((Lst*)o)->v2C();
}
#endif

#pragma auto_inline off
extern "C" {
int fn_8002460C(void);
void fn_801EA538(void*, void*);
void fn_801E5734(void*, void*);
extern u8 lbl_8038CDE8[], lbl_8038CA50[], lbl_8038CA18[], lbl_8038CEA8[];
extern char lbl_8036F03C[];
}
class VA { public: virtual int v08(); virtual int v0C(); virtual int v10(); virtual int v14(); virtual int v18(); virtual int v1C(); virtual int v20(); virtual int v24(); virtual int v28(); virtual int v2C(); virtual int v30(void*); virtual int v34(void*); };
struct L7C { WF w; int a40; LN l44; u8 a4c, a4d, a4e; u8 p4f[5]; s16 a54, a56, a58; u8 p5a[2]; int a5c, a60; u8 p64[4]; u8 a68; u8 p69[0xb]; int a74; u8 p78[4]; };
struct L50a { WF w; const char* a40; s16 a44; u8 a46; u8 p47[9]; };
struct L50b { WF w; int a40; u8 p44[8]; int a4c; };
struct Units { u8* h0; u8 p[0x38]; u8* h3c; };
struct Sc { u8 p[0x40]; L84* x40; L50b* x44; L50a* x48; L7C* x4c; };

static inline void gInitB(G40* g, s16 x0, s16 y0, s16 x1, s16 y1, s16 ix1, s16 iy1, s16 a26, int fl) {
    wfInit(&g->w, x0, y0, x1, y1, ix1, iy1, a26, fl);
    g->w.vt = lbl_8038CAF0;
    g->a40 = 0;
    {LN* l = &g->l44; l->next = l; l->prev = l;}
}
static inline void lnInitB(L84* o) { LN* l = &o->l74; l->next = l; l->prev = l; }
static inline void l74Init(L84* o) { lnInitB(o); }
static inline void l84InitB(L84* o, s16 x0, s16 y0, s16 x1, s16 y1, s16 ix1, s16 iy1, s16 a26, int fl) {
    gInitB((G40*)o, x0, y0, x1, y1, ix1, iy1, a26, fl);
    o->w.vt = lbl_8038CD00;
    o->a4c = 0;
    o->a50 = 1;
    o->a51 = 0;
    o->a52 = 0;
    o->a56 = -0x8000;
    o->a58 = -0x8000;
    o->a5a = 0;
    o->a5c = 3;
    o->a5e = 0x1e;
    o->a60 = 0.0f;
    o->a64 = 0;
    o->a70 = 0; lnInitB(o); o->a7c = 0;
    ((Lst*)o)->v2C();
}
static inline L84* newL() {
    L84* o = (L84*)fn_80079150(0x84);
    if (o != NULL__rd_fn_801F19A0) l84InitB(o, 0, 0x1c, 0x260, 0xe4, 0x260, 0xc8, 0x226, 0x10);
    return o;
}
static inline L7C* newN() {
    L7C* o = (L7C*)fn_80079150(0x7c);
    if (o != NULL__rd_fn_801F19A0) {
        gInit((G40*)o, 0x20, 0xc0, 0x12a, 0x19c, 0x10a, 0xdc, 500, 0x10);
        o->w.vt = lbl_8038CDE8;
        o->a4c = 1; o->a4d = 0; o->a4e = 1;
        o->a54 = -0x8000; o->a56 = -0x8000; o->a58 = 0x1c;
        o->a5c = 0; o->a60 = 0; o->a68 = 0; o->a74 = 0;
        ((VA*)o)->v2C();
    }
    return o;
}
static inline L50a* newC() {
    L50a* o = (L50a*)fn_80079150(0x50);
    if (o != NULL__rd_fn_801F19A0) {
        wfInit(&o->w, 0x10, 0x13, 0x250, 0x3b, 0x240, 0x28, 0x1fe, 0x10);
        o->w.vt = lbl_8038CA50;
        o->a40 = 0;
        o->a44 = 0x20;
        o->a46 = 0;
        ((VA*)o)->v2C();
        o->w.vt = lbl_8038CA18;
        ((VA*)o)->v2C();
    }
    return o;
}
static inline L50b* newD() {
    L50b* o = (L50b*)fn_80079150(0x50);
    if (o != NULL__rd_fn_801F19A0) {
        wfInit(&o->w, 0x12a, 0x124, 0x252, 0x194, 0x128, 0x70, 500, 0x10);
        o->w.vt = lbl_8038CEA8;
        o->a40 = 0;
        o->a4c = 0;
        ((VA*)o)->v2C();
    }
    return o;
}
static inline void addAll(VA* l, u8* n) { while (n != NULL__rd_fn_801F19A0) { l->v30(n); n = *(u8**)(n + 0xe8); } }
extern "C" {
extern "C" void fn_801F19A0(Sc* o);
}

}
namespace unit_panel_26730 {
using namespace rd_fn_801F19A0;
struct List { G40 base; int field4c; void *context; u8 enabled, field55; s16 field56, field58, field5a, field5c, field5e, field60, field62; float field64; s16 field68; u8 pad[10]; int field74; LN link; void (*callback)(); void *arg; };
struct Detail { WF w; void *value; };
struct Screen { u8 pad[0x54]; List *list; Detail *detail; };
struct Unit { u8 pad[0x1f]; u8 active; };
struct Filter { int (Unit::*test)(void*); void *context; };
extern "C" {
extern u8 lbl_8038FEB4[], lbl_8038FB60[];
extern void *lbl_803CA870[];
extern Filter lbl_803900D8;
extern int lbl_804CB7A8;
void fn_80226BF0();
WF *fn_801E5640(void*, int, int);
void fn_801E495C(void*,void*,void*,int);
Unit *fn_8010B22C(int);
void fn_802236D8(void*);
void *fn_80223998(void*);
void *fn_8011A158(void*);
}
}
namespace rd_fn_80226410 {
#ifndef RI_WF_H__rd_fn_80226410
#ifndef RI_801DD7D4_TYPES_H__rd_fn_80226410
typedef unsigned int u32;
typedef signed int s32;
#define TRUE__rd_fn_80226410 1
#define FALSE__rd_fn_80226410 0
extern "C" volatile u32 lbl_804CB700;
static inline BOOL inputBlocked(void) {
    u32 f1 = lbl_804CB700;
    u32 f2 = lbl_804CB700;
    BOOL b = FALSE__rd_fn_80226410;
    if ((f1 & 0x10) && !(f2 & 0x20)) {
        b = TRUE__rd_fn_80226410;
    }
    return b;
}
#endif
#ifndef RI_VOBJ_H__rd_fn_80226410
class VO4 {
public:
    u32 x0;
    virtual int v08();
    virtual int v0C();
    virtual int v10();
    virtual int v14();
    virtual int v18();
    virtual int v1C();
    virtual int v20();
    virtual int v24();
    virtual int v28();
    virtual int v2C();
    virtual int v30();
    virtual int v34();
    virtual int v38();
    virtual int v3C();
    virtual int v40();
    virtual int v44();
    virtual int v48();
    virtual int v4C();
    virtual int v50();
    virtual int v54();
    virtual int v58();
    virtual int v5C();
    virtual int v60();
    virtual int v64();
    virtual int v68();
    virtual int v6C();
    virtual f32 v70();
    virtual int v74();
    virtual int v78();
    virtual int v7C();
    virtual int v80();
    virtual int v84();
    virtual int v88();
    virtual int v8C();
    virtual int v90(int);
    virtual int v94();
    virtual int v98();
    virtual int v9C();
    virtual int vA0(void*);
    virtual int vA4();
    virtual int vA8();
    virtual int vAC();
    virtual int vB0();
    virtual int vB4();
    virtual int vB8();
    virtual int vBC();
    virtual int vC0();
    virtual int vC4();
    virtual int vC8();
    virtual int vCC();
    virtual int vD0();
    virtual int vD4();
    virtual int vD8();
    virtual int vDC();
    virtual int vE0();
    virtual int vE4();
    virtual int vE8();
    virtual int vEC();
    virtual int vF0();
    virtual int vF4();
    virtual int vF8();
    virtual int vFC();
    virtual int v100();
    virtual int v104();
    virtual int v108();
    virtual int v10C();
    virtual int v110();
    virtual int v114();
    virtual int v118();
    virtual int v11C();
    virtual int v120();
    virtual int v124();
    virtual int v128();
    virtual int v12C();
    virtual int v130();
    virtual int v134();
    virtual int v138();
    virtual int v13C();
    virtual int v140();
    virtual int v144();
    virtual int v148();
    virtual int v14C();
    virtual int v150();
    virtual int v154();
    virtual int v158();
    virtual int v15C();
    virtual int v160();
    virtual int v164();
    virtual int v168();
    virtual int v16C();
    virtual int v170();
    virtual int v174();
    virtual int v178();
    virtual int v17C();
    virtual int v180();
    virtual int v184();
    virtual int v188();
    virtual int v18C();
    virtual int v190();
    virtual int v194();
    virtual int v198();
    virtual int v19C();
    virtual int v1A0();
    virtual int v1A4();
    virtual int v1A8();
    virtual int v1AC();
    virtual int v1B0();
    virtual int v1B4();
    virtual int v1B8();
    virtual int v1BC();
    virtual int v1C0();
    virtual int v1C4();
    virtual int v1C8();
    virtual int v1CC();
    virtual int v1D0();
    virtual int v1D4();
    virtual int v1D8();
    virtual int v1DC();
    virtual int v1E0();
    virtual int v1E4();
    virtual int v1E8();
    virtual int v1EC();
    virtual int v1F0();
    virtual int v1F4();
    virtual int v1F8();
    virtual int v1FC();
};
class VO0 {
public:
    virtual int v08();
    virtual int v0C();
    virtual int v10();
    virtual f32 v14();
    virtual int v18();
    virtual int v1C();
    virtual int v20();
    virtual int v24();
    virtual int v28();
    virtual int v2C();
    virtual int v30();
    virtual int v34(int);
    virtual int v38();
    virtual int v3C();
    virtual int v40();
    virtual int v44();
    virtual int v48(int);
    virtual int v4C(int);
    virtual int v50();
    virtual int v54();
    virtual int v58(int);
    virtual int v5C();
    virtual int v60(int);
    virtual int v64();
    virtual int v68(int);
    virtual int v6C();
    virtual int v70(int);
    virtual int v74(void*);
    virtual int v78();
    virtual int v7C();
};
class VO0N {
public:
    virtual int v08();
    virtual int v0C();
    virtual int v10();
    virtual int v14();
    virtual int v18();
    virtual int v1C();
    virtual int v20();
    virtual int v24();
    virtual int v28();
    virtual int v2C();
    virtual int v30();
    virtual int v34();
    virtual int v38();
    virtual int v3C();
    virtual int v40();
    virtual int v44();
    virtual int v48();
    virtual int v4C();
    virtual int v50();
    virtual int v54();
    virtual int v58();
    virtual int v5C();
    virtual int v60();
    virtual int v64();
    virtual int v68();
    virtual int v6C();
    virtual int v70();
    virtual int v74();
    virtual int v78();
    virtual int v7C();
};
#endif
extern "C" void* fn_80079150(u32);
extern "C" void fn_801E5448(void*, void*);
extern "C" void* fn_801E7A28(void*);
extern "C" void fn_801E459C(void*, void*, void*, int);
extern "C" void fn_801E2F40(void*, void*);
extern "C" u8 lbl_8038CB1C[], lbl_8038CAF0[], lbl_8038CD00[], lbl_8038F588[], lbl_8038C294[], lbl_8038C260[];
extern "C" u8 lbl_8038C9C8[], lbl_8038F4F8[], lbl_8038F740[], lbl_8038F4C0[], lbl_8038F548[], lbl_8038CC9C[];
extern "C" u8 lbl_8038FA04[], lbl_8038CAC0[];
extern "C" void** lbl_804CB814;
struct WF {
    void* vt; int rc; s16 id; s16 x0, y0, x1, y1; s16 ix0, iy0, ix1, iy1;
    s16 a1a, a1c, tx, ty; u8 c[4]; s16 a26, a28; f32 sx, sy, sz; u32 flags; void* a3c;
};
static inline void wfInit(WF* w, s16 x0, s16 y0, s16 x1, s16 y1, s16 ix1, s16 iy1, s16 a26, int fl) {
    w->rc = 0;
    w->vt = lbl_8038CB1C;
    w->id = -1;
    w->x0 = x0; w->y0 = y0; w->x1 = x1; w->y1 = y1;
    w->ix0 = 0; w->iy0 = 0; w->ix1 = ix1; w->iy1 = iy1;
    w->a1a = 0; w->a1c = 0; w->tx = 0; w->ty = 0;
    w->c[0] = 0xff; w->c[1] = 0xff; w->c[2] = 0xff; w->c[3] = 0xff;
    w->a26 = a26; w->a28 = 0;
    w->sx = 1.0f; w->sy = 1.0f; w->sz = 1.0f;
    w->flags = fl; w->a3c = 0;
}
struct LN { void* prev; void* next; };
struct G40 { WF w; int a40; LN l44; };
static inline void lnInit(LN* l) { l->next = l; l->prev = l; }
static inline void gInit(G40* g, s16 x0, s16 y0, s16 x1, s16 y1, s16 ix1, s16 iy1, s16 a26, int fl) {
    wfInit(&g->w, x0, y0, x1, y1, ix1, iy1, a26, fl);
    g->w.vt = lbl_8038CAF0;
    g->a40 = 0;
    lnInit(&g->l44);
}
class Lst { public: virtual int v08(); virtual int v0C(); virtual int v10(); virtual int v14(); virtual int v18(); virtual int v1C();
 virtual int v20(); virtual int v24(); virtual int v28(); virtual int v2C(); virtual int v30(void*); virtual int v34(); virtual int v38(void*); };
struct L84 { WF w; int a40; LN l44; int a4c; u8 a50, a51; s16 a52; u8 p54[2]; s16 a56, a58, a5a, a5c, a5e; f32 a60; s16 a64; u8 p66[0xa]; int a70; LN l74; void* a7c; int a80; void* a84; };
static inline void l84Init(L84* o, s16 x0, s16 y0, s16 x1, s16 y1, s16 ix1, s16 iy1, s16 a26, int fl) {
    gInit((G40*)o, x0, y0, x1, y1, ix1, iy1, a26, fl);
    o->w.vt = lbl_8038CD00;
    o->a4c = 0;
    o->a50 = 1;
    o->a51 = 0;
    o->a52 = 0;
    o->a56 = -0x8000;
    o->a58 = -0x8000;
    o->a5a = 0;
    o->a5c = 3;
    o->a5e = 0x1e;
    o->a60 = 0.0f;
    o->a64 = 0;
    o->a70 = 0;
    {LN* l = &o->l74; l->next = l; l->prev = l;}
    o->a7c = 0;
    ((Lst*)o)->v2C();
}
struct Eff { void* vt; int a4; int a8; u8 ac, ad; u8 pe[6]; s16 a14; u8 p16[2]; f32 a18, a1c; u8 c[4]; f32 a24; };
struct L6C { WF w; void* a40; Eff e; };
static inline void l6cInit(L6C* o, s16 x0, s16 y0, s16 x1, s16 y1, s16 ix1, s16 iy1, s16 a26, int fl) {
    wfInit(&o->w, x0, y0, x1, y1, ix1, iy1, a26, fl);
    o->w.vt = lbl_8038F588;
    Eff* m = &o->e;
    m->vt = lbl_8038C294;
    m->a4 = 0;
    m->a8 = 2;
    m->ac = 1;
    m->ad = 1;
    m->a14 = 0;
    m->a18 = 1.0f;
    m->a1c = 1.0f;
    m->c[0] = 0x80; m->c[1] = 0x80; m->c[2] = 0x80; m->c[3] = 0xff;
    m->a24 = 0.0f;
    ((VO0N*)m)->v0C();
    m->vt = lbl_8038C260;
    ((VO0N*)m)->v0C();
    ((Lst*)o)->v2C();
}
#endif
extern "C" void* fn_801E5640(void*, int, int);
extern "C" void fn_801E5734(void*, void*);

extern "C" void fn_802267D8(unit_panel_26730::Screen *screen) {
    using namespace unit_panel_26730;
    Unit *unit;
    Detail *detail;
    List *list;
    rd_fn_801F19A0::WF *previous = unit_panel_26730::fn_801E5640(screen, 0x81, 0);
    if (previous && previous->y0 != -36) {
        s16 position[2];
        position[0] = previous->x0; position[1] = -36;
        unit_panel_26730::fn_801E495C(screen, previous, position, 0);
    }
    List *p = (List*)fn_80079150(sizeof(List));
    if (p) {
        rd_fn_801F19A0::gInitB(&p->base, 401,72,665,264,264,192,480,16);
        p->base.w.vt = lbl_8038FEB4;
        p->field4c = 0; p->context = 0;
        p->enabled = 1; p->field55 = 0; p->field56 = 0;
        p->field5a = -32768; p->field5c = -32768; p->field5e = 0;
        p->field60 = 1; p->field62 = 33; p->field64 = 0.0f;
        p->field68 = 0; p->field74 = 0;
        rd_fn_801F19A0::LN *link = &p->link;
        link->next = link; link->prev = link; p->callback = 0;
        ((rd_fn_801F19A0::Lst*)p)->v2C();
    }
    screen->list = p;
    if (p) p->base.w.rc++;
    screen->list->base.w.id = 0x85;
    screen->list->base.w.a28 = 8;
    List *configured;
    void *context = *(void **)::lbl_803CA870;
    configured = screen->list;
    configured->callback = unit_panel_26730::fn_80226BF0; configured->arg = context;
    screen->list->enabled = 0;
    screen->list->context = *(void **)::lbl_803CA870;
    Filter selection;
    Filter filter = { lbl_803900D8.test, *(void **)::lbl_803CA870 };
    list = screen->list;
    selection = filter;
    for (int i = 0; i < unit_panel_26730::lbl_804CB7A8; ++i) {
        unit = unit_panel_26730::fn_8010B22C(i);
        if (unit->active) {
            Filter f = selection;
            if ((unit->*f.test)(f.context)) ((rd_fn_801F19A0::Lst*)list)->v30(unit);
        }
    }
    unit_panel_26730::fn_802236D8(screen->list);
    fn_801E5448(screen, screen->list);
    detail = (Detail*)fn_80079150(sizeof(Detail));
    if (detail) {
        rd_fn_801F19A0::wfInit(&detail->w,408,316,654,412,246,96,480,16);
        detail->w.vt = lbl_8038FB60; detail->value = 0;
        ((rd_fn_801F19A0::Lst*)detail)->v2C();
    }
    screen->detail = detail;
    if (detail) detail->w.rc++;
    screen->detail->w.id = 0x88; screen->detail->w.a28 = 8;
    void *value = unit_panel_26730::fn_80223998(screen->list) ? unit_panel_26730::fn_8011A158(unit_panel_26730::fn_80223998(screen->list)) : 0;
    screen->detail->value = value;
    fn_801E5448(screen, screen->detail);
}
}
