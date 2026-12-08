struct FE10SDKVec;
#pragma cplusplus on
#pragma cplusplus reset
void fn_800E4AD4(void *, float);
#pragma cplusplus on
#pragma cplusplus reset
float fn_80176A4C(float, float, float, float);
extern float lbl_804CD92C;
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma dont_inline off
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
void fn_800E49AC(void *, float);
#pragma cplusplus on
#pragma cplusplus reset
extern void fn_800620A8(void *, float, float);
extern unsigned char lbl_803CAB38[];
void *fn_800E3810(void *, void *);
void fn_800E48F0(void *, int, int);
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
extern unsigned char lbl_803CAB38[2440];
#pragma push
#pragma dont_inline off
#pragma pop
#pragma push
#pragma dont_inline off
#pragma pop
#pragma cplusplus reset
extern const unsigned char lbl_8036707C[524];
#pragma cplusplus on
#pragma cplusplus reset
extern void fn_800E4904(void *, int, void *);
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
void fn_800EA848(void *p);
float fn_80176A4C(float, float, float, float);
void fn_800EA894(void *);
extern float lbl_804CD988;

extern float PSVECMag(const struct FE10SDKVec *);
void fn_800EB048(signed char *self)
{
    void *update;
    void *draw;
    unsigned char *node;
    float angle;
    float len;
    float v[3] = {0};
    v[0] = (float)(self[0x7e] - self[0x7c]);
    v[1] = (float)(self[0x7f] - self[0x7d]);
    *(float *)(self + 0x8c) = len = PSVECMag((const struct FE10SDKVec *)v);
    *(short *)(self + 0x88) = 0;
    *(short *)(self + 0x8a) = (short)(lbl_804CD988 * len);
    if (*(short *)(self + 0x8a) <= 0) *(short *)(self + 0x8a) = 1;
    angle = fn_80176A4C(self[0x7c], self[0x7d], self[0x7e], self[0x7f]);
    draw = (void *)fn_800EA848;
    update = (void *)fn_800EA894;
    node = fn_800E3810((void *)(lbl_8036707C + 0x1ef), self);
    if (node) {
        fn_800E4904(node, 0, self);
        fn_800E48F0(node, 1, 0);
        *(void **)(*(unsigned char **)(node + 0x30) + 0x98) = draw;
        *(void **)(*(unsigned char **)(node + 0x30) + 0x9c) = update;
        *(unsigned int *)(*(unsigned char **)(node + 0x30) + 0x18) |= 0x901;
        fn_800E4AD4(node, lbl_804CD92C);
        fn_800E49AC(node, angle);
    }
    fn_800620A8(lbl_803CAB38, (float)self[0x7e], (float)self[0x7f]);
}
