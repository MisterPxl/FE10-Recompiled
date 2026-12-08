#ifndef FE10_NATIVE_PROC_LAYOUT_H
#define FE10_NATIVE_PROC_LAYOUT_H

/* The procedure header contains ten pointer fields and eight bytes of state. */
enum {
    FE10_PROC_PARENT_OFFSET = 6 * sizeof(void *),
    FE10_PROC_PAYLOAD_OFFSET = 10 * sizeof(void *) + 8
};

#endif
