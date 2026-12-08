/* The SDK's 4x4 matrix functions (MTX44), which aurora::mtx does not have. The console's PSMTX44 versions are
 * paired-single assembly; these follow the semantics of the SDK's reference C versions (C_MTX44*). Products and
 * sums are rounded in C order, not in the paired-single order of the console. */
#include <dolphin/mtx.h>

#include <math.h>
#include <string.h>

/* PSMTX44Copy */
void fn_80312FE0(const Mtx44 src, Mtx44 dst)
{
    if (src != dst)
        memcpy(dst, src, sizeof(Mtx44));
}

/* PSMTX44Concat: ab = a * b; ab may be a or b. */
void fn_80313024(const Mtx44 a, const Mtx44 b, Mtx44 ab)
{
    Mtx44 product;
    for (int row = 0; row < 4; ++row)
        for (int column = 0; column < 4; ++column)
            product[row][column] = a[row][0] * b[0][column] + a[row][1] * b[1][column] +
                                   a[row][2] * b[2][column] + a[row][3] * b[3][column];
    memcpy(ab, product, sizeof(Mtx44));
}

/* C_MTX44Inverse: Gauss-Jordan elimination with partial pivoting. Returns 0, leaving inv unchanged, when the
 * matrix is singular. */
u32 fn_80313128(const Mtx44 src, Mtx44 inv)
{
    Mtx44 work;
    Mtx44 result;
    memcpy(work, src, sizeof(Mtx44));
    for (int row = 0; row < 4; ++row)
        for (int column = 0; column < 4; ++column)
            result[row][column] = row == column ? 1.0f : 0.0f;
    for (int column = 0; column < 4; ++column) {
        int pivot = column;
        float largest = fabsf(work[column][column]);
        for (int row = column + 1; row < 4; ++row) {
            const float candidate = fabsf(work[row][column]);
            if (candidate > largest) {
                largest = candidate;
                pivot = row;
            }
        }
        if (largest == 0.0f)
            return 0;
        if (pivot != column) {
            float swap[4];
            memcpy(swap, work[column], sizeof(swap));
            memcpy(work[column], work[pivot], sizeof(swap));
            memcpy(work[pivot], swap, sizeof(swap));
            memcpy(swap, result[column], sizeof(swap));
            memcpy(result[column], result[pivot], sizeof(swap));
            memcpy(result[pivot], swap, sizeof(swap));
        }
        const float scale = 1.0f / work[column][column];
        for (int k = 0; k < 4; ++k) {
            work[column][k] *= scale;
            result[column][k] *= scale;
        }
        for (int row = 0; row < 4; ++row) {
            if (row == column)
                continue;
            const float factor = work[row][column];
            for (int k = 0; k < 4; ++k) {
                work[row][k] -= factor * work[column][k];
                result[row][k] -= factor * result[column][k];
            }
        }
    }
    memcpy(inv, result, sizeof(Mtx44));
    return 1;
}

/* PSMTX44MultVec: dst = m * (src, 1), divided by the resulting w; src and dst may be the same vector. */
void fn_803133E8(const Mtx44 m, const Vec *src, Vec *dst)
{
    const Vec v = *src;
    const float w = 1.0f / (m[3][0] * v.x + m[3][1] * v.y + m[3][2] * v.z + m[3][3]);
    dst->x = (m[0][0] * v.x + m[0][1] * v.y + m[0][2] * v.z + m[0][3]) * w;
    dst->y = (m[1][0] * v.x + m[1][1] * v.y + m[1][2] * v.z + m[1][3]) * w;
    dst->z = (m[2][0] * v.x + m[2][1] * v.y + m[2][2] * v.z + m[2][3]) * w;
}
