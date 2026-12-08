#ifndef FE10_NATIVE_BONUS_PORTRAIT_H
#define FE10_NATIVE_BONUS_PORTRAIT_H

#include "proc_layout.h"

/* Prefix of the bonus screen state initialized by fn_801BCB08. */
typedef struct BonusPortraitFields {
    unsigned char pad0[4];
    int mode;
    short timer;
    unsigned char padA[6];
    int direction;
    unsigned char pad14[0x18];
    void *items[6];
    signed char *unit;
    void *portrait;
} BonusPortraitFields;

typedef void (*BonusPortraitCallback)(void *);

typedef struct BonusPortraitRequest {
    int mode;
    void *unit;
    BonusPortraitCallback callback;
    void *argument;
} BonusPortraitRequest;

typedef struct BonusPortraitStartProc {
    unsigned char header[FE10_PROC_PAYLOAD_OFFSET];
    BonusPortraitFields *page;
    BonusPortraitRequest request;
} BonusPortraitStartProc;

typedef struct BonusPortraitUnitProc {
    unsigned char header[FE10_PROC_PAYLOAD_OFFSET];
    void *unit;
} BonusPortraitUnitProc;

#ifdef __cplusplus
extern "C" {
#endif
BonusPortraitStartProc *fn_801C6D2C(void *unit, void *parent, int mode,
                                  BonusPortraitCallback callback, void *argument);
#ifdef __cplusplus
}
#endif

#endif
