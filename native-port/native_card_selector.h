#ifndef FE10_NATIVE_CARD_SELECTOR_H
#define FE10_NATIVE_CARD_SELECTOR_H

#include "native_widget_group_layout.h"
#include "proc_layout.h"

struct NativeCard;

struct NativeCardDrawRequest {
    NativeCard* card;
    float angle;
};

struct NativeCard {
    WF widget;
    signed char reward;
    float angle;
    NativeCardDrawRequest* draw_request;
};

struct NativeCardSelector {
    enum { count = 5 };
    G40 group;
    NativeCard* cards[count];
    unsigned char active;
    signed char reward;
    unsigned char rng_state[6];
    unsigned char show_cursor;
    unsigned char pad;
    short selected, cursor_x, cursor_y;

    NativeCard* selected_card() const {
        return selected >= 0 && selected < count ? cards[selected] : 0;
    }
};

struct NativeCardWaitHeader {
    unsigned char links[10 * sizeof(void*)];
    short sleep;
    unsigned char state[6];
};

typedef char NativeCardProcPayloadOffset[sizeof(NativeCardWaitHeader) == FE10_PROC_PAYLOAD_OFFSET ? 1 : -1];

struct NativeCardTurnProc {
    NativeCardWaitHeader proc;
    signed char mode;
    int duration;
    float begin, end;
    NativeCard* card;
};

struct NativeCardRollProc {
    NativeCardWaitHeader proc;
    unsigned char mode;
    signed char cursor, skip;
    void* scene;
    NativeCardSelector* selector;
};

extern "C" void fn_8021C278(NativeCard*, signed char mode, int duration, void* scene, int blocking);

#endif
