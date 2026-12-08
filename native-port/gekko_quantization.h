#ifndef FE10_NATIVE_GEKKO_QUANTIZATION_H
#define FE10_NATIVE_GEKKO_QUANTIZATION_H

#ifdef __cplusplus
extern "C" {
#endif

enum Fe10GqrType {
    FE10_GQR_FLOAT = 0,
    FE10_GQR_U8 = 4,
    FE10_GQR_U16 = 5,
    FE10_GQR_S8 = 6,
    FE10_GQR_S16 = 7,
};

extern __thread __UINT32_TYPE__ fe10_gqr[8];

void fe10_fastcast_init(void);

/* The scalar W=1 forms, operating on host-order runtime values. */
float fe10_psq_l(const void *source, unsigned int register_index);
void fe10_psq_st(void *destination, float value, unsigned int register_index);

#ifdef __cplusplus
}
#endif

#endif
