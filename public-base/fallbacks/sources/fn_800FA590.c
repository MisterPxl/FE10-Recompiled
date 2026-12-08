#ifndef COMMON_H
typedef signed char s8;
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned long u32;
#endif
#pragma cplusplus on
#pragma cplusplus reset
extern unsigned int fn_80011E28(void), fn_80011EB4(void), fn_80011F38(void), fn_8017FA1C(void);
extern void fn_80021F7C(int, int, int, int);
#pragma cplusplus on
#pragma cplusplus reset
typedef struct FE10Vec800FD4DC { float x, y, z; } FE10Vec800FD4DC;
void fn_80312654(float (*mtx)[4], char axis, float rad);
extern float lbl_804CDA60;
extern const float lbl_804CDA90;
void fn_80312AC0(void *, const void *, const void *, const void *);
void fn_80312D2C(void *, float, float, float, float, float, float, float, float);
extern const float lbl_804CDA8C, lbl_804CDAD4, lbl_804CDAD8, lbl_804CDADC;
void fn_803128AC(float (*mtx)[4], float x, float y, float z);
void fn_80312378(float (*a)[4], float (*b)[4], float (*out)[4]);
extern const unsigned char lbl_80367A58[];
void fn_80307F10(float (*mtx)[4], int, int);
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma dont_inline off
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
extern void fn_800076E8(void *, void *, int);
extern float lbl_804CDA88;
#pragma cplusplus on
#pragma cplusplus reset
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
typedef struct FE10ProjectionData {
    u8 pad0[0x48];
    FE10Vec800FD4DC eye;
    u8 pad54[0xc4];
    u8 palette[4][4];
    FE10Vec800FD4DC up;
} FE10ProjectionData;
typedef union FE10ProjectionColor {
    u8 channels[4];
    u32 packed;
} FE10ProjectionColor;
extern const u8 lbl_80367A58[];
void fn_80307F10(float (*mtx)[4], int, int);
void fn_800F3050(int, u8*, int, float, float);

void fn_800FA590(u8* effect, int layer) {
    float transform[3][4];
    float translation[3][4];
    float rotation[3][4];
    float look[3][4];
    float projection[3][4];
    FE10Vec800FD4DC pos;
    u8 palette[4][4];
    FE10Vec800FD4DC sample;
    FE10Vec800FD4DC eyeTemp;
    const u8 (*colors)[4];
    float x = *(float*)(effect + 4);
    float y = *(float*)(effect + 8);
    float size, angle;
    u8 alpha;
    const FE10ProjectionData* constants = (const FE10ProjectionData*)lbl_80367A58;
    int mode;
    int i;

    if (*(u16*)effect & 0x400) {
        s8 index = *(s8*)(effect + 0xc8);
        if (index >= 0) {
            fn_800076E8(&sample, effect + 0x28, index);
            pos = sample;
            x = pos.x;
            y = pos.y;
        }
    }

    angle = (float)(*(u16*)(effect + 2) + 180);
    size = lbl_804CDA60;
    fn_8017FA1C();
    {
    FE10Vec800FD4DC targetTemp = {0, 0, 0};
    FE10Vec800FD4DC up, eye, target;
    FE10ProjectionColor color;
    alpha = effect[0x33];
    eyeTemp = constants->eye;
    targetTemp.x = x;
    targetTemp.y = y;
    eyeTemp.x = x;
    eyeTemp.y = y;
    target = targetTemp;
    eye = eyeTemp;
    up = constants->up;

    if (lbl_804CDA88 != angle) {
        fn_80312654(rotation, 'Z', lbl_804CDA8C * angle);
        fn_80312AC0(look, &eye, &up, &target);
        fn_80312D2C(projection, -size, size, -size, size,
                        lbl_804CDA60, lbl_804CDA60, lbl_804CDA60, lbl_804CDA60);
        fn_80312378(projection, look, transform);
        fn_803128AC(translation, lbl_804CDA90, lbl_804CDA90, lbl_804CDA88);
        fn_80312378(rotation, translation, rotation);
        fn_803128AC(translation, lbl_804CDA60, lbl_804CDA60, lbl_804CDA88);
        fn_80312378(translation, rotation, rotation);
        fn_80312378(rotation, transform, transform);
    } else {
        fn_80312AC0(look, &eye, &up, &target);
        fn_80312D2C(projection, -size, size, -size, size,
                        lbl_804CDA60, lbl_804CDA60, lbl_804CDA60, lbl_804CDA60);
        fn_80312378(projection, look, transform);
    }

    fn_80307F10(transform, 0x1e, 0);
    fn_80021F7C(0, 0, 0, 0x1e);

    colors = constants->palette;
    for (i = 0; i < 4; i++) {
        palette[i][0] = colors[i][0];
        palette[i][1] = colors[i][1];
        palette[i][2] = colors[i][2];
        palette[i][3] = colors[i][3];
    }
    for (i = 0; i < 4; i++) palette[i][3] = alpha;
    mode = (*(u8**)(effect + 0xf4))[8];
    switch (mode) {
    case 0:
        color.channels[0] = palette[0][0]; color.channels[1] = palette[0][1]; color.channels[2] = palette[0][2]; color.channels[3] = palette[0][3];
        break;
    case 1:
        color.channels[0] = palette[1][0]; color.channels[1] = palette[1][1]; color.channels[2] = palette[1][2]; color.channels[3] = palette[1][3];
        break;
    case 2:
        color.channels[0] = palette[2][0]; color.channels[1] = palette[2][1]; color.channels[2] = palette[2][2]; color.channels[3] = palette[2][3];
        break;
    case 3:
        color.channels[0] = palette[3][0]; color.channels[1] = palette[3][1]; color.channels[2] = palette[3][2]; color.channels[3] = palette[3][3];
        break;
    }

    if (*(u32*)(effect + 0x10c) & 1) {
        color.channels[0] /= 2;
        color.channels[1] /= 2;
        color.channels[2] /= 2;
    }
    if (layer < 0) {
        u32 drawColor = color.packed;
        fn_800F280C((u8*)&drawColor, 0, x, y);
    } else {
        u32 drawColor = color.packed;
        fn_800F3050(layer, (u8*)&drawColor, 0, x, y);
    }
    }
}
