/* fn_801C93A0: matched in our reconstruction of revision 0 (unit text_8017F3C0), absent from the public
 * project. Extracted by tools/public_base/public_base_export.py with the declarations it needs; checked with
 * tools/check_func.py against both revisions. */
extern unsigned char lbl_803C8E80[5704];
extern unsigned char lbl_803C8DA0[];
extern unsigned char lbl_803CAB38[2440], lbl_80388140[];
extern unsigned char lbl_803CA870[304];
extern unsigned char lbl_803EC898[];
extern unsigned char lbl_80388140[], lbl_803C8DA0[];
#pragma use_lmw_stmw on
extern unsigned char lbl_803CAB38[2440];
extern unsigned char lbl_803CAB38[], lbl_803EC898[];
extern unsigned char lbl_803EC898[88295];
extern unsigned char lbl_803CA870[];
void fn_80126EB0(void *, signed char, signed char);
void fn_80114D00(void *);
void fn_8012152C(void *, signed char *, signed char *);
void fn_800E8C54(int, int, void *);

int fn_801C93A0(void *arg) {
    unsigned char *a = lbl_803CA870;
    unsigned char *unit = *(unsigned char **)a;
    void *other = *(void **)(a + 4);
    signed char x = unit[0x102], y = unit[0x103];
    lbl_803EC898[0xd + x + y * 64] = 0xff;
    fn_8012152C(other, &x, &y);
    fn_80126EB0(other, x, y);
    fn_80114D00(lbl_803EC898);
    fn_80026C44(lbl_803C8E80, *(void **)a, *(void **)(a + 4));
    fn_8002C0EC(lbl_803C8E80, (signed char)a[0xe]);
    fn_8006C794(lbl_803C8E80);
    fn_800E8C54(x, y, arg);
    return 1;
}
