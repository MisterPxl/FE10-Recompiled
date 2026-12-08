/* fn_8022A8A0: matched in our reconstruction of revision 0 (unit text_801DD72C), absent from the public
 * project. Extracted by tools/public_base/public_base_export.py with the declarations it needs; checked with
 * tools/check_func.py against both revisions. */
void fn_800CB3A8(int, int, int, int, int, const char *, float, float, ...);
typedef struct LKey { char pad[0x1c]; unsigned char key; } LKey;
typedef struct LNode { struct LNode *prev; struct LNode *next; LKey *data; } LNode;
int fn_800CB0FC(int, float);
void fn_8007E154(void);
void fn_8007E164(void);
void fn_8007E720(float);
void fn_8007E7B4(void);
#pragma cplusplus on
struct FE10Static801DFE84 {
    virtual void v08(); virtual void v0C(); virtual void v10(); virtual void v14();
    virtual void v18(); virtual void v1C(); virtual void v20(); virtual void v24();
    virtual void v28(); virtual void v2C(); virtual void v30(); virtual void v34();
    virtual void v38(); virtual void v3C(); virtual void v40(); virtual void v44();
    virtual void v48(); virtual void v4C(); virtual void v50(); virtual void v54();
    virtual void v58(int);
};
void fn_80079210(void *);
struct FE10Grid8022A7F8 {
    virtual void v08(); virtual void v0c(); virtual void v10(); virtual void v14();
    virtual void v18(void *); virtual void v1c(); virtual void v20(); virtual void v24();
    virtual void v28(); virtual void v2c(); virtual int cellWidth(); virtual int cellHeight();
    virtual int firstRow(); virtual int visibleRows(); virtual int columns(); virtual int lastRow();
    virtual void v48(); virtual void v4c(); virtual void v50(void *);
    unsigned char pad04[0xe];
    short left, top, right, bottom;
    unsigned char pad1a[0x1e];
    unsigned int flags;
    char *context;
    void *layout;
    unsigned char pad44[8];
    short cursorX, cursorY;
    unsigned char pad50[4];
    short clip[4];
    float scroll;
    float scrollOffset() const { return scroll; }
    static short labelPosition(short origin, float adjustment) { return (short)(origin + adjustment); }
    static short direction(short offset) { return offset < 0 ? -1 : offset > 0; }
    bool isActive() const { return *(int *)(context + 0x70) == 1; }
};
#pragma cplusplus off
void fn_8007E74C(void *, void *);
int fn_800CA3DC(const char *, int, float);
#pragma cplusplus on
#pragma cplusplus off
extern unsigned int lbl_804CB700;
extern float lbl_804CFD48, lbl_804CFD4C;
typedef struct Rect4E205C { short a, b, c, d; } Rect4E205C;
void fn_801E2104(void *, Rect4E205C *);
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
extern char __files[];
void *fn_80079150(unsigned int);
int fn_80290B48(void *, const char *, ...);
void fn_80291BD0(void);
extern const char lbl_80389464[26];
void fn_8007E174(int, int);
extern void *fn_801E2204(void *, unsigned short *, unsigned short *);
extern void fn_80079210(void *);
void fn_80079210(void *ptr);
void fn_801E2104(void *unused, Rect4E205C *src);
void *fn_801E2204(void *self, unsigned short *out, unsigned short *pos);
extern void fn_8007E154(void);
extern void fn_8007E164(void);
extern void *fn_80079150(unsigned int);
void fn_80079210(void*);
void fn_801D820C(int x, int y, int icon, int selected, int marked, int size);
void fn_801D855C(short, short, short, int);
extern void fn_80079210(void*);
#pragma cplusplus reset
#pragma cplusplus on
extern "C" void fn_80211B98(FE10Static801DFE84 *self, unsigned char *item);
#pragma cplusplus reset
#pragma cplusplus on
extern "C" void fn_80211EB4(FE10Static801DFE84 *self, unsigned char *item);
extern "C" void fn_800CB3A8(int, int, int, int, int, const char *, float, float, ...);
#pragma cplusplus reset
#pragma cplusplus reset
#pragma push
#pragma cplusplus on
#pragma cplusplus reset
const unsigned char *fn_8022B6DC(void *, int, int);
const unsigned char *fn_8022B6DC(void *mode, int column, int row);
extern int fn_800CABA0(void *, int, float);
#pragma cplusplus on
namespace rd_fn_802114BC {
#ifndef RI_801DD7D4_TYPES_H__rd_fn_802114BC
#define RI_801DD7D4_TYPES_H__rd_fn_802114BC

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
#define TRUE__rd_fn_802114BC 1
#define FALSE__rd_fn_802114BC 0

#ifndef NULL__rd_fn_802114BC
#define NULL__rd_fn_802114BC 0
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
    BOOL b = FALSE__rd_fn_802114BC;
    if ((f1 & 0x10) && !(f2 & 0x20)) {
        b = TRUE__rd_fn_802114BC;
    }
    return b;
}

