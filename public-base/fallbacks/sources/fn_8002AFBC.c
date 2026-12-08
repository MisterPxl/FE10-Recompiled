extern unsigned char lbl_803EC898[88295];
void *fn_801116B8(void *);
void fn_80114888(void *, int);
void fn_80115DEC(void *, int, int, int, int);
void fn_80114888(void *, int);
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
extern unsigned char lbl_80361338[40];
int fn_801148D8(void *, int);
void *fn_80078D9C(int, void *, int);
void fn_80114944(void *, int, void *);
void fn_801148CC(void *, void *);
void fn_80114B44(void *, int, int);
unsigned char fn_801107C0(void *, void *);
unsigned char fn_801107A0(void *, void *);
void fn_80114A44(void *, int, void *);
void fn_80078E24(void *);
int fn_8028DB44(int);
void **fn_80030CF4(void *);
void **fn_80030CF4(void *);
static inline void fn_8002AF7C_half(unsigned char *unit, unsigned char *other, void *handle) {
    void **p = fn_80030CF4(unit);
    unsigned char *item = *p;
    if (item && (unsigned char)(item ? item[0x12] : 0x13) == 3 && !(*(unsigned int *)((char *)fn_801116B8(p) + 4) & 0x4000)) {
        unsigned char a, b;
        int idx, t;
        signed char sy, sx;
        fn_801148CC(lbl_803EC898, handle);
        fn_80114B44(lbl_803EC898, 9, 0);
        a = *p ? fn_801107C0(*p, unit) : 0;
        b = *p ? fn_801107A0(*p, unit) : 0;
        fn_80115DEC(lbl_803EC898, (signed char)unit[0x102], (signed char)unit[0x103], b, a);
        sy = other[0x103];
        sx = other[0x102];
        idx = (((signed char *)other)[0x103] << 6) + ((signed char *)other)[0x102];
        if (((unsigned short *)(lbl_803EC898 + 0x10000 - 0x2e72))[idx] != 0) {
            *(short *)(unit + 0x478) += fn_8028DB44((*(short **)(lbl_803EC898 + 0x10000 + 0x5190))[idx] - 2) * -30;
        }
    }
}
#pragma pop
#pragma push
#pragma optimization_level 3
#pragma push
#pragma use_lmw_stmw on

void fn_8002AFBC(void *self, unsigned char *a, unsigned char *b) {
    void *h1, *h2;
    *(short *)(b + 0x478) = 0;
    *(short *)(a + 0x478) = 0;
    h1 = fn_80078D9C(-fn_801148D8(lbl_803EC898, 7), lbl_80361338, 0);
    h2 = fn_80078D9C(-fn_801148D8(lbl_803EC898, 9), lbl_80361338, 0);
    fn_80114944(lbl_803EC898, 9, h2);
    fn_8002AF7C_half(a, b, h1);
    fn_8002AF7C_half(b, a, h1);
    fn_80114888(lbl_803EC898, 7);
    fn_80114A44(lbl_803EC898, 9, h2);
    fn_80078E24(h2);
    fn_80078E24(h1);
}
