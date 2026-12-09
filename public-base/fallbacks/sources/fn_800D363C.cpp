#if TARGET_PC
extern "C" {
#endif
void fn_8007E374(void *, int, int);
int fn_8007E154(void), fn_8007E164(void), fn_800800D4(int), fn_80080308(void);
#if TARGET_PC
}
#endif
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#if TARGET_PC
extern "C" {
#endif
int fn_80080578(int);
extern const float lbl_804CD7D4, lbl_804CD7D8;
#if TARGET_PC
}
#endif
#pragma cplusplus on
struct FE10FadeSlotD31D8 {
    int unk0;
    virtual void v08(); virtual void setAlpha(int alpha);
};
struct FE10FadeGroupD31D8 { int unk0; unsigned char count, mode; short pad6; int pad8[3]; FE10FadeSlotD31D8 *slots[1]; };
#pragma cplusplus reset
#if TARGET_PC
extern "C" {
#endif
extern const float lbl_804CD7D0, lbl_804CD7E4, lbl_804CD800, lbl_804CD80C;
typedef struct { unsigned char r, g, b, a; } FE10Color;
int fn_80080940(FE10Color *, FE10Color *, FE10Color *, FE10Color *);
void fn_8007E7E8(int);
void fn_8007E4E4(float, float, float, float);
void fn_80080388(float, float, float, float);
void fn_800803C8(float, float, float, float);
void fn_8007E84C(int);
#if TARGET_PC
}
#endif
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
extern "C" void fn_800D3218(FE10FadeGroupD31D8 *obj, float pos);
#pragma cplusplus reset
#if TARGET_PC
extern "C" {
#endif
extern void fn_8007E5C0(float, float, float, float, float, float, float, float);
extern void fn_80080494(void);
extern const float lbl_804CD7F8, lbl_804CD7FC, lbl_804CD804, lbl_804CD808;
extern const unsigned char lbl_804CD7F0, lbl_804CD7F1, lbl_804CD7F2, lbl_804CD7F3, lbl_804CD7F4, lbl_804CD7F5, lbl_804CD7F6, lbl_804CD7F7;
#if TARGET_PC
}
#endif

