#ifndef FE10_NATIVE_EVENT_PROC_H
#define FE10_NATIVE_EVENT_PROC_H

#include "proc_layout.h"

typedef int (*EvCond)(unsigned char *);

/* Payload of the process that runs an event selected by a predicate. Console offsets 0x30, 0x34, 0x38;
 * natively after the procedure header, pointers on 8 bytes. */
typedef struct EvProc {
    unsigned char pad0[FE10_PROC_PAYLOAD_OFFSET];
    unsigned char *cur;
    int kind;
    EvCond cond;
} EvProc;

#endif
