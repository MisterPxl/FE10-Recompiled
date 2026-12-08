#ifndef FE10_NATIVE_PRIM2D_QUEUE_STORAGE_H
#define FE10_NATIVE_PRIM2D_QUEUE_STORAGE_H

#include "prim2d_queue.h"

struct Mat8 { u32 w[8]; };
struct Col3 { u32 w[3]; };

struct GState {
    GState* self;
    u32 size;
    u8* cursor;
    u8* list;
    int v10;
    int v14;
    u32 v18;
    u8 pad1C[4];
    u16 flags;
    u8 alpha;
    u8 v23;
    u8 v24;
    u8 pad25[3];
    f32 time;
    int v2C;
    int v30;
    Mat8 mat;
    Col3 color;
    f32 m60[12];
    s16 nodeCount;
    s16 commandCount;
    f32 v94;
    f32 v98;
    f32 v9C;
    f32 vA0;
    u32 tick;
    u8 mode;
    u8 vA9;
};

typedef char Prim2dStateKeySize[
    __builtin_offsetof(GState, nodeCount) - __builtin_offsetof(GState, flags) == 0x70 ? 1 : -1];

extern "C" GState* lbl_804CB5C0;

// Links are offsets into the arena so the adjacent command fields keep their Wii widths.
static inline u8* prim2d_link_load(const void* slot) {
    u32 offset;
    __builtin_memcpy(&offset, slot, sizeof(offset));
    return offset ? (u8*)lbl_804CB5C0->self + offset : 0;
}

static inline void prim2d_link_store(void* slot, u8* target) {
    u32 offset = target ? (u32)(target - (u8*)lbl_804CB5C0->self) : 0;
    __builtin_memcpy(slot, &offset, sizeof(offset));
}

template<typename Callback>
struct Prim2dCallbackPayload {
    Callback callback;
    void* argument;
};

template<typename Callback>
static inline void prim2d_callback_store(u8* command, Callback callback, void* argument) {
    Prim2dCallbackPayload<Callback> payload = {callback, argument};
    __builtin_memcpy(command + 0x10, &payload, sizeof(payload));
}

template<typename Callback>
static inline Prim2dCallbackPayload<Callback> prim2d_callback_load(const void* command) {
    Prim2dCallbackPayload<Callback> payload;
    __builtin_memcpy(&payload, (const u8*)command + 0x10, sizeof(payload));
    return payload;
}

#endif
