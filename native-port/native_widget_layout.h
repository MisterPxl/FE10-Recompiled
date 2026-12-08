#ifndef FE10_NATIVE_WIDGET_LAYOUT_H
#define FE10_NATIVE_WIDGET_LAYOUT_H

struct WF {
    void* vt;
    int rc;
    short id, x0, y0, x1, y1, ix0, iy0, ix1, iy1;
    short a1a, a1c, tx, ty;
    unsigned char c[4];
    short a26, a28;
    float sx, sy, sz;
    unsigned int flags;
    void* a3c;
};

#endif
