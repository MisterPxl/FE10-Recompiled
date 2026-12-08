#pragma pack(push, 1)
typedef struct FE10DrawColor { unsigned char r,g,b,a; } FE10DrawColor;
#pragma pack(pop)
extern float lbl_804CF7D4;
extern float lbl_804CF820;
#pragma cplusplus on
#pragma cplusplus reset
extern void *lbl_804CBE00, *lbl_804CBE04, *lbl_804CBE08;
extern float lbl_804CF7E0, lbl_804CF7E4;
#pragma cplusplus on
#pragma cplusplus reset
extern int fn_801D09F0(void);
extern void *lbl_804CBDFC;
extern void *lbl_804CBDF8;
extern unsigned char lbl_8041EF60[32];
extern unsigned char lbl_8041EF80[16];
extern void fn_80006A64(void *, int, void *);
extern void fn_801D60D0(void *, void *, int, int, int, void *, int);
extern void fn_8007E154(void);
extern void fn_8007E720(void);
extern void fn_8007E164(void);
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma global_optimizer off
#pragma pop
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
#pragma push
#pragma cplusplus reset
#pragma pop
#pragma use_lmw_stmw on
#pragma use_lmw_stmw off
extern void *lbl_804CBDF8, *lbl_804CBDFC, *lbl_804CBE00, *lbl_804CBE04, *lbl_804CBE08;
void fn_801D60D0(void *x, void *y, int w, int h, int flags, void *rect, int mode);
#pragma cplusplus on
#pragma cplusplus reset
void fn_801D6A4C(int x, int y, int w, int h, int flags, short *rect, unsigned char *color, int mode);
void fn_801D6D68(int x, int y, int w, int h, int flags, short *rect, unsigned char *color, int mode);
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
extern long long OSGetTime(void);
extern double fn_80295940(double);
extern void fn_80006B84(void *, void *, void *, int, int);

void fn_801D820C(int x, int y, int id, int active, int pulse, int flags)
{
    extern short lbl_804CBAE0[4], lbl_804CBAE8[4];
    extern float lbl_804CF820, lbl_804CF7D4, lbl_804CF7E0, lbl_804CF81C;
    extern unsigned char lbl_804CF7FF, lbl_804CF800, lbl_804CF801, lbl_804CF802, lbl_804CF803, lbl_804CF804, lbl_804CF805, lbl_804CF806, lbl_804CF807;
    FE10DrawColor base, color, glow;
    short *rect;
    fn_8007E154();
    ((void (*)(float))fn_8007E720)(active ? -1.0f : -0.0f);
    fn_8007E164();
    ((void (*)(void *, void *, int))fn_80006A64)(lbl_804CBDF8, lbl_8041EF60, 10);
    fn_801D60D0((void *)x, (void *)y, (short)(lbl_804CBAE0[2]-lbl_804CBAE0[0]), (short)(lbl_804CBAE0[3]-lbl_804CBAE0[1]), flags, lbl_804CBAE0, 0);
    fn_8007E154();
    ((void (*)(float))fn_8007E720)(active ? 1.0f : 0.0f);
    fn_8007E164();
    rect = lbl_804CBAE8;
    fn_8007E154();
    ((void (*)(float))fn_8007E720)(active ? -1.01f : -0.01f);
    fn_8007E164();
    if (active) {
        base.r = lbl_804CF800;
        base.g = lbl_804CF801;
        base.b = lbl_804CF802;
        base.a = lbl_804CF803;
    } else {
        base.r = lbl_804CF804;
        base.g = lbl_804CF805;
        base.b = lbl_804CF806;
        base.a = lbl_804CF807;
    }
    color = base;
    if (active && pulse) {
        long long ms = OSGetTime() / ((*(volatile unsigned int *)0x800000F8 >> 2) / 1000);
        float wave = (float)fn_80295940(6.2831855f * ((float)(ms % 1000) / 1000.0f));
        unsigned short intensity = (unsigned short)(lbl_804CF81C * (__fmadds(lbl_804CF7D4, lbl_804CF7E0 + wave, lbl_804CF7D4)));
        if (intensity > 255) intensity = 255;
        glow.r = intensity;
        glow.g = intensity;
        glow.b = intensity;
        glow.a = lbl_804CF7FF;
        color = glow;
    }
    fn_80006B84(lbl_804CBDF8, lbl_8041EF60, lbl_8041EF80, 0, id);
    if (fn_801D09F0()) {
        FE10DrawColor draw;
        draw.r = color.r;
        draw.g = color.g;
        draw.b = color.b;
        draw.a = color.a;
        fn_801D6D68((short)(x+6), (short)(y+6), (short)(lbl_804CF820 * (short)(rect[2]-rect[0])), (short)(rect[3]-rect[1]), flags, rect, &draw.r, 0);
    } else {
        FE10DrawColor draw;
        draw.r = color.r;
        draw.g = color.g;
        draw.b = color.b;
        draw.a = color.a;
        fn_801D6A4C((short)(x+4), (short)(y+4), (short)(rect[2]-rect[0]), (short)(rect[3]-rect[1]), flags, rect, &draw.r, 0);
    }
    fn_8007E154();
    ((void (*)(float))fn_8007E720)(active ? 1.01f : 0.01f);
    fn_8007E164();
}