#endif

#ifndef RI_VOBJ_H__rd_fn_802114BC
#define RI_VOBJ_H__rd_fn_802114BC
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

#ifndef RI_RLIST_H__rd_fn_802114BC
#define RI_RLIST_H__rd_fn_802114BC
/* Reference counted UI node and the std::list-style container that holds them.
   The list keeps a size word followed by a sentinel (prev, next). */
#ifdef __cplusplus
extern "C" {
#endif
void fn_80079210(void*);
void* fn_80079150(int);
extern char lbl_80389464[];
extern char __files[];
int fn_80290B48(void*, const char*, ...);
void fn_80291BD0(void);
#ifdef __cplusplus
}
#endif

class RObj {
public:
    virtual void destroy(int);
    virtual int contains(RObj*, int);
    virtual RObj* find(int, int);
    int rc;
};
typedef struct LNode {
    struct LNode* prev;
    struct LNode* next;
    RObj* val;
} LNode;
typedef struct RList {
    int size;
    LNode* prev;
    LNode* next;
} RList;
typedef struct NodeHolder {
    RList* list;
    LNode* node;
} NodeHolder;

static inline void rRelease(RObj* o) {
    if (o != NULL__rd_fn_802114BC) {
        if (--o->rc == 0) {
            if (o != NULL__rd_fn_802114BC) {
                o->destroy(1);
            }
        }
    }
}

static inline void listPopBack(RList* l) {
    LNode* n = l->prev;
    n->prev->next = n->next;
    n->next->prev = n->prev;
    fn_80079210(n);
    l->size--;
}

static inline void listClear(RList* l) {
    while (l->size != 0) {
        rRelease(l->prev->val);
        listPopBack(l);
    }
}

static inline void listFreeAll(RList* l) {
    if (l != NULL__rd_fn_802114BC) {
        if (l != NULL__rd_fn_802114BC) {
            if (l != NULL__rd_fn_802114BC) {
                LNode* p = l->next;
                LNode* e = (LNode*)&l->prev;
                if (p != e) {
                    LNode* last = e->prev;
                    p->prev->next = last->next;
                    last->next->prev = p->prev;
                    while (p != e) {
                        LNode* t = p;
                        p = p->next;
                        fn_80079210(t);
                        l->size--;
                    }
                }
            }
        }
    }
}

static inline LNode* listFind(RList* l, RObj* c) {
    LNode* n = l->next;
    LNode* e = (LNode*)&l->prev;
    while (n != e && n->val != c) {
        n = n->next;
    }
    return n;
}

class NodeGuard {
public:
    RList* list;
    LNode* node;
    NodeGuard(RList* l, LNode* n) {
        list = l;
        node = n;
    }
    ~NodeGuard() {
        if (node != NULL__rd_fn_802114BC) {
            fn_80079210(node);
        }
    }
};

static inline LNode* nodeAlloc(void) {
    LNode* n = (LNode*)fn_80079150(0xc);
    if (n == NULL__rd_fn_802114BC) {
        fn_80290B48(__files + 0xa0, lbl_80389464);
        fn_80291BD0();
    }
    return n;
}

static inline void listInsertN(RList* l, LNode* e, LNode* n, RObj* c) {
    NodeGuard h((RList*)&l->prev, n);
    RObj** vp = &n->val;
    if (vp != NULL__rd_fn_802114BC) {
        *vp = c;
    }
    h.node = NULL__rd_fn_802114BC;
    e->prev->next = n;
    n->prev = e->prev;
    e->prev = n;
    n->next = e;
    l->size++;
}

