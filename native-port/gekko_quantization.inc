#include "gekko_quantization.h"

__thread __UINT32_TYPE__ fe10_gqr[8];

void fe10_fastcast_init(void)
{
    for (unsigned int i = 2; i <= 5; ++i) {
        __UINT32_TYPE__ type = i + FE10_GQR_U8 - 2;
        fe10_gqr[i] = type | (type << 16);
    }
}

static float scale_factor(int exponent)
{
    if (exponent < 0)
        return 1.0f / (float)(1ull << -exponent);
    return (float)(1ull << exponent);
}

static int signed_scale(unsigned int halfword)
{
    int scale = (halfword >> 8) & 0x3f;
    return scale < 32 ? scale : scale - 64;
}

float fe10_psq_l(const void *source, unsigned int register_index)
{
    unsigned int load = fe10_gqr[register_index] >> 16;
    int data;
    switch (load & 7) {
    case FE10_GQR_FLOAT: {
        float value;
        __builtin_memcpy(&value, source, sizeof(value));
        return value;
    }
    case FE10_GQR_U8:
        data = *(const unsigned char *)source;
        break;
    case FE10_GQR_U16: {
        __UINT16_TYPE__ value;
        __builtin_memcpy(&value, source, sizeof(value));
        data = value;
        break;
    }
    case FE10_GQR_S8:
        data = *(const signed char *)source;
        break;
    case FE10_GQR_S16: {
        __INT16_TYPE__ value;
        __builtin_memcpy(&value, source, sizeof(value));
        data = value;
        break;
    }
    default:
        __builtin_trap();
    }
    return data * scale_factor(-signed_scale(load));
}

static int truncate_to_range(float value, int lower, int upper)
{
    /* Keep conversion to int in its defined range, including for non-finite
     * input. NaNs are not expected in the model data. */
    if (__builtin_isnan(value))
        return 0;
    if (value < lower)
        return lower;
    if (value > upper)
        return upper;
    return (int)value;
}

void fe10_psq_st(void *destination, float value, unsigned int register_index)
{
    unsigned int store = fe10_gqr[register_index];
    if ((store & 7) == FE10_GQR_FLOAT) {
        if (__builtin_fabsf(value) < __FLT_MIN__)
            value = __builtin_copysignf(0.0f, value);
        __builtin_memcpy(destination, &value, sizeof(value));
        return;
    }
    value *= scale_factor(signed_scale(store));
    switch (store & 7) {
    case FE10_GQR_U8:
        *(unsigned char *)destination = truncate_to_range(value, 0, 255);
        return;
    case FE10_GQR_U16: {
        __UINT16_TYPE__ result = truncate_to_range(value, 0, __UINT16_MAX__);
        __builtin_memcpy(destination, &result, sizeof(result));
        return;
    }
    case FE10_GQR_S8:
        *(signed char *)destination = truncate_to_range(value, -128, 127);
        return;
    case FE10_GQR_S16: {
        __INT16_TYPE__ result = truncate_to_range(value, -__INT16_MAX__ - 1, __INT16_MAX__);
        __builtin_memcpy(destination, &result, sizeof(result));
        return;
    }
    default:
        __builtin_trap();
    }
}
