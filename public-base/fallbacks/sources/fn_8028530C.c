void fn_802869E0(void);
extern const float lbl_804D093C, lbl_804D09D0, lbl_804D09D4, lbl_804D09D8, lbl_804D09DC, lbl_804D09E0, lbl_804D09A4, lbl_804D09E4, lbl_804D09E8, lbl_804D09EC, lbl_804D0980, lbl_804D09F0, lbl_804D09F4, lbl_804D09F8, lbl_804D09FC, lbl_804D0A00, lbl_804D0A04, lbl_804D0A08, lbl_804D0940, lbl_804D0A0C;
void fn_8027DE00(void *, void *);
void fn_8027DF28(int);
void fn_8027DEE8(int);
void fn_8007E74C(void *, int);
void fn_800C4DDC(int, int, int, int);
void fn_8007E7B4(void);
void fn_8007E7DC(unsigned char);
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
extern const float lbl_804D0A3C, lbl_804D0A40, lbl_804D0A44, lbl_804D0944, lbl_804D099C;
#pragma cplusplus on
#pragma cplusplus reset
void fn_800800D4(int);
void fn_8007E154(void);
void fn_8007E164(void);
void fn_8007E4E4(float, float, float, float);
void fn_8007E374(void *, int, int);
void fn_80080430(float, float, float, float, float, float);
void fn_80080578(int);
void fn_80080308(void);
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
void *fn_8024BC94();
int fn_801D09F0(void);
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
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
void *fn_8024BC94(void);
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma optimization_level 4
#pragma scheduling on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
void fn_800804D4(int, int, int, int);
#pragma push
#pragma global_optimizer off
#pragma use_lmw_stmw on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
void *fn_8024BC94();
#pragma push
#pragma scheduling 750
#pragma pop
void fn_8007E154(void);
void fn_8007E164(void);
void fn_8007E4E4(float, float, float, float);
void fn_8007E374(void *, int, int);
void fn_800800D4(int);
void fn_80080430(float, float, float, float, float, float);
void fn_80080578(int);
void fn_80080308(void);
#pragma push
#pragma global_optimizer off
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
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
void fn_8007E7DC(unsigned char);
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
void fn_8027DE00(void *arg, void *parent);
void fn_8027DE78(int a, int b, int c, int d);
void fn_8027DEE8(int value);
void fn_8027DF28(int value);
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

