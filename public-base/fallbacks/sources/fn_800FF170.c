#include <math.h>
extern float lbl_804CDBA8;
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma dont_inline off
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
extern void fn_80083DC4(void *, int);
#pragma cplusplus on
#pragma cplusplus reset
extern float lbl_804CDB4C, lbl_804CDB48, lbl_804CDB7C;
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma push
#pragma dont_inline off
#pragma pop
#pragma push
#pragma dont_inline off
#pragma pop
#pragma cplusplus reset
extern void fn_80102928(void *, int, int, int, int);
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma scheduling on
#pragma pop
#pragma push
#pragma scheduling on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma use_lmw_stmw on
#pragma use_lmw_stmw off
#pragma push
#pragma optimization_level 3
#pragma pop
#pragma push
#pragma scheduling on
#pragma pop
#pragma push
#pragma optimization_level 3
#pragma pop
#pragma push
#pragma opt_propagation off
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma push
#pragma peephole off
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma dont_inline on
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma scheduling 7400
#pragma pop
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma dont_inline reset
#pragma push
#pragma scheduling on
#pragma push
#pragma scheduling on
#pragma pop
#pragma pop
#pragma dont_inline on
#pragma dont_inline reset
#pragma push
#pragma inline_depth(3)
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma scheduling 750
#pragma cplusplus on
#pragma cplusplus reset
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma scheduling on
#pragma cplusplus reset
#pragma pop
#pragma dont_inline on
#pragma dont_inline reset
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma push
#pragma dont_inline off
#pragma pop
#pragma push
#pragma dont_inline on
#pragma pop
#pragma dont_inline on
#pragma dont_inline reset
#pragma push
#pragma dont_inline on
#pragma global_optimizer off
#pragma push
#pragma optimization_level 3
#pragma pop
#pragma pop
#pragma push
#pragma dont_inline on
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma dont_inline off
#pragma inline_depth 1
#pragma push
#pragma dont_inline on
#pragma pop
#pragma push
#pragma dont_inline on
#pragma push
#pragma dont_inline on
#pragma pop
#pragma pop
#pragma pop
#pragma push
#pragma dont_inline on
#pragma optimization_level 2
#pragma pop
#pragma push
#pragma scheduling on
#pragma pop
#pragma push
#pragma scheduling 750
#pragma pop
#pragma push
#pragma scheduling on
#pragma pop
#pragma push
#pragma scheduling on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma scheduling off
#pragma pop
#pragma scheduling on
#pragma scheduling on
#pragma scheduling reset
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma dont_inline on
#pragma pop
#pragma cplusplus reset
#pragma push
#pragma dont_inline on
#pragma cplusplus on
#pragma cplusplus reset
#pragma scheduling reset
#pragma push
#pragma dont_inline on
#pragma pop
#pragma push
#pragma dont_inline on
#pragma pop
#pragma fp_contract on
#pragma fp_contract reset
extern float lbl_804CDB48;
#pragma push
#pragma optimization_level 3
#pragma opt_propagation off
#pragma pop
#pragma push
#pragma optimization_level 3
#pragma opt_propagation off
#pragma pop
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma push
#pragma scheduling off
#pragma peephole off
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma global_optimizer off
#pragma use_lmw_stmw on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma dont_inline off
#pragma pop
#pragma push
#pragma dont_inline off
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset

void fn_800FF170(unsigned char *p) {
    int dx, dy;
    float len;
    unsigned char *tbl;
    unsigned char op, nx;
    int idx;
    unsigned char b = p[0x45];
    unsigned char a = p[0x44];
    p[0x42] = a;
    idx = p[0x54];
    p[0x43] = b;
    tbl = *(unsigned char **)(p + 0x8c);
    p[0x46] = a;
    p[0x47] = b;
    op = tbl[idx];
    if (op == 0x40) {
        fn_80102928(*(void **)(p + 0x30), (signed char)p[0x3b], 0x10, 0, 0);
        if (*(unsigned short *)(p + 0x52) & 0x30) fn_80083DC4(p, 2);
        else fn_80083DC4(p, 0);
        return;
    }
    p[0x44] = op;
    nx = tbl[idx + 1];
    p[0x45] = nx;
    if ((signed char)a == (signed char)op && (signed char)b == (signed char)nx) {
        p[0x54] = idx + 2;
        fn_80083DC4(p, 3);
        return;
    }
    dx = (signed char)op - (signed char)a;
    dy = (signed char)p[0x45] - (signed char)p[0x43];
    *(float *)(p + 0x5c) = *(float *)(p + 0x68);
    *(float *)(p + 0x60) = *(float *)(p + 0x6c);
    *(float *)(p + 0x64) = *(float *)(p + 0x70);
    *(float *)(p + 0x68) = *(float *)(p + 0x74);
    *(float *)(p + 0x6c) = *(float *)(p + 0x78);
    *(float *)(p + 0x70) = *(float *)(p + 0x7c);
    *(float *)(p + 0x74) = *(float *)(p + 0x80);
    *(float *)(p + 0x78) = *(float *)(p + 0x84);
    *(float *)(p + 0x7c) = *(float *)(p + 0x88);
    if (p[0x54] == 2) {
        *(float *)(p + 0x5c) = (float)((signed char)p[0x42] - dx);
        *(float *)(p + 0x60) = (float)((signed char)p[0x43] - dy);
    }
    *(float *)(p + 0x74) = (float)(signed char)p[0x44];
    *(float *)(p + 0x78) = (float)(signed char)p[0x45];
    if ((*(unsigned char **)(p + 0x8c))[p[0x54] + 2] == 0x40) {
        *(float *)(p + 0x80) = (float)((signed char)p[0x44] + dx);
        *(float *)(p + 0x84) = (float)((signed char)p[0x45] + dy);
    } else {
        *(float *)(p + 0x80) = (float)(int)(*(unsigned char **)(p + 0x8c))[p[0x54] + 2];
        *(float *)(p + 0x84) = (float)(int)(*(unsigned char **)(p + 0x8c))[p[0x54] + 3];
    }
    len = (float)sqrt(dx * dx + dy * dy);
    if (len > lbl_804CDB48) *(short *)(p + 0x36) = (short)(lbl_804CDBA8 * len);
    else *(short *)(p + 0x36) = 0x100;
    *(short *)(p + 0x38) = 0;
}
