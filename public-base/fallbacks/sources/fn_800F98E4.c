#ifndef COMMON_H
typedef signed char s8;
typedef unsigned char u8;
typedef unsigned short u16;
#endif
#pragma cplusplus on
#pragma cplusplus reset
extern void fn_80021F7C(int, int, int, int);
#pragma cplusplus on
#pragma cplusplus reset
extern unsigned char lbl_803EC898[];
typedef struct FE10Vec800FD4DC { float x, y, z; } FE10Vec800FD4DC;
void fn_80312654(float (*mtx)[4], char axis, float rad);
extern float lbl_804CDA60;
extern const float lbl_804CDA90;
void fn_80312AC0(void *, const void *, const void *, const void *);
void fn_80312D2C(void *, float, float, float, float, float, float, float, float);
void fn_80312DB4(float (*mtx)[4], FE10Vec800FD4DC *src, FE10Vec800FD4DC *dst);
extern const float lbl_804CDA8C, lbl_804CDAD4, lbl_804CDAD8, lbl_804CDADC;
extern unsigned char lbl_804CA4AC;
void fn_803128AC(float (*mtx)[4], float x, float y, float z);
void fn_80312378(float (*a)[4], float (*b)[4], float (*out)[4]);
extern const float lbl_804CDB1C, lbl_804CDAC0, lbl_804CDB20, lbl_804CDB24, lbl_804CDB08, lbl_804CDB14, lbl_804CDB18, lbl_804CDB28;
extern unsigned char lbl_804CDB0C, lbl_804CDB0D, lbl_804CDB0E;
typedef struct FE10Const800F98A4 {
    unsigned char pad0[0x48];
    FE10Vec800FD4DC eye;
    unsigned char pad54[0x84];
    FE10Vec800FD4DC dir;
    FE10Vec800FD4DC up;
    FE10Vec800FD4DC left;
    FE10Vec800FD4DC right;
} FE10Const800F98A4;
float fn_8031354C(FE10Vec800FD4DC *a, FE10Vec800FD4DC *b);
extern const unsigned char lbl_80367A58[];
void fn_80307F10(float (*mtx)[4], int, int);
extern double fn_80295A90(double);
#pragma cplusplus on
#pragma cplusplus reset
extern unsigned char lbl_803EC898[];
#pragma push
#pragma dont_inline off
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
extern void fn_800076E8(void *, void *, int);
extern void fn_803134C4(void *, void *);
extern float fn_8001EF30(float, float, float, float);
extern float lbl_804CDA88;
extern float lbl_804CDAE8;
unsigned long long fn_8017DA30(unsigned long long);
#pragma cplusplus on
#pragma cplusplus reset
extern unsigned char lbl_803EC898[];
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
extern float fn_801142F0(const void *, float, float);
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
extern float fn_8001EF30(float, float, float, float);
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
void fn_800F280C(unsigned char *c, int arg, float x, float y);
#pragma cplusplus reset
#pragma pop
void fn_800F280C(unsigned char *, int, float, float);
extern float lbl_804CDA60;
#pragma dont_inline on
#pragma dont_inline reset
extern void fn_800076E8(void *, void *, int);
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma push
#pragma dont_inline off
#pragma pop
void fn_800076E8(void *, void *, int);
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
extern void fn_8001E9E4(void *, void *);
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

