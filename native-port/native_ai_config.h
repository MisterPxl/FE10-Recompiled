#ifndef FE10_NATIVE_AI_CONFIG_H
#define FE10_NATIVE_AI_CONFIG_H

struct Unit;

typedef struct AiCfg {
    unsigned char b0;
    unsigned char b1;
    unsigned char flags;
    unsigned char pad3[5];
    int op;
    int padC;
    int res[5];
    struct Unit *order[0x80];
    struct Unit **cursor;
    int pass;
    unsigned char done;
    unsigned char pad22D[0x250 - 0x22D];
} AiCfg;

#endif
