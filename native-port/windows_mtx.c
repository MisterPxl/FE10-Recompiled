/* The SDK's matrix library (MTX, lib/petari/src/RVL_SDK/mtx and lib/wii-ipl/.../mtx): the console's functions
 * are paired-single assembly, which compiles to nothing outside CodeWarrior. These are plain C versions with
 * the semantics of the SDK's reference C versions (C_MTXIdentity, C_MTXMultVec, C_VECMag), under the names the
 * SDK and nw4r call (PSMTX...) and the game's DOL names. Only the functions the sound manager's path reaches
 * are here: the rest of MTX stays unresolved for the bench.
 *
 * The results are not compared to the console's: the paired-single code rounds its products and sums in its
 * own order.
 */
#include <math.h>

typedef float fe10_mtx[3][4];
typedef struct {
    float x, y, z;
} fe10_vec;

/* 80312318 */
void PSMTXIdentity(fe10_mtx m)
{
    for (int row = 0; row < 3; ++row)
        for (int column = 0; column < 4; ++column)
            m[row][column] = row == column ? 1.0f : 0.0f;
}
void fn_80312318(fe10_mtx m) { PSMTXIdentity(m); }

/* 80312DB4: dst = m * (src, 1); src and dst may be the same vector. */
void PSMTXMultVec(const fe10_mtx m, const fe10_vec *src, fe10_vec *dst)
{
    const fe10_vec v = *src;
    fe10_vec out;
    out.x = m[0][0] * v.x + m[0][1] * v.y + m[0][2] * v.z + m[0][3];
    out.y = m[1][0] * v.x + m[1][1] * v.y + m[1][2] * v.z + m[1][3];
    out.z = m[2][0] * v.x + m[2][1] * v.y + m[2][2] * v.z + m[2][3];
    *dst = out;
}
void fn_80312DB4(const fe10_mtx m, const fe10_vec *src, fe10_vec *dst) { PSMTXMultVec(m, src, dst); }

/* 80313508 */
float PSVECMag(const fe10_vec *v) { return sqrtf(v->x * v->x + v->y * v->y + v->z * v->z); }
float fn_80313508(const fe10_vec *v) { return PSVECMag(v); }
