extern const float lbl_804CE508, lbl_804CE50C, lbl_804CE510, lbl_804CE514;
#pragma cplusplus on
#pragma cplusplus reset
extern const unsigned char lbl_8036B4C8[];
extern float lbl_804CE418, lbl_804CE41C, lbl_804CE4AC, lbl_804CE4BC;
int fn_80007630(void *, const void *);
extern float lbl_804CE43C, lbl_804CE440, lbl_804CE418, lbl_804CE444, lbl_804CE448, lbl_804CE44C;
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
void DCFlushRange(void *, unsigned int);
extern const float lbl_804CE4E8;
extern const float lbl_8036B468[3];
extern const float lbl_804CE4E8, lbl_804CE454;
void *fn_800080B8(void *);
void fn_80312DB4(const void *, const void *, void *);
void fn_8017F4A0(void *, const void *, unsigned int);
#pragma push
#pragma fp_contract on

void fn_8017D428(unsigned char *self)
{
    float previousU[1024], previousV[1024];
    int col, row, joint;
    float centerFactor, zero;
    unsigned char *oldTexture, *texture;
    float textureBias, textureScale;

    joint = fn_80007630(*(void **)(self + 0x30), lbl_8036B4C8 + 0xc8);
    if (joint >= 0) {
        typedef struct { float x, y, z; } WavePosition;
        WavePosition point = *(const WavePosition *)lbl_8036B468;
        fn_80312DB4((unsigned char *)fn_800080B8(*(void **)(self + 0x30)) + joint * 48, &point, &point);
        *(int *)(self + 0x34) = (int)point.x;
        *(float *)(self + 0x38) = lbl_804CE508 * point.y;
        *(float *)(self + 0x3c) = point.z;
    }
    fn_8017F4A0(previousU, *(void **)(self + 0x40), sizeof(previousU));
    fn_8017F4A0(previousV, *(void **)(self + 0x44), sizeof(previousV));
    DCFlushRange(previousU, sizeof(previousU));
    DCFlushRange(previousV, sizeof(previousV));
    centerFactor = lbl_804CE454;
    zero = lbl_804CE418;

    for (row = 0; row < 32; row++) {
        for (col = 0; col < 32; col++) {
            float u = lbl_804CE418, v = u;
            int up = row - 1, down, left, right;
            int i = row * 32 + col;
            float dt, centerU, centerV;
            if (up < 0) up = 31;
            down = row + 1;
            if (down > 31) down = 0;
            left = col - 1;
            if (left < 0) left = 31;
            right = col + 1;
            if (right > 31) right = 0;
            dt = *(float *)(self + 0x3c);
            u = __fmadds(dt, previousU[up * 32 + col], u);
            v = __fmadds(dt, previousV[up * 32 + col], v);
            u = __fmadds(dt, previousU[row * 32 + right], u);
            centerU = dt * previousU[i];
            u = __fmadds(dt, previousU[row * 32 + left], u);
            v = __fmadds(dt, previousV[row * 32 + right], v);
            u = __fmadds(dt, previousU[down * 32 + col], u);
            v = __fmadds(dt, previousV[row * 32 + left], v);
            centerV = dt * previousV[i];
            v = __fmadds(dt, previousV[down * 32 + col], v);
            ((float *)*(void **)(self + 0x48))[i] += __fnmsubs(centerFactor, centerU, u);
            ((float *)*(void **)(self + 0x4c))[i] += __fnmsubs(centerFactor, centerV, v);
            ((float *)*(void **)(self + 0x40))[i] =
                __fmadds(*(float *)(self + 0x3c), ((float *)*(void **)(self + 0x48))[i],
                         ((float *)*(void **)(self + 0x40))[i]);
            ((float *)*(void **)(self + 0x44))[i] =
                __fmadds(*(float *)(self + 0x3c), ((float *)*(void **)(self + 0x4c))[i],
                         ((float *)*(void **)(self + 0x44))[i]);
            if (col == 0 || col == 31) ((float *)*(void **)(self + 0x40))[i] = zero;
            if (row == 0 || row == 31) ((float *)*(void **)(self + 0x44))[i] = zero;
        }
    }

    oldTexture = *(unsigned char **)(self + 0x58);
    texture = *(unsigned char **)(self + 0x5c);
    textureBias = lbl_804CE41C;
    textureScale = lbl_804CE4E8;
    for (row = 0; row < 32; row++) {
        int tileRow = (row & ~3) * 32 + (row & 3) * 4;
        col = 0;
        while (col < 32) {
            int tile = tileRow + ((col & ~3) * 4 + (col & 3));
            int i = row * 32 + col;
            int u = (int)(textureScale * (textureBias + ((float *)*(void **)(self + 0x40))[i]));
            int v = (int)(textureScale * (textureBias + ((float *)*(void **)(self + 0x44))[i]));
            unsigned char *pixel = texture + tile * 2;
            col++;
            pixel[0] = u;
            pixel[1] = v;
            i = row * 32 + col;
            tile = tileRow + ((col & ~3) * 4 + (col & 3));
            u = (int)(textureScale * (textureBias + ((float *)*(void **)(self + 0x40))[i]));
            v = (int)(textureScale * (textureBias + ((float *)*(void **)(self + 0x44))[i]));
            col++;
            pixel[0] = u;
            pixel[1] = v;
        }
    }
    DCFlushRange(texture, 0x800);
    *(unsigned char **)(self + 0x5c) = oldTexture;
    *(unsigned char **)(self + 0x58) = texture;
}
