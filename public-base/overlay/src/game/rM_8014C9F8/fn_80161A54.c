/* fn_80161A54: matched in our reconstruction of revision 0 (unit text_8014C9B8), absent from the public
 * project. Extracted by tools/public_base/public_base_export.py with the declarations it needs; checked with
 * tools/check_func.py against both revisions. */
void fn_80158C8C(void);
void fn_80160610(int, signed char, signed char, void *, signed char, signed char, int, int, int);
extern unsigned char *lbl_804CB810;
void fn_8015960C();
extern unsigned char lbl_803CA870[304];
const char *fn_80076F54(const void *);
int fn_80161A54();
int fn_80152940(void *self);
void fn_801529DC(unsigned char *p);
int fn_80152A34(void *unit);
int fn_80152C18(void);
void fn_8010E41C(void *, int);
void fn_8015960C(void *self);
void fn_80160610(int c, signed char a, signed char b, void *d, signed char e, signed char f, int g, int h, int i);

int fn_80161A54(unsigned char *unit, unsigned char *arg) {
    unsigned char local[16];
    int count = 0;
    int i;
    unsigned char *p;
    const unsigned char *value;
    fn_8010E41C(local, 0);
    for (i = 1; i <= 254; i++) {
        p = (unsigned char)i ? lbl_804CB810 + ((unsigned char)i - 1) * 0x3f0 : 0;
        if (*(int *)(p + 0xec) && local[*(unsigned char *)(*(unsigned char **)(p + 0xf4) + 8)]) count++;
    }
    if (count > 70) return 0;
    value = (const unsigned char *)fn_80076F54(*(void **)(arg + 0x1c));
    fn_80160610(0x5a, (signed char)unit[0x102], (signed char)unit[0x103], 0, 0, 0, -1, 0, (int)0);
    *(int *)(lbl_803CA870 + 0x18) = *value;
    return 0;
}
