/* fn_8009167C: matched in our reconstruction of revision 0 (unit text_8008E374), absent from the public
 * project. Extracted by tools/public_base/public_base_export.py with the declarations it needs; checked with
 * tools/check_func.py against both revisions. */
extern void fn_8011A36C(void *);
extern void fn_8011B32C(void *, void *);
extern unsigned char fn_8011AB30(void *);
extern int fn_80127A90(void *);
extern int fn_8011B8A4(void *);
extern void fn_8011AEA0(void *, int, int, int);
extern unsigned char *lbl_804CB810;

int fn_8009167C(int index, int arg)
{
    unsigned char *p, *slot;
    unsigned char *obj;
    unsigned int bestCost;
    unsigned char *best;
    int i;
    index = (unsigned char)index;
    if (index) p = lbl_804CB810 + (index - 1) * 0x3f0;
    else p = 0;
    if (!p || !*(void **)(p + 0xec)) return 0;
    fn_8011AEA0(p + 0x12c, arg, 2, 0);
    while (!(fn_8011AB30(p + 0x12c) <= 6 && fn_80127A90(p) - fn_8011B8A4(p + 0x12c) >= 0)) {
        bestCost = 0xff;
        best = 0;
        slot = p + 0x12c;
        for (i = 0; i < 9 * 2; slot += 8, i++) {
            if (slot && (obj = *(unsigned char **)slot) && obj[0x1f]
                && (((slot[5] >> 1) & 1) ? 0 : obj[0x1e])
                && (((slot[5] >> 1) & 1) ? 0 : obj[0x1e]) < bestCost) {
                bestCost = ((slot[5] >> 1) & 1) ? 0 : obj[0x1e];
                best = slot;
            }
        }
        fn_8011B32C(p + 0x12c, *(void **)best);
        fn_8011A36C(p + 0x12c);
    }
    return 1;
}