void fn_800F98E4(void *obj, int a, int b, int alphaIn) {
    u8 *self = (u8 *)obj;
    float transform[3][4];
    float proj[3][4];
    float look[3][4];
    float rot[3][4];
    float trans[3][4];
    FE10Vec800FD4DC pb, sa, sb, d, n, nTemp, v, eyeTemp, targetTemp, eye, up, target;
    const FE10Const800F98A4 *constants = (const FE10Const800F98A4 *)lbl_80367A58;
    float x = *(float *)(self + 4);
    float y = *(float *)(self + 8);
    float z = *(float *)(self + 0xc);
    u8 *model = self + 0x28;
    u8 alpha = alphaIn * self[0x33] / 255;
    float dz, t, limit;
    float hx, hy, angle;

    dz = -(z - fn_801142F0(lbl_803EC898, x, y));
    if (dz > lbl_804CDB08) dz = lbl_804CDB08;
    t = fn_8001EF30(lbl_804CDAE8, lbl_804CDB14, lbl_804CDB08, dz);
    limit = lbl_804CDAD4 * (lbl_804CDB18 * (t * (lbl_804CDAD8 * (float)(self[0xc6] * lbl_804CA4AC))));
    if (lbl_804CDA88 == limit) return;
    if (a >= 0 && b >= 0) {
        fn_800076E8(&sa, model, a);
        d = sa;
        fn_800076E8(&sb, model, b);
        pb = sb;
        x = (d.x + pb.x) * lbl_804CDA60;
        y = (d.y + pb.y) * lbl_804CDA60;
        hx = x - d.x;
        hy = y - d.y;
        angle = lbl_804CDA88;
        if (lbl_804CDA88 != hx || lbl_804CDA88 != hy) {
            nTemp.z = 0;
            nTemp.x = (float)(int)(lbl_804CDB1C * hx);
            nTemp.y = (float)(int)(lbl_804CDB1C * hy);
            n = nTemp;
            v = constants->dir;
            fn_803134C4(&n, &n);
            angle = fn_8031354C(&v, &n);
            if (angle > lbl_804CDAE8) angle = lbl_804CDAE8;
            if (angle < lbl_804CDAC0) angle = lbl_804CDAC0;
            angle = (float)fn_80295A90(angle);
            if (hy < lbl_804CDA88) angle = angle * lbl_804CDAC0;
            fn_80312654(rot, 'z', -angle);
            v.x = hx; v.y = hy; v.z = 0;
            fn_80312DB4(rot, &v, &v);
            hx = (lbl_804CDB20 + v.x) * t;
            hy = (lbl_804CDB20 + v.y) * t;
            angle = lbl_804CDB24 * angle;
        }
        if (hx < limit) hx = limit;
        if (hy < limit) hy = limit;
        targetTemp.z = 0;
        targetTemp.x = x; targetTemp.y = y;
        eyeTemp = constants->eye;
        eyeTemp.x = x; eyeTemp.y = y;
        target = targetTemp;
        eye = eyeTemp;
        up = constants->up;
        if (lbl_804CDA88 != angle) {
            fn_80312654(rot, 'Z', lbl_804CDA8C * angle);
            fn_80312AC0(look, &eye, &up, &target);
            fn_80312D2C(proj, -hy, hy, -hx, hx, lbl_804CDA60, lbl_804CDA60, lbl_804CDA60, lbl_804CDA60);
            fn_80312378(proj, look, transform);
            fn_803128AC(trans, lbl_804CDA90, lbl_804CDA90, lbl_804CDA88);
            fn_80312378(rot, trans, rot);
            fn_803128AC(trans, lbl_804CDA60, lbl_804CDA60, lbl_804CDA88);
            fn_80312378(trans, rot, rot);
            fn_80312378(rot, transform, transform);
        } else {
            fn_80312AC0(look, &eye, &up, &target);
            fn_80312D2C(proj, -hy, hy, -hx, hx, lbl_804CDA60, lbl_804CDA60, lbl_804CDA60, lbl_804CDA60);
            fn_80312378(proj, look, transform);
        }
        if (fn_8017DA30(0x100)) {
            u8 col[4];
            FE10Vec800FD4DC e2, t2, u2;
            col[0] = lbl_804CDB0C; col[1] = lbl_804CDB0D; col[2] = lbl_804CDB0E; col[3] = alpha;
            e2 = constants->eye; t2.z = 0; t2.x = d.x; t2.y = d.y; e2.x = d.x; e2.y = d.y;
            u2 = constants->left;
            fn_80312AC0(look, &e2, &u2, &t2);
            fn_80312D2C(proj, lbl_804CDB28, lbl_804CDB20, lbl_804CDB28, lbl_804CDB20, lbl_804CDA60, lbl_804CDA60, lbl_804CDA60, lbl_804CDA60);
            fn_80312378(proj, look, transform);
            fn_80307F10(transform, 0x1e, 0);
            fn_80021F7C(0, 0, 0, 0x1e);
            fn_800F280C(col, 1, x, y);
            e2 = constants->eye; t2.z = 0; t2.x = pb.x; t2.y = pb.y; e2.x = pb.x; e2.y = pb.y;
            u2 = constants->right;
            fn_80312AC0(look, &e2, &u2, &t2);
            fn_80312D2C(proj, lbl_804CDB28, lbl_804CDB20, lbl_804CDB28, lbl_804CDB20, lbl_804CDA60, lbl_804CDA60, lbl_804CDA60, lbl_804CDA60);
            fn_80312378(proj, look, transform);
            fn_80307F10(transform, 0x1e, 0);
            fn_80021F7C(0, 0, 0, 0x1e);
            fn_800F280C(col, 1, x, y);
        }
    } else {
        if (*(u16 *)self & 2) {
            s8 idx = *(s8 *)(self + 0xc8);
            if (idx < 0) {
                fn_8001E9E4(self + 0x38, &v);
                v.z -= lbl_804CDA60;
            } else {
                fn_800076E8(&v, model, idx);
            }
        } else {
            v.x = x; v.y = y; v.z = z - lbl_804CDA60;
        }
    }
}
