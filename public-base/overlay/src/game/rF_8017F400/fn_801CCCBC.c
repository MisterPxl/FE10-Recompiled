/* fn_801CCCBC: matched in our reconstruction of revision 0 (unit text_8017F3C0), absent from the public
 * project. Extracted by tools/public_base/public_base_export.py with the declarations it needs; checked with
 * tools/check_func.py against both revisions. */
float fn_8001ECE4(int, float, float, float, float);
void fn_803128AC(void *, float, float, float);
void fn_80312378(const void *, const void *, void *);
extern float lbl_804CF6E8, lbl_804CF6EC;
extern float lbl_804CF6E8;
#pragma inline_depth(2)

int fn_801CCCBC(unsigned char *node, unsigned char *matrices, int depth, float t) {
    float m[3][4];
    unsigned char *target;
    int start = depth;
    float end;
    float begin;
    if (*(unsigned char **)(node + 8) == 0) return depth;
    depth++;
    end = (float)fn_801CCCBC(*(unsigned char **)(node + 8), matrices, depth, t);
    begin = (float)start;
    t = fn_8001ECE4(2, t, lbl_804CF6E8, end, begin);
    fn_803128AC(m, lbl_804CF6E8, t, lbl_804CF6E8);
    target = matrices + (*(unsigned int *)(node + 0xec) >> 20) * 0x30;
    fn_80312378(m, target, target);
    return start;
}
