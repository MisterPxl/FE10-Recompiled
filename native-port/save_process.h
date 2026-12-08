#ifndef FE10_NATIVE_SAVE_PROCESS_H
#define FE10_NATIVE_SAVE_PROCESS_H

typedef struct NProc {
    unsigned char pad[0x54];
    void *buf;
    unsigned char pad58[8];
    void *cb;
} NProc;

#endif
