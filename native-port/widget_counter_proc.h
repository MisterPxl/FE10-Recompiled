#ifndef FE10_NATIVE_WIDGET_COUNTER_PROC_H
#define FE10_NATIVE_WIDGET_COUNTER_PROC_H

#include "proc_layout.h"

struct Proc;

typedef struct WidgetCounter {
    unsigned char header[FE10_PROC_PAYLOAD_OFFSET];
    int count;
} WidgetCounter;

typedef struct WidgetCounterChild {
    unsigned char header[FE10_PROC_PAYLOAD_OFFSET];
    WidgetCounter *owner;
} WidgetCounterChild;

#endif
