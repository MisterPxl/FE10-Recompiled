#ifndef FE10_NATIVE_EVENT_SCRIPT_PROC_H
#define FE10_NATIVE_EVENT_SCRIPT_PROC_H

#include "proc_layout.h"

/* Payload of the process that runs a named event script. Console offsets 0x30, 0x50, 0x54, 0x58; natively
 * after the procedure header, pointers on 8 bytes. */
typedef struct EventScriptProc {
    unsigned char pad[FE10_PROC_PAYLOAD_OFFSET];
    char name[0x20];
    unsigned char *script;
    void *vm;
    unsigned char pending;
} EventScriptProc;

#endif