extern "C" void fn_8007E7DC(unsigned char);
extern "C" void fn_8007E7DC(unsigned char);
#if TARGET_PC
#include "native_window_proc.h"
extern "C" void fn_800D363C(void *obj) {
    WinProc *wp = (WinProc *)obj;
    unsigned char *layout = (unsigned char *)wp->l;
    FE10Color a, b, c, d;
    FE10Color a2, b2, c2, d2;
    FE10Color cA, cB;
    unsigned short lz = (unsigned short)(((unsigned short)layout[6] << 8) | layout[7]);
    float v = wp->z + (float)lz;
    int k;
    fn_8007E154();
    fn_8007E5C0(wp->x, wp->y, v, wp->w, wp->h, wp->sx, wp->sy, wp->rot);
    k = layout[0xf] & 7;
    switch (k) {
    case 1: fn_8007E84C(1); break;
    case 2: fn_8007E84C(2); break;
    case 3: break;
    case 4: fn_8007E84C(3); break;
    default: break;
    }
    fn_8007E7DC(wp->alpha);
    fn_8007E7E8(wp->b65);
    fn_8007E164();
    fn_800D3218((FE10FadeGroupD31D8 *)wp->l, wp->cur);
    fn_8007E154();
    fn_8007E7DC(0xff);
    fn_8007E7E8(0x80);
    fn_8007E164();
    if (wp->fence) {
        fn_8007E154();
        fn_8007E4E4(lbl_804CD7D0, lbl_804CD7D0, lbl_804CD7F8, lbl_804CD7D4);
        fn_8007E7DC(wp->alpha);
        fn_8007E374(wp->fence, 0, 0x11);
        fn_8007E164();
        cA.r = lbl_804CD7F0; cA.g = lbl_804CD7F1; cA.b = lbl_804CD7F2; cA.a = lbl_804CD7F3;
        cB.r = lbl_804CD7F4; cB.g = lbl_804CD7F5; cB.b = lbl_804CD7F6; cB.a = lbl_804CD7F7;
        fn_800800D4(1);
        fn_80080388(lbl_804CD7D0, lbl_804CD7D0, lbl_804CD7FC, lbl_804CD800);
        fn_800803C8(lbl_804CD7D0, lbl_804CD7D0, lbl_804CD7FC, lbl_804CD800);
        fn_80080308();
        fn_800800D4(3);
        fn_80080388(lbl_804CD7FC, lbl_804CD7D0, lbl_804CD7F8, lbl_804CD800);
        fn_800803C8(lbl_804CD7FC, lbl_804CD7D0, lbl_804CD7F8, lbl_804CD800);
        fn_80080578(0);
        d = cB; c = cA; b = cB; a = cA;
        fn_80080940(&a, &b, &c, &d);
        fn_80080308();
        fn_800800D4(3);
        fn_80080388(lbl_804CD804, lbl_804CD7D0, lbl_804CD7F8, lbl_804CD800);
        fn_800803C8(lbl_804CD7FC, lbl_804CD7D0, lbl_804CD7F8, lbl_804CD800);
        fn_80080494();
        fn_80080578(0);
        d2 = cA; c2 = cB; b2 = cA; a2 = cB;
        fn_80080940(&a2, &b2, &c2, &d2);
        fn_80080308();
        fn_800800D4(1);
        fn_80080388(lbl_804CD808, lbl_804CD7D0, lbl_804CD7FC, lbl_804CD800);
        fn_800803C8(lbl_804CD7D0, lbl_804CD7D0, lbl_804CD7FC, lbl_804CD800);
        fn_80080494();
        fn_80080308();
        fn_8007E154();
        fn_8007E7DC(0xff);
        fn_8007E7E8(0x80);
        fn_8007E164();
    }
}
#else
extern "C" void fn_800D363C(void *obj) {
    unsigned char *self = (unsigned char *)obj;
    FE10Color a, b, c, d;
    FE10Color a2, b2, c2, d2;
    FE10Color cA, cB;
    float v;
    int k;
    v = *(float *)(self + 0x48) + (float)*(unsigned short *)(*(unsigned char **)(self + 0x30) + 6);
    fn_8007E154();
    fn_8007E5C0(*(float *)(self + 0x40), *(float *)(self + 0x44), v, *(float *)(self + 0x4c), *(float *)(self + 0x50), *(float *)(self + 0x54), *(float *)(self + 0x58), *(float *)(self + 0x5c));
    k = (*(unsigned char **)(self + 0x30))[0xf] & 7;
    switch (k) {
    case 1: fn_8007E84C(1); break;
    case 2: fn_8007E84C(2); break;
    case 3: break;
    case 4: fn_8007E84C(3); break;
    default: break;
    }
    fn_8007E7DC(self[0x64]);
    fn_8007E7E8(self[0x65]);
    fn_8007E164();
    fn_800D3218(*(FE10FadeGroupD31D8 **)(self + 0x30), *(float *)(self + 0x3c));
    fn_8007E154();
    fn_8007E7DC(0xff);
    fn_8007E7E8(0x80);
    fn_8007E164();
    if (*(int *)(self + 0x60)) {
        fn_8007E154();
        fn_8007E4E4(lbl_804CD7D0, lbl_804CD7D0, lbl_804CD7F8, lbl_804CD7D4);
        fn_8007E7DC(self[0x64]);
        fn_8007E374(*(void **)(self + 0x60), 0, 0x11);
        fn_8007E164();
        cA.r = lbl_804CD7F0; cA.g = lbl_804CD7F1; cA.b = lbl_804CD7F2; cA.a = lbl_804CD7F3;
        cB.r = lbl_804CD7F4; cB.g = lbl_804CD7F5; cB.b = lbl_804CD7F6; cB.a = lbl_804CD7F7;
        fn_800800D4(1);
        fn_80080388(lbl_804CD7D0, lbl_804CD7D0, lbl_804CD7FC, lbl_804CD800);
        fn_800803C8(lbl_804CD7D0, lbl_804CD7D0, lbl_804CD7FC, lbl_804CD800);
        fn_80080308();
        fn_800800D4(3);
        fn_80080388(lbl_804CD7FC, lbl_804CD7D0, lbl_804CD7F8, lbl_804CD800);
        fn_800803C8(lbl_804CD7FC, lbl_804CD7D0, lbl_804CD7F8, lbl_804CD800);
        fn_80080578(0);
        d = cB; c = cA; b = cB; a = cA;
        fn_80080940(&a, &b, &c, &d);
        fn_80080308();
        fn_800800D4(3);
        fn_80080388(lbl_804CD804, lbl_804CD7D0, lbl_804CD7F8, lbl_804CD800);
        fn_800803C8(lbl_804CD7FC, lbl_804CD7D0, lbl_804CD7F8, lbl_804CD800);
        fn_80080494();
        fn_80080578(0);
        d2 = cA; c2 = cB; b2 = cA; a2 = cB;
        fn_80080940(&a2, &b2, &c2, &d2);
        fn_80080308();
        fn_800800D4(1);
        fn_80080388(lbl_804CD808, lbl_804CD7D0, lbl_804CD7FC, lbl_804CD800);
        fn_800803C8(lbl_804CD7D0, lbl_804CD7D0, lbl_804CD7FC, lbl_804CD800);
        fn_80080494();
        fn_80080308();
        fn_8007E154();
        fn_8007E7DC(0xff);
        fn_8007E7E8(0x80);
        fn_8007E164();
    }
}
#endif