static inline void listInsert(RList* l, LNode* e, RObj* c) {
    LNode* n = nodeAlloc();
    listInsertN(l, e, n, c);
}
static inline void listPushBack(RList* l, RObj* c) {
    listInsert(l, (LNode*)&l->prev, c);
}
#endif

#pragma auto_inline off
extern "C" {
void fn_8007E154(void);
void fn_8007E164(void);
#if TARGET_PC
FE10_PROTO void fn_8007E174(p32arg, u16);
#else
void fn_8007E174(int, u16);
#endif
void fn_8007E720(f32);
int fn_800CA3DC(const char*, int, f32);
int fn_800CB0FC(int, f32);
void fn_800CB3A8(s16, s16, int, int, int, const char*, f32, f32, ...);
const char* fn_800D0864(const char*);
void fn_801D820C(s16, s16, int, int, int, int);
void fn_801D855C(s16, s16, s16, int);
extern char lbl_8038F4B0[];
extern char lbl_804CAA18[4];
extern char lbl_804CAA20[7];
extern char lbl_804CAA28[7];
extern char lbl_804CAA30[4];
extern char lbl_804CAA34[7];
extern char lbl_804CAA3C[7];
extern char lbl_804CAA44[7];
extern char lbl_804CAA4C[7];
extern char lbl_804CAA54[7];
extern char lbl_804CAA5C[7];
typedef struct KB { u8 pad[0x2d]; u8 x2d; u8 x2e; u8 pad2f[5]; RList l; } KB;
class Wd {
public:
    virtual int v08(); virtual int v0C(); virtual int v10(); virtual int v14(); virtual int v18(KB*);
    u8 p4[6];
    s16 xa, xc, xe, x10, x12, x14, x16, x18;
    u8 p1a[0x38 - 0x1a];
    u32 x38;
    void* x3c;
    int x40;
};
static inline int kind3(int i) {
    switch (i) {
    case 0: return 0x16;
    case 1: return 0x17;
    case 2: return 0x18;
    default: return 0xb;
    }
}
static inline int kind6(int i) {
    switch (i) {
    case 0: return 0xb;
    case 1: return 0xc;
    case 2: return 0xd;
    case 3: return 0xe;
    case 4: return 0xf;
    case 5: return 0x10;
    default: return 0xb;
    }
}
#define TAB_LOOP__rd_fn_802114BC(n, kind)     for (i = 0; i < n; i++) {         fn_8007E154();         fn_8007E720(0.01f);         fn_8007E164();         {             int k = kind(i);             int sel = 0;             BOOL ok = 0;             if (a->x2d == 0 && a->x2e == 0 && o->x3c != NULL__rd_fn_802114BC) ok = 1;             if (ok) {                 void* c = o->x3c;                 if ((a->l.size != 0 ? (void*)a->l.prev->val : NULL__rd_fn_802114BC) == c) sel = 1;             }             fn_801D820C(x, y, k, i == o->x40, sel, 0x10);         }         x += st;     }
#define TAB_TITLE__rd_fn_802114BC     {         int t;         w = (int)((s16)(o->xe - o->xa) - x);         t = (s16)(o->x18 - o->x14);         t = (t - fn_800CB0FC(-1, 1.0f)) >> 1;         fn_8007E154();         fn_8007E174(0, o->x38 | 3);         fn_8007E164();         TITLE_SWITCH__rd_fn_802114BC         {             int d = ((s16)w - fn_800CA3DC(s, -1, 0.8f)) >> 1;             fn_800CB3A8((int)(x + d), y + t - 1.0f, 1, 1, 0, s, 0.8f, 0.0f);         }         fn_801D855C(x, y, w, 0x10);     }
void fn_802114BC(Wd* o, KB* a);
void fn_802117F8(Wd* o, KB* a);
void fn_80211B98(Wd* o, KB* a);
void fn_80211EB4(Wd* o, KB* a);
}

}
namespace rd_fn_80226BF0 {
#ifndef RI_801DD7D4_TYPES_H__rd_fn_80226BF0
typedef unsigned int u32;
typedef signed int s32;
#define TRUE__rd_fn_80226BF0 1
#define FALSE__rd_fn_80226BF0 0
extern "C" volatile u32 lbl_804CB700;
static inline BOOL inputBlocked(void) {
    u32 f1 = lbl_804CB700;
    u32 f2 = lbl_804CB700;
    BOOL b = FALSE__rd_fn_80226BF0;
    if ((f1 & 0x10) && !(f2 & 0x20)) {
        b = TRUE__rd_fn_80226BF0;
    }
    return b;
}
#endif
#ifndef RI_VOBJ_H__rd_fn_80226BF0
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
extern "C" void fn_80079210(void*);
extern "C" void* fn_800D0864(const char*);
extern "C" void* fn_801E2204(void*, void*, void*);
extern "C" const char* fn_8022B6DC(int k, int x, int y);
extern "C" const float lbl_804CFD48, lbl_804CFD4C, lbl_804CFD50, lbl_804CFD54, lbl_804CFD58, lbl_804CFD68, lbl_804CFD6C;
extern "C" int fn_800CABA0(void *, int, float);

extern "C" void fn_8022A8A0(FE10Grid8022A7F8 *w, void *arg) {
    int selected, center, scroll;
    bool active;
    short row;
    short end;
    short y;
    short col;
    const char *label;
    w->v50(arg);
    w->v18(arg);
    short height = w->bottom - w->top;
    short width = w->right - w->left;
    w->clip[0] = 0;
    w->clip[1] = 0;
    w->clip[2] = width;
    w->clip[3] = height;
    fn_801E2204(w, (unsigned short *)w->clip, (unsigned short *)w->clip);
    fn_801E2204(w, (unsigned short *)w->clip+2, (unsigned short *)w->clip+2);
    fn_8007E154();
    fn_8007E74C((void *)fn_801E2104, w->clip);
    fn_8007E174(0, (unsigned short)(w->flags | 3));
    fn_8007E164();
    short cellHeight = w->cellHeight();
    center = (cellHeight - fn_800CB0FC(-1, lbl_804CFD48)) >> 1;
    scroll = (int)w->scrollOffset();
    if (w->scroll < lbl_804CFD4C) {
        float value = __fmadds((short)w->cellHeight(), lbl_804CFD50, w->scroll);
        w->scroll = value;
        if (value >= lbl_804CFD54) w->scroll = lbl_804CFD4C;
    } else if (w->scroll > lbl_804CFD4C) {
        float value = __fnmsubs((short)w->cellHeight(), lbl_804CFD50, w->scroll);
        w->scroll = value;
        if (value <= lbl_804CFD58) w->scroll = lbl_804CFD4C;
    }
    int direction = w->direction((short)scroll);
    active = w->isActive();
    row = direction > 0 ? -1 : 0;
    end = (short)( direction < 0 ? (short)w->visibleRows() + 1 : (short)w->visibleRows());
    for (; (short)row < end; ++row) {
        if (row + (short)w->firstRow() < 0) continue;
        int absoluteRow = row + (short)w->firstRow();
        if ((short)w->lastRow() < absoluteRow) continue;
        y = center + row * w->cellHeight() + scroll;
        for (col = 0; (short)col < (short)w->columns(); ++col) {
            selected = 0;
            if (active && (short)col == w->cursorX && row + (short)w->firstRow() == w->cursorY) selected = 1;
            float scale = selected ? lbl_804CFD68 : lbl_804CFD48;
            void *layout = w->layout;
            label = (const char *)::fn_8022B6DC(layout, (short)col, (short)(row + w->firstRow()));
            if (*label == 9) continue;
            int cellWidth = (short)w->cellWidth();
            int offset = (cellWidth - fn_800CABA0((void *)label, -1, lbl_804CFD48)) >> 1;
            short x = offset + col * w->cellWidth();
            float dx = lbl_804CFD4C, dy = lbl_804CFD4C;
            if (selected) {
                int normal = fn_800CA3DC(label, -1, lbl_804CFD48);
                dx = lbl_804CFD6C * (normal - fn_800CA3DC(label, -1, scale));
                normal = fn_800CB0FC(-1, lbl_804CFD48);
                dy = lbl_804CFD6C * (normal - fn_800CB0FC(-1, scale));
            }
            rd_fn_802114BC::fn_800CB3A8(x + dx, y + dy, 1, 0, 0, label, scale, lbl_804CFD4C);
        }
    }
    fn_8007E154();
    fn_8007E7B4();
    fn_8007E164();
}
}
