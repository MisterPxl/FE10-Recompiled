/* fn_80075714: matched in our reconstruction of revision 0 (unit text_8006C290), absent from the public
 * project. Extracted by tools/public_base/public_base_export.py with the declarations it needs; checked with
 * tools/check_func.py against both revisions. */
typedef struct Tex8006E058Early { unsigned int pad[8]; unsigned short width; unsigned short height; } Tex8006E058Early;
extern void *lbl_804CB580, *lbl_804CB584, *lbl_804CB588, *lbl_804CB58C;
void fn_80006A64(void *, void *, int);
unsigned short fn_80305DF8(const unsigned int *);
unsigned short fn_80305E0C(const unsigned int *);
#pragma push
extern void fn_8007E154(void);
extern void fn_8007E164(void);
void fn_8007E154(void);
void fn_8007E174(int, int);
void fn_8007E164(void);
void fn_8006E098(Tex8006E058Early *tex, void *a, void *b, int x, int y, int c, int d, int u1, int v1, int e, unsigned char f, unsigned short g, int h);
typedef Tex8006E058Early Tex8006E058;
extern void fn_8006E098(Tex8006E058 *out, void *a, void *b, int x, int y, int c, int d, int u1, int v1, int e, unsigned char f, unsigned short g, int h);
#define FE10CALL8006E058(dst, ...) fn_8006E098(&(dst), __VA_ARGS__)
extern void fn_8007E174(int, int);
extern unsigned char fn_801076D0(void *);
#pragma use_lmw_stmw on
#pragma peephole off

void fn_80075714(int x, int y, void *obj) {
    Tex8006E058 result;
    unsigned int tex2[9];
    unsigned int tex[9];
    unsigned short ty, tx;
    int index;
    int kind = (unsigned char)fn_801076D0(obj);
    if (kind == 2) return;
    switch (kind) {
    case 0:
        index = 0x30;
        break;
    case 4:
        index = 0x33;
        break;
    case 1:
        x += 4;
        y += 4;
        index = 0x31;
        break;
    case 3:
        x += 4;
        y += 4;
        index = 0x32;
        break;
    case 2:
        break;
    }
    fn_80006A64(lbl_804CB58C, tex, index);
    ((unsigned short *)tex)[16] = fn_80305DF8(tex);
    ((unsigned short *)tex)[17] = fn_80305E0C(tex);
    tx = ((unsigned short *)tex)[16];
    ty = ((unsigned short *)tex)[17];
    fn_80006A64(lbl_804CB58C, tex2, index);
    ((unsigned short *)tex2)[16] = fn_80305DF8(tex2);
    ((unsigned short *)tex2)[17] = fn_80305E0C(tex2);
    fn_8007E154();
    fn_8007E174((int)tex2, 0x11);
    fn_8007E164();
    if (tx == -1) tx = ((unsigned short *)tex2)[16];
    if (ty == -1) ty = ((unsigned short *)tex2)[17];
    FE10CALL8006E058(result, (void *)x, (void *)y, tx, ty, 0, 0, ((unsigned short *)tex2)[16], ((unsigned short *)tex2)[17], 1, 0xff, index, 0);
}
