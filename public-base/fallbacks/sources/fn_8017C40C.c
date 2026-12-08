void fn_80313484(const float *, const float *, float *);
float fn_80313508(const float *);
extern float lbl_804CE428;
extern unsigned char lbl_803B7878[];
extern const float lbl_804CE4A0, lbl_804CE4C8, lbl_804CE4EC, lbl_804CE4F0, lbl_804CE4F4, lbl_804CE4F8, lbl_804CE4FC;
void *fn_800078E4(void *, int);
void *fn_8000DD0C(void *, void *, float *, float);
void fn_80011B90(int, float *, float *);
#pragma cplusplus on
#pragma cplusplus reset
extern signed char lbl_804CB8CA;
extern void *lbl_804CB8CC;
extern const unsigned char lbl_8036B4C8[];
extern float lbl_804CE418, lbl_804CE41C, lbl_804CE4AC, lbl_804CE4BC;
int fn_80007630(void *, const void *);
extern float lbl_804CE43C, lbl_804CE440, lbl_804CE418, lbl_804CE444, lbl_804CE448, lbl_804CE44C;
typedef struct Fe10V3_80178078 { float x, y, z; } Fe10V3_80178078;
Fe10V3_80178078 fn_800076E8(void *, int);
#pragma cplusplus on
#pragma cplusplus reset
extern float lbl_804CE418, lbl_804CE41C;
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma fp_contract on
#pragma push
#pragma global_optimizer off
#pragma use_lmw_stmw on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
void fn_80313484(const float *, const float *, float *);
float fn_80313508(const float *);
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma optimization_level 3
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma optimization_level 3
#pragma pop
void fn_8017F464(void *, unsigned int, unsigned int);
extern const float lbl_804CE4E8;

void fn_8017C40C(void *obj) {
    Fe10V3_80178078 bone;
    float pos[3];
    float tmp[3];
    float colB[32];
    float rowA[32];
    float anim[44];
    float sx, sy, scale, ox, oy, step, radius;
    int idx, i, j;
    idx = fn_80007630(obj, lbl_8036B4C8 + 0xc3);
    if (idx >= 0 && lbl_804CB8CA != 0) {
    fn_8000DD0C(obj, fn_800078E4(obj, idx), anim, lbl_804CE428);
    radius = lbl_804CE4A0 * anim[2];
    sx = lbl_804CE4E8 * anim[0];
    sy = lbl_804CE4E8 * anim[1];
    scale = lbl_804CE418;
    if (scale == radius) {
    } else scale = lbl_804CE41C / radius;
    ox = lbl_804CE4C8 * (lbl_804CE4EC * anim[3]);
    oy = lbl_804CE4C8 * (lbl_804CE4EC * anim[4]);
    step = (lbl_804CE4C8 * (lbl_804CE4EC * anim[5])) * lbl_804CE4F0;
    if (lbl_804CE418 == sx && lbl_804CE418 == sy) {
        fn_8017F464(lbl_804CB8CC, 0x80808080, 0x800);
    } else {
    *(Fe10V3_80178078 *)pos = fn_800076E8(obj, idx);
    fn_80011B90(0, pos, pos);
    pos[2] = lbl_804CE418;
    for (i = 0; i < 32; i++) rowA[i] = (float)(i * 0x1c0 / 32);
    for (i = 0; i < 32; i++) colB[i] = (float)(i * 0x260 / 32);
    for (i = 0; i < 32; i++) {
        for (j = 0; j < 32; j++) {
            float fi = (float)i * step + ox;
            float fj = (float)j * step + oy;
            int o = (((i >> 2) << 7) + ((i & 3) << 2) + ((j >> 2) << 4) + (j & 3)) << 1;
            float k = lbl_804CE41C;
            if (radius >= lbl_804CE418) {
                tmp[0] = colB[j]; tmp[1] = rowA[i]; tmp[2] = 0;
                fn_80313484(pos, tmp, tmp);
                k = scale * (radius - fn_80313508(tmp));
            }
            if (k < lbl_804CE418) {
                ((unsigned char *)lbl_804CB8CC)[o] = 0x80;
                ((unsigned char *)lbl_804CB8CC)[o + 1] = 0x80;
            } else {
                float a = k * (sx * (lbl_804CE4F4 * ((short *)lbl_803B7878)[(unsigned int)(lbl_804CE4F8 * fi) & 0x3fff]));
                float b = k * (sy * (lbl_804CE4F4 * ((short *)lbl_803B7878)[(unsigned int)(lbl_804CE4F8 * fj) & 0x3fff]));
                ((unsigned char *)lbl_804CB8CC)[o] = (int)(lbl_804CE4FC + a);
                ((unsigned char *)lbl_804CB8CC)[o + 1] = (int)(lbl_804CE4FC + b);
            }
        }
    }
    for (i = 0; i < 32; i++) {
        int t = ((i >> 2) << 7) + ((i & 3) << 2);
        ((unsigned char *)lbl_804CB8CC)[t * 2 + 1] = 0x80;
        ((unsigned char *)lbl_804CB8CC)[(t + 0x73) * 2 + 1] = 0x80;
    }
    for (j = 0; j < 32; j++) {
        int t = ((j >> 2) << 4) + (j & 3);
        ((unsigned char *)lbl_804CB8CC)[t * 2] = 0x80;
        ((unsigned char *)lbl_804CB8CC)[(t + 0x38c) * 2] = 0x80;
    }
    }
    }
}
