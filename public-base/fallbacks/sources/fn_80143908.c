extern void DCFlushRange(void *, unsigned int);
void DCFlushRange(void *, unsigned int);
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
extern const float lbl_804CDFE0, lbl_804CDFD0, lbl_804CDFF4, lbl_804CDFF0;
extern unsigned int fn_8013B9A8(void);
#pragma push
#pragma inline_depth(3)
#pragma pop
#pragma use_lmw_stmw on
#pragma cplusplus on
#pragma cplusplus reset
#pragma use_lmw_stmw on
#pragma use_lmw_stmw reset
#pragma always_inline on
#pragma always_inline reset
#pragma use_lmw_stmw on
#pragma use_lmw_stmw reset
#pragma use_lmw_stmw on
#pragma use_lmw_stmw reset
#pragma dont_inline on
#pragma use_lmw_stmw on
#pragma use_lmw_stmw reset
#pragma dont_inline reset
#pragma dont_inline on
#pragma use_lmw_stmw on
#pragma push
#pragma pop
#pragma push
#pragma dont_inline off
#pragma scheduling on
#pragma pop
#pragma push
#pragma dont_inline off
#pragma pop
#pragma push
#pragma dont_inline off
#pragma pop
#pragma push
#pragma peephole on
#pragma pop
#define object ((unsigned char *)obj)
#undef object
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma push
#pragma inline_depth(3)
#pragma pop
#pragma scheduling on
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma dont_inline reset
#pragma push
#pragma scheduling on
#pragma peephole on
#pragma pop
#pragma push
#pragma scheduling on
#pragma peephole on
#pragma pop
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma push
#pragma dont_inline off
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma dont_inline off
#pragma pop
#pragma push
#pragma dont_inline on
#pragma push
#pragma opt_loop_invariants off
#pragma pop
#pragma dont_inline fn_8013B9A8
unsigned int fn_8013B9A8(void);
#pragma dont_inline on
#pragma push
#pragma pop
#pragma use_lmw_stmw on
#pragma use_lmw_stmw reset
#pragma dont_inline reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma use_lmw_stmw on
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma use_lmw_stmw on
#pragma push
#pragma dont_inline on
#pragma push
#pragma dont_inline on
#pragma pop
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma dont_inline off
#pragma cplusplus on
#pragma cplusplus reset
#pragma pop
#pragma dont_inline fn_8013B9A8
#pragma use_lmw_stmw on
#pragma use_lmw_stmw off
#pragma use_lmw_stmw reset
extern unsigned int fn_8013B9A8(void);
#pragma dont_inline fn_8013B9A8
#pragma push
#pragma dont_inline on
#pragma pop
#pragma push
#pragma dont_inline on
#pragma pop
extern float lbl_804CDFD4;
#pragma push
#pragma dont_inline off
#pragma pop
#pragma push
#pragma dont_inline off
#pragma pop
extern const float lbl_804CDFD0, lbl_804CDFF4;
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus reset
#pragma scheduling on
#pragma scheduling reset
#pragma dont_inline fn_8013B9A8
#pragma push
#pragma peephole off
#pragma push
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma dont_inline reset
#pragma global_optimizer reset
#pragma optimization_level reset
#pragma auto_inline reset
#pragma inline_depth reset
#pragma fp_contract reset
#pragma peephole reset
#pragma optimize_for_size reset
#pragma opt_propagation reset
#pragma opt_common_subs reset
#pragma opt_lifetimes reset
#pragma opt_dead_assignments reset
#pragma opt_strength_reduction reset
#pragma opt_loop_invariants reset
#pragma opt_unroll_loops reset
#pragma opt_dead_code reset
#pragma pop
#pragma pop
extern const float lbl_804CE02C, lbl_804CE030;
typedef struct FE10WaveGrid438C8 {
    unsigned char pad[0x48];
    unsigned char *front, *back;
    float *u, *v, *du, *dv;
} FE10WaveGrid438C8;

void fn_80143908(void *object)
{
    FE10WaveGrid438C8 *self = (FE10WaveGrid438C8 *)object;
    float previousU[1024], previousV[1024];
    unsigned char *context, *front, *back;
    int x, y;
    float scale, bias, dt;
    if (!self->front) return;
    context = (unsigned char *)fn_8013B9A8();
    if (!context) return;
    if (!context[0x63]) return;
    for (y = 0; y < 32; y++) {
        for (x = 0; x < 32; x++) {
            int i = x + y * 32;
            previousU[i] = self->u[i];
            previousV[i] = self->v[i];
        }
    }
    DCFlushRange(previousU, sizeof(previousU));
    DCFlushRange(previousV, sizeof(previousV));
    dt = lbl_804CDFD4 / (unsigned)context[0x63];
    for (y = 0; y < 32; y++) {
        for (x = 0; x < 32; x++) {
            int i = x + y * 32;
            float u = lbl_804CDFD0, v = u;
            int up = y - 1, down, left, right;
            if (up < 0) up = 31;
            down = y + 1;
            if (down > 31) down = 0;
            left = x - 1;
            if (left < 0) left = 31;
            right = x + 1;
            if (right > 31) right = 0;
            u = __fmadds(dt, previousU[x + up * 32], u);
            v = __fmadds(dt, previousV[x + up * 32], v);
            u = __fmadds(dt, previousU[right + y * 32], u);
            v = __fmadds(dt, previousV[right + y * 32], v);
            u = __fmadds(dt, previousU[left + y * 32], u);
            v = __fmadds(dt, previousV[left + y * 32], v);
            u = __fmadds(dt, previousU[x + down * 32], u);
            v = __fmadds(dt, previousV[x + down * 32], v);
            u = __fnmsubs(lbl_804CE02C, dt * previousU[i], u);
            v = __fnmsubs(lbl_804CE02C, dt * previousV[i], v);
            self->du[i] += u;
            self->dv[i] += v;
            {
                float velocity = self->du[i];
                self->u[i] = __fmadds(dt, velocity, self->u[i]);
            }
            {
                float velocity = self->dv[i];
                self->v[i] = __fmadds(dt, velocity, self->v[i]);
            }
            if (x == 0 || x == 31) self->u[i] = lbl_804CDFD0;
            if (y == 0 || y == 31) self->v[i] = lbl_804CDFD0;
        }
    }
    front = self->front;
    back = self->back;
    bias = lbl_804CDFD4;
    scale = lbl_804CE030;
    for (y = 0; y < 32; y++) {
        int row = ((y >> 2) << 7) + ((y & 3) << 2);
        for (x = 0; x < 32; x++) {
            int i = x + y * 32;
            int tileCol = ((x >> 2) << 4) + (x & 3);
            int tile = row + tileCol;
            unsigned char *pixel = back + tile * 2;
            int u = (int)(scale * (bias + self->u[i]));
            int v = (int)(scale * (bias + self->v[i]));
            pixel[0] = u;
            pixel[1] = v;
        }
    }
    DCFlushRange(back, 0x800);
    self->back = front;
    self->front = back;
}
