/* fn_8005586C: matched in our reconstruction of revision 0 (unit text_8005255C), absent from the public
 * project. Extracted by tools/public_base/public_base_export.py with the declarations it needs; checked with
 * tools/check_func.py against both revisions. */
typedef struct { unsigned char v; } Byte55DA8;
extern void fn_80056338(void *, void *, void *);
extern void fn_800E8844(void *, int);
extern unsigned char lbl_803E7320[4616];
extern unsigned char *lbl_804CB810;
void fn_800CFB34(void *);
void fn_8010E41C(void *, int);
void fn_800CFC50(void *, int, int, int, int);
extern unsigned char lbl_803CA870[304];
#pragma use_lmw_stmw on

void fn_8005586C(void *arg) {
    unsigned char local[16];
    Byte55DA8 empty, copy;
    unsigned char *p;
    int i;
    fn_800CFB34(lbl_803E7320);
    fn_8010E41C(local, 1);
    for (i = 1; i <= 0xfe; i++) {
        int n = (unsigned char)i;
        if (n) p = lbl_804CB810 + (n - 1) * 0x3f0;
        else p = 0;
        if (*(void **)(p + 0xec) && local[(*(unsigned char **)(p + 0xf4))[8]]) {
            if (!(*(unsigned int *)(p + 0x10c) & 0x10000dc)) {
                int dy = (signed char)lbl_803CA870[0x12] - (signed char)p[0x103];
                int dx = (signed char)lbl_803CA870[0x11] - (signed char)p[0x102];
                if (*(int *)(lbl_803CA870 + 0x24) >= (dx < 0 ? -dx : dx) + (dy < 0 ? -dy : dy)) {
                    ((void (*)(void *, int, int, int, int))fn_800CFC50)(lbl_803E7320, (signed char)p[0x102], (signed char)p[0x103], p[0xfc], (dx < 0 ? -dx : dx) + (dy < 0 ? -dy : dy));
                }
            }
        }
    }
    copy = empty;
    fn_80056338(lbl_803E7320 + 8, lbl_803E7320 + 8 + *(int *)lbl_803E7320 * 0x24, &copy);
    fn_800E8844(arg, 0);
}
