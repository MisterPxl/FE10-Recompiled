#ifndef FE10_NATIVE_TEXT_DRAW_PROC_H
#define FE10_NATIVE_TEXT_DRAW_PROC_H

#include "proc_layout.h"

typedef void (*Fe10TextDrawCallback)(void *parent, void *draw);

typedef struct NativeTextDrawProc {
    unsigned char beforeParent[FE10_PROC_PARENT_OFFSET];
    void *parent;
    unsigned char afterParent[FE10_PROC_PAYLOAD_OFFSET - FE10_PROC_PARENT_OFFSET - sizeof(void *)];
    Fe10TextDrawCallback callback;
    __UINT32_TYPE__ wiiAddress;
} NativeTextDrawProc;

typedef char NativeTextDrawCallbackOffset[
    __builtin_offsetof(NativeTextDrawProc, callback) == FE10_PROC_PAYLOAD_OFFSET ? 1 : -1];

#ifdef __cplusplus
extern "C" {
#endif

void *fe10_native_register_draw(Fe10TextDrawCallback callback, void *parent);
void *fn_80177284(__UINT32_TYPE__ wiiAddress, void *parent);

#ifdef __cplusplus
}

extern "C++" {
template<typename Parent, void (*Callback)(Parent *)>
static void fe10_draw_parent(void *parent, void *) {
    Callback(static_cast<Parent *>(parent));
}

template<void (*Callback)()>
static void fe10_draw_no_args(void *, void *) {
    Callback();
}
}
#endif

#endif
