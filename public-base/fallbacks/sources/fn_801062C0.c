typedef struct FE10Record105E70 {
 unsigned int unk0, unk4, unk8, unkc;
 unsigned short unk10;
 unsigned char entries[30];
 unsigned char pad30[4];
 unsigned int unk34, unk38, unk3c, unk40;
 unsigned char unk44, unk45, unk46, unk47, unk48, unk49, unk4a, unk4b;
} FE10Record105E70;
extern const unsigned char lbl_80367E9C[140];
static inline int fn_80105B7C_valid(unsigned char *p);
static inline int fn_80105B7C_valid(unsigned char *p)
{
    if (*(unsigned int *)(p + 0x40) != 0x4645384a) return 0;
    return *(unsigned int *)(p + 0x44) == 0x20050201;
}
int fn_80105E98(void);
void fn_80105EB0(FE10Record105E70 *dst, const FE10Record105E70 *src);
void *memset(void *, int, unsigned long);
void fn_80079E70(int);
int fn_80079E84(void *);
void *fn_80078CCC(int, const void *, int);
void fn_80078E24(void *);
void fn_800799AC(void);
unsigned int fn_80079A6C(void *, void *, int);
void fn_802F56CC(int, unsigned long long *);
long long OSGetTime(void);
unsigned int fn_80331194(void);
extern FE10Record105E70 lbl_803EC180;
static inline int fn_80106280_verify(unsigned char *h)
{
    void *work;
    unsigned int sum;
    if (*(unsigned int *)(h + 0x50) == 0x12345678) return 1;
    if (h[0x60] == 1) return 1;
    work = fn_80078CCC(0x400, lbl_80367E9C, 0);
    fn_800799AC();
    sum = fn_80079A6C(work, h + 0x70, *(unsigned int *)(h + 0x4c) - 0x70);
    fn_80078E24(work);
    return *(unsigned int *)(h + 0x50) == sum;
}
static inline unsigned int fn_80106280_size(unsigned char *h)
{
    unsigned int n = *(unsigned int *)(h + 0x48);
    return n > 0x100000 ? 0 : n;
}
static inline int fn_80106280_sysvalid(unsigned char *h)
{
    if (*(unsigned int *)(h + 0x70) != 0x53595346) return 0;
    return *(unsigned int *)(h + 0x74) == 0x20050201;
}
#pragma push
#pragma use_lmw_stmw on

void fn_801062C0(void *object, int check)
{
    signed char pick[5];
    unsigned char count[6];
    unsigned char *sys[2];
    unsigned long long t;
    unsigned int size[5];
    unsigned char *old;
    unsigned char *cur;
    unsigned char *base;
    unsigned char *best;
    unsigned int bestSize;
    int off, i;

    if (!fn_80079E84(*(void **)object)) {
        fn_80079E70(-4);
        return;
    }
    for (i = 0; i < 5; i++) {
        pick[i] = -1;
        size[i] = 0;
    }
    for (i = 0, off = 0x2000; i < 6; i++, off += 0x4000) {
        unsigned char *h = *(unsigned char **)object + off;
        if (fn_80105B7C_valid(h) && !fn_80106280_verify(h)) {
            *(unsigned int *)(h + 0x40) = 0;
            fn_80079E70(-0x42);
        } else {
            int slot = h[0x62];
            if (size[slot] < fn_80106280_size(h)) {
                pick[slot] = i;
                size[slot] = fn_80106280_size(h);
            }
        }
    }
    for (i = 0; i < 6; i++) count[i] = 0;
    for (i = 0; i < 5; i++) {
        if (pick[i] >= 0) count[pick[i]]++;
    }
    for (i = 0, off = 0x2000; i < 6; i++, off += 0x4000) {
        unsigned char *h = *(unsigned char **)object + off;
        if (count[i] == 0) *(unsigned int *)(h + 0x40) = 0;
        else if (h[0x60] == 1) *(unsigned int *)(h + 0x40) = 0;
    }
    for (i = 0, off = 0x20000 - 0x6000; i < 2; i++, off += 0x6000) {
        unsigned char *h = *(unsigned char **)object + off;
        sys[i] = h;
        if (fn_80105B7C_valid(h) && !fn_80106280_verify(h)) {
            *(unsigned int *)(sys[i] + 0x40) = 0;
            fn_80079E70(-0x42);
            goto search;
        }
    }
    old = sys[0];
    cur = sys[1];
    if (fn_80106280_size(old) < fn_80106280_size(cur)) {
        old = sys[0];
        cur = sys[1];
    } else {
        old = sys[1];
        cur = sys[0];
    }
    *(unsigned int *)(old + 0x40) = 0;
    if (cur[0x60] == 1) *(unsigned int *)(cur + 0x40) = 0;
search:
    base = *(unsigned char **)object;
    bestSize = 0;
    best = 0;
    for (i = 0, off = 0x2000; i < 6; i++, off += 0x4000) {
        unsigned char *h = base + off;
        if (fn_80106280_sysvalid(h) && bestSize < fn_80106280_size(h)) {
            bestSize = fn_80106280_size(h);
            best = h;
        }
    }
    for (i = 0, off = 0x20000 - 0x6000; i < 2; i++, off += 0x6000) {
        unsigned char *h = base + off;
        if (fn_80106280_sysvalid(h) && bestSize < fn_80106280_size(h)) {
            bestSize = fn_80106280_size(h);
            best = h;
        }
    }
    if (check) {
        if (best != 0) {
            if (*(unsigned long long *)&lbl_803EC180.unk8 == *(unsigned long long *)(best + 0x78)) return;
            if (*(unsigned long long *)&lbl_803EC180.unk8 == 0x0123456789ABCDEFULL) return;
        }
        fn_80079E70(-0x40);
        return;
    }
    if (best != 0) {
        fn_80105EB0(&lbl_803EC180, (FE10Record105E70 *)(best + 0x70));
        return;
    }
    lbl_803EC180.unk0 = 0x53595346;
    lbl_803EC180.unk4 = 0x20050201;
    t = 0;
    fn_802F56CC(0, &t);
    t += OSGetTime();
    t += fn_80331194() * 0x7b;
    *(unsigned long long *)&lbl_803EC180.unk8 = t;
    lbl_803EC180.unk10 = 0;
    lbl_803EC180.unk44 = 0;
    lbl_803EC180.unk45 = 0;
    lbl_803EC180.unk46 = 0x40;
    lbl_803EC180.unk47 = 0;
    lbl_803EC180.unk48 = fn_80105E98();
    lbl_803EC180.unk4b = 0;
    memset(lbl_803EC180.entries, 0, 30);
    memset(&lbl_803EC180.unk49, 0, 2);
    lbl_803EC180.unk34 = 0;
    lbl_803EC180.unk38 = 0;
    lbl_803EC180.unk3c = 0;
    lbl_803EC180.unk40 = 0;
    fn_80079E70(-0x42);
}
