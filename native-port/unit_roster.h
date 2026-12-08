#ifndef FE10_NATIVE_UNIT_ROSTER_H
#define FE10_NATIVE_UNIT_ROSTER_H

#include "proc_layout.h"

/* Roster entry stored in a native array, together with the cached sort data. */
struct W2 { unsigned int a, b; };
struct LStat {
    W2 a;
    unsigned short hit;
    signed char atk, avo, crit, cavo;
    unsigned char rmax, rmin;
};
struct LEnt {
    unsigned char *u;
    void *h;
    void *w;
    LStat s;
};

/* Procedure payload: console offsets from 0x30, natively after the procedure header, pointers on 8 bytes. */
struct RosterView {
    unsigned char pad[FE10_PROC_PAYLOAD_OFFSET];
    void *x30;
    void *pages;
    LEnt *ents;
    void *tex;
    void *widgets[6];
    short rect[4];
    unsigned char x60, n, x62, x63, x64, x65, x66, x67;
    short x68, x6A;
    unsigned char x6C, x6D, x6E, x6F;
    unsigned int x70;
};

#endif
