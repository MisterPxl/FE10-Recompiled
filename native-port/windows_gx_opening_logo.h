#ifndef FE10_WINDOWS_GX_OPENING_LOGO_H
#define FE10_WINDOWS_GX_OPENING_LOGO_H

#include "proc_layout.h"

/* Payload of the E_OpeningLogo proc (script lbl_80387928): the logo palette and the cross-fade between its
 * textures. On the console it starts at 0x30 with a 4-byte palette pointer, so the console offsets of the
 * following fields are those of the comments plus 0x30.
 */
typedef struct OpeningLogoProc {
    unsigned char header[FE10_PROC_PAYLOAD_OFFSET];
    void *palette;             /* 0x00 TPL palette bound by fn_800068EC */
    int shown;                 /* 0x04 texture drawn underneath */
    int next;                  /* 0x08 texture faded in over it */
    unsigned int total_timer;  /* 0x0C frames before the proc ends */
    unsigned int switch_timer; /* 0x10 frames before the next texture */
    int fade_length;           /* 0x14 */
    int fade_left;             /* 0x18 */
} OpeningLogoProc;

#endif
