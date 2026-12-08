/* fn_801E163C: matched in our reconstruction of revision 0 (unit text_801DD72C), absent from the public
 * project. Extracted by tools/public_base/public_base_export.py with the declarations it needs; checked with
 * tools/check_func.py against both revisions. */
int fn_800CB0FC(int, float);
void fn_8007E154(void);
void fn_8007E164(void);
void fn_8007E720(float);
void fn_8007E7B4(void);
typedef struct FE10Rgba8232380 { unsigned char r, g, b, a; } FE10Rgba8232380;
void fn_8007E74C(void *, void *);
extern const float lbl_804CF8B8, lbl_804CF8BC;
#pragma cplusplus on
struct FE10TextLabel1594 {
    virtual void slot08(); virtual void slot0c(); virtual void slot10(); virtual void slot14();
    virtual void draw(); virtual void slot1c(); virtual void slot20(); virtual void slot24();
    virtual void slot28(); virtual void slot2c(); virtual void slot30(); virtual unsigned char *getColor();
    virtual void slot38(); virtual void slot3c(); virtual char *getText(); virtual int getHeight();
};
#pragma cplusplus off
typedef struct Rect4E205C { short a, b, c, d; } Rect4E205C;
void fn_801E2104(void *, Rect4E205C *);
void fn_80080508(void *);
void fn_800800D4(int);
void fn_80080330(float, float);
void fn_80080C24(char *);
void fn_80080308(void);
void fn_8007E174(int, int);
extern void *fn_801E2204(void *, unsigned short *, unsigned short *);
#pragma cplusplus on

extern "C" void fn_801E163C(char *self)
{
    char *text;
    short x, h, y;
    short textY;
    unsigned char color[4];
    unsigned char *p;
    unsigned char *q;
    ((FE10TextLabel1594 *)self)->draw();
    x = *(short *)(self + 0x1e);
    y = *(short *)(self + 0x20);
    h = ((FE10TextLabel1594 *)self)->getHeight();
    textY = y + ((h - fn_800CB0FC(-1, lbl_804CF8B8)) >> 1);
    text = ((FE10TextLabel1594 *)self)->getText();
    if (text) {
        short height = *(short *)(self + 0x18) - *(short *)(self + 0x14);
        short width = *(short *)(self + 0x16) - *(short *)(self + 0x12);
        *(short *)(self + 0x48) = 0;
        *(short *)(self + 0x4a) = 0;
        *(short *)(self + 0x4c) = width;
        *(short *)(self + 0x4e) = height;
        fn_801E2204(self, (unsigned short *)(self + 0x48), (unsigned short *)(self + 0x48));
        fn_801E2204(self, (unsigned short *)(self + 0x4c), (unsigned short *)(self + 0x4c));
        fn_8007E154();
        fn_8007E74C((void *)fn_801E2104, self + 0x48);
        fn_8007E720(lbl_804CF8BC);
        fn_8007E174(0, (unsigned short)(*(unsigned int *)(self + 0x38) | 3));
        fn_8007E164();
        fn_800800D4(5);
        fn_80080330((float)x, (float)textY);
        p = ((FE10TextLabel1594 *)self)->getColor();
        q = color;
        *q++ = *p++;
        *q++ = *p++;
        *q++ = *p++;
        *q = *p;
        fn_80080508((FE10Rgba8232380 *)color);
        fn_80080C24(text);
        fn_80080308();
        fn_8007E154();
        fn_8007E7B4();
        fn_8007E164();
    }
}