void fn_8028530C(unsigned char *p) {
    short sx = *(int *)(p + 0x44);
    int sel = p[0x79];
    int *obj = *(int **)(*(unsigned char **)(p + 0x6c) + sel * 8);
    unsigned short idx = (unsigned char)(p[0x78] - sel);
    int lang = (signed char)((unsigned char *)fn_8024BC94())[0x1bc8];
    int ofsA, ofsB, a, b;
    int sw;
    unsigned char *tex;
    fn_8007E154();
    fn_8007E4E4(lbl_804D093C, (float)sx, lbl_804D09D0, lbl_804D0944);
    fn_8007E164();
    tex = *(unsigned char **)(p + 0x38);
    a = (unsigned char)*(short *)(p + 0x56);
    fn_8007E154();
    fn_8007E374(tex, 5, 0x11);
    fn_8007E7DC(0xff);
    fn_8007E164();
    fn_800800D4(1);
    fn_800804D4(0xff, 0xff, 0xff, a);
    fn_80080430(lbl_804D09D4, lbl_804D09D8, lbl_804D093C, lbl_804D093C, lbl_804D09DC, lbl_804D09E0);
    fn_80080578(0);
    fn_80080308();
    fn_8007E154();
    fn_8007E4E4(lbl_804D093C, (float)sx, lbl_804D09A4, lbl_804D0944);
    fn_8007E164();
    tex = *(unsigned char **)(p + 0x38);
    a = (unsigned char)*(short *)(p + 0x56);
    fn_8007E154();
    fn_8007E374(tex, 0xc, 0x11);
    fn_8007E7DC(0xff);
    fn_8007E164();
    fn_800800D4(1);
    fn_800804D4(0xff, 0xff, 0xff, a);
    fn_80080430(lbl_804D09E4, lbl_804D09E8, lbl_804D093C, lbl_804D093C, lbl_804D09EC, lbl_804D0980);
    fn_80080578(1);
    fn_80080308();
    tex = *(unsigned char **)(p + 0x38);
    a = (unsigned char)*(short *)(p + 0x56);
    fn_8007E154();
    fn_8007E374(tex, 0xd, 0x11);
    fn_8007E7DC(0xff);
    fn_8007E164();
    fn_800800D4(1);
    fn_800804D4(0xff, 0xff, 0xff, a);
    fn_80080430(lbl_804D09E4, lbl_804D09F0, lbl_804D093C, lbl_804D093C, lbl_804D09EC, lbl_804D0980);
    fn_80080578(1);
    fn_80080308();
    if (fn_801D09F0()) { ofsA = 0x15; ofsB = 0x18; } else { ofsA = 0; ofsB = 0; }
    tex = *(unsigned char **)(p + 0x38);
    a = (unsigned char)*(short *)(p + 0x56);
    fn_8007E154();
    fn_8007E374(tex, 0xe, 0x11);
    fn_8007E7DC(0xff);
    fn_8007E164();
    fn_800800D4(1);
    fn_800804D4(0xff, 0xff, 0xff, a);
    fn_80080430((short)(ofsA + 0x133), lbl_804D09E8, lbl_804D093C, lbl_804D093C, lbl_804D0980, lbl_804D09F4);
    fn_80080578(0);
    fn_80080308();
    tex = *(unsigned char **)(p + 0x38);
    a = (unsigned char)*(short *)(p + 0x56);
    fn_8007E154();
    fn_8007E374(tex, 0xf, 0x11);
    fn_8007E7DC(0xff);
    fn_8007E164();
    fn_800800D4(1);
    fn_800804D4(0xff, 0xff, 0xff, a);
    fn_80080430((short)(0x1ee - ofsB), lbl_804D09E8, lbl_804D093C, lbl_804D093C, lbl_804D0980, lbl_804D09F4);
    fn_80080578(0);
    fn_80080308();
    b = *(unsigned short *)(p + 0x32);
    if (b == 0 && p[0x30] == 3) {
        fn_8027DE00(obj, p);
        fn_8027DF28(0);
        fn_8027DEE8(0x258);
        fn_8027DE78(fn_801D09F0() ? 0x148 : 0x133, 0x70, fn_801D09F0() ? 0x94 : 0xc3, 0x10b);
    } else if (b >= 0xaa) {
        fn_8027DF28((unsigned char)*(short *)(p + 0x62));
        fn_8027DE78(fn_801D09F0() ? 0x148 : 0x133, sx + 0x70, fn_801D09F0() ? 0x94 : 0xc3, 0x10b);
    }
    fn_8007E154();
    fn_8007E4E4(lbl_804D09F8, (float)(sx + 0x74), lbl_804D09FC, lbl_804D0944);
    fn_8007E74C((void *)fn_802869E0, 0);
    fn_8007E164();
    fn_800C4DDC(0x5d, 0x74, *(short *)(p + 0x62), *(int *)(p + 0x7c + (idx - 1) * 4));
    fn_8007E154();
    fn_8007E7B4();
    fn_8007E164();
    switch (idx) {
    case 1: sw = 7; break;
    case 2: sw = 8; break;
    case 3: sw = 9; break;
    case 4: sw = 10; break;
    case 5: sw = 11; break;
    }
    fn_8007E154();
    fn_8007E4E4(lbl_804D093C, (float)sx, lbl_804D0A00, lbl_804D0944);
    fn_8007E164();
    a = (unsigned char)*(short *)(p + 0x62);
    tex = *(unsigned char **)(p + 0x38);
    fn_8007E154();
    fn_8007E374(tex, sw, 0x11);
    fn_8007E7DC(0xff);
    fn_8007E164();
    fn_800800D4(1);
    fn_800804D4(0xff, 0xff, 0xff, a);
    fn_80080430(lbl_804D0A04, lbl_804D0A08, lbl_804D093C, lbl_804D093C, lbl_804D0940, lbl_804D0A0C);
    fn_80080578(1);
    fn_80080308();
}
