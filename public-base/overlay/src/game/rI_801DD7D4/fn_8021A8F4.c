/* fn_8021A8F4: matched in our reconstruction of revision 0 (unit text_801DD72C), absent from the public
 * project. Extracted by tools/public_base/public_base_export.py with the declarations it needs; checked with
 * tools/check_func.py against both revisions. */
#ifndef FE10_MESSAGES_H
#define FE10_ResolveMessageText fn_800D0864
const char *FE10_ResolveMessageText(const void *key);
#endif
void fn_800CB3A8(int, int, int, int, int, const char *, float, float, ...);
extern float lbl_804CFC24, lbl_804CFC28, lbl_804CFBD4, lbl_804CFBD8;
int fn_800CB0FC(int, float);
void fn_8007E154(void);
void fn_8007E164(void);
void fn_8007E720(float);
extern float lbl_804CFB94;
int fn_800CA3DC(const char *, int, float);
int fn_800CA7A4(const char *, int, float);
extern const float lbl_804CFBC8;
unsigned char *fn_800CD204(int);
void fn_80080508(void *);
void fn_80080ABC(int, float);
void fn_800800D4(int);
#pragma cplusplus on
extern "C" void fn_80176F7C(int, int, int, int, int);
#pragma cplusplus reset
void fn_80080308(void);
void fn_801D8ADC(int, int, int, int);
void fn_8007E174(int, int);
extern const float lbl_804CFB88;
#pragma cplusplus on
extern void fn_8007E154(void);
extern void fn_8007E164(void);
extern "C" void fn_800CB3A8(int, int, int, int, int, const char *, float, float, ...);
extern "C" float lbl_804CFB94;
extern "C" const float lbl_804CFB88, lbl_804CFBA8;
extern float lbl_804CFC20;
extern "C" void fn_80291CEC(int,char *,int);
extern "C" void fn_800804F4(unsigned char);
extern "C" void fn_80080A94(float);

extern "C" void fn_8021A8F4(unsigned char *p, unsigned char slot, int x, int y, const void *label, int value, int change)
{

    int height, offset;
    int baseline;
    int right;
    unsigned char color[4], glow[4], *c;
    int mask;
    short width;
    char digits[8];
    float *scale;
    short dx,dy;
    int large;
    width = (short)(*(short *)(p+0x16) - *(short *)(p+0x12)) - 2 * *(short *)(p+0x1e);
    height = *(short *)(p+0x54);
    offset = (height - fn_800CB0FC(-1,lbl_804CFB88)) >> 1;
    fn_8007E154();
    fn_8007E174(0,(unsigned short)(*(int *)(p+0x38)|3));
    fn_8007E164();
    baseline = y + offset;
    fn_800CB3A8((short)(x+8),(short)baseline,29,1,0,FE10_ResolveMessageText(label),lbl_804CFB88,lbl_804CFB94);
    fn_800800D4(5);
    c = fn_800CD204((unsigned char)(change>0?4:change<0?3:1));
    color[0]=c[0]; color[1]=c[1]; color[2]=c[2]; color[3]=c[3];
    fn_80080508(color);
    fn_80080ABC(1,lbl_804CFBA8);
    right = x + width - 8;
    fn_80176F7C(right,baseline,0,0,value);
    fn_80080308();
    mask = 1 << slot;
    if (mask & p[0x74]) {
        fn_8007E154();
        fn_8007E720(lbl_804CFBC8);
        fn_8007E164();
        scale=(float *)(p+0x78)+slot;
        fn_80291CEC(value,digits,10);
        large=fn_800CA3DC(digits,-1,*scale);
        dx=large-fn_800CA3DC(digits,-1,lbl_804CFB88);
        large=fn_800CA7A4(digits,-1,*scale);
        dy=large-fn_800CA7A4(digits,-1,lbl_804CFB88);
        fn_800800D4(5);
        c=fn_800CD204((unsigned char)(change>0?4:change<0?3:1));
        glow[0]=c[0]; glow[1]=c[1]; glow[2]=c[2]; glow[3]=c[3];
        fn_80080508(glow);
        fn_80080A94(*scale);
        fn_800804F4((unsigned char)(lbl_804CFBD4*(*scale-lbl_804CFB88)));
        fn_80176F7C((dx>>1)+right,baseline-(dy>>1),0,0,value);
        fn_80080308();
        fn_8007E154();
        fn_8007E720(lbl_804CFB88);
        fn_8007E164();
        *scale -= lbl_804CFC20;
        if (*scale <= lbl_804CFB88) {
            p[0x74] &= ~mask;
            *scale=lbl_804CFB88;
        }
    }
    fn_801D8ADC(x,(short)(y+*(short *)(p+0x54)-10),width,16);
}
