extern "C" unsigned char lbl_804CB834, lbl_804CB838;
extern "C" signed char lbl_804CB846;
extern "C" unsigned short lbl_804CB848, lbl_804CB84A;
extern "C" unsigned char lbl_804CB834;
extern "C" unsigned char lbl_804CB851;
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
extern unsigned char lbl_804CB84C, lbl_804CB852;
extern signed char lbl_804CB84D, lbl_804CB84E, lbl_804CB84F, lbl_804CB850;
typedef struct Fn80134E58Color { unsigned char r, g, b, a; } Fn80134E58Color;
extern Fn80134E58Color lbl_804CB83C;
extern Fn80134E58Color lbl_80413BF8[4], lbl_80413BE8[4];
extern short lbl_804CB840, lbl_804CB842, lbl_804CB844;
extern unsigned char lbl_804CB839;
extern signed char lbl_804CB83A, lbl_804CB83B;
extern signed char lbl_804CB830;
#pragma push
#pragma inline_depth(3)
#pragma pop
#pragma use_lmw_stmw on
#pragma cplusplus on

extern "C" void fn_80134814(void)
{
    extern unsigned char lbl_804CB834, lbl_804CB838;
    extern signed char lbl_804CB846;
    extern unsigned short lbl_804CB848, lbl_804CB84A;
    extern unsigned char lbl_804CB851;
    extern unsigned char lbl_804CDE4C, lbl_804CDE4D, lbl_804CDE4E, lbl_804CDE4F;
    extern unsigned char lbl_804CDE50, lbl_804CDE51, lbl_804CDE52, lbl_804CDE53;
    extern unsigned char lbl_804CDE54, lbl_804CDE55, lbl_804CDE56, lbl_804CDE57;
    Fn80134E58Color light;
    Fn80134E58Color colorA;
    Fn80134E58Color colorB;
    int i;

    colorA.r = lbl_804CDE50;
    colorA.g = lbl_804CDE51;
    colorA.b = lbl_804CDE52;
    colorA.a = lbl_804CDE53;
    colorB.r = lbl_804CDE54;
    colorB.g = lbl_804CDE55;
    colorB.b = lbl_804CDE56;
    colorB.a = lbl_804CDE57;
    light.r = lbl_804CDE4C;
    light.g = lbl_804CDE4D;
    light.b = lbl_804CDE4E;
    light.a = lbl_804CDE4F;
    for (i = 0; i < 4; i++) {
        lbl_80413BF8[i].r = colorA.r;
        lbl_80413BF8[i].g = colorA.g;
        lbl_80413BF8[i].b = colorA.b;
        lbl_80413BF8[i].a = colorA.a;
        lbl_80413BE8[i].r = colorB.r;
        lbl_80413BE8[i].g = colorB.g;
        lbl_80413BE8[i].b = colorB.b;
        lbl_80413BE8[i].a = colorB.a;
    }
    lbl_804CB830 = 0;
    (&lbl_804CB834)[0] = 0;
    (&lbl_804CB834)[1] = 0;
    (&lbl_804CB834)[2] = 0;
    (&lbl_804CB834)[3] = 0;
    lbl_804CB839 = 0;
    lbl_804CB83A = 0;
    lbl_804CB83B = 0;
    lbl_804CB840 = -0x5a;
    lbl_804CB842 = 0;
    lbl_804CB844 = 0;
    lbl_804CB846 = -1;
    lbl_804CB848 = 0;
    lbl_804CB84A = 0;
    lbl_804CB838 = 0;
    lbl_804CB83C.r = light.r;
    lbl_804CB83C.g = light.g;
    lbl_804CB83C.b = light.b;
    lbl_804CB83C.a = light.a;
    lbl_804CB84C = 0;
    lbl_804CB84D = 0;
    lbl_804CB84E = 0;
    lbl_804CB84F = 0;
    lbl_804CB850 = 0;
    lbl_804CB851 = 0;
    lbl_804CB852 = 0;
}
