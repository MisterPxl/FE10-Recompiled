/* fn_802225E8: matched in our reconstruction of revision 0 (unit text_801DD72C), absent from the public
 * project. Extracted by tools/public_base/public_base_export.py with the declarations it needs; checked with
 * tools/check_func.py against both revisions. */
static inline void *FE10FindSlot80222540(unsigned char *self, int index)
{
    unsigned char *slot;
    unsigned int i;
    for (i = 0; i < 18; ++i) {
        slot = (unsigned char *)0x12c + (int)*(unsigned char **)(self + 0x5c) + i * 8;
        if (slot && *(unsigned char **)slot && (*(unsigned char **)slot)[0x1f] && index-- == 0)
            return slot;
    }
    return 0;
}
unsigned char *fn_800CD204(int);
extern float lbl_804CF910;
void fn_801E6CF8_tmp(short x, short y, int color, const char *format, ...) {
    char buffer[256];
    struct { unsigned char gpr, fpr; unsigned short reserved; void *input_arg_area; void *reg_save_area; } args[1];
    unsigned char bytes[4];
    unsigned char *p;
    __builtin_va_info(args);
    fn_80290C84(buffer, format, args);
    fn_800800D4(5);
    fn_80080330((float)x, (float)y);
    p = fn_800CD204(color);
    bytes[0] = p[0]; bytes[1] = p[1]; bytes[2] = p[2]; bytes[3] = p[3];
    fn_80080508(bytes);
    fn_80080B00(1, fn_800CD204(0x2a), lbl_804CF910);
    fn_80080C24(buffer);
    fn_80080308();
}

int fn_802225E8(unsigned char *self, short index)
{
    if (FE10FindSlot80222540(self, index))
        return index;
    if (index > 5)
        index = 5;
    if (index < 0)
        index = 0;
    for (--index; index >= 0 && !FE10FindSlot80222540(self, index); --index) {
    }
    return FE10FindSlot80222540(self, index) ? index : -1;
}
