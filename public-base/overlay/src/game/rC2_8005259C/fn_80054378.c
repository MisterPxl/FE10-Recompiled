/* fn_80054378: matched in our reconstruction of revision 0 (unit text_8005255C), absent from the public
 * project. Extracted by tools/public_base/public_base_export.py with the declarations it needs; checked with
 * tools/check_func.py against both revisions. */
extern unsigned char lbl_803E7320[4616];
void *fn_80081194(void *, void *);
extern unsigned char *lbl_804CB810;
extern unsigned char lbl_8037DD88[152];
void fn_800CFB34(void *);
void fn_8010E41C(void *, int);
void fn_8005449C(void *);
void fn_8005474C(void);
typedef struct { signed char a, b; unsigned char c, pad; int d, e, f, g; unsigned char rest[16]; } FE10ListEntry;
void *fn_800CFBFC(void *);
int fn_80089C88(int);
#pragma use_lmw_stmw on

int fn_80054378(void *a) {
    int i;
    unsigned char local[16];
    signed char r;
    FE10ListEntry *e;
    unsigned char *p;
    fn_800CFB34(lbl_803E7320);
    fn_8010E41C(local, 0);
    for (i = 1; i <= 0xfe; i++) {
        int n = (unsigned char)i;
        if (n) p = lbl_804CB810 + (n - 1) * 0x3f0;
        else p = 0;
        if (*(void **)(p + 0xec) && local[(*(unsigned char **)(p + 0xf4))[8]] && !(*(unsigned int *)(p + 0x10c) & 4)) {
            fn_8005449C(p);
            if (((*(unsigned short *)(p + 0x110) >> 13) & 7) != 0) {
                unsigned char z, y, x;
                r = fn_80089C88(3) + 1;
                e = (FE10ListEntry *)fn_800CFBFC(lbl_803E7320);
                z = p[0xfc];
                y = p[0x103];
                x = p[0x102];
                e->a = x;
                e->b = y;
                e->c = z;
                e->d = 3;
                e->e = -r;
            }
        }
    }
    fn_8005474C();
    if (*(int *)lbl_803E7320 == 0) return 0;
    fn_80081194(lbl_8037DD88, a);
    return 1;
}
