/* fn_80223900: exact. Screen position of the cursor cell in a grid widget: fn_801E7990 with its fields 4 bytes
 * further (rI_801DD7D4/fn_801E7990.cpp), written the same way. Checked with tools/check_func.py against both
 * revisions. */
#include "game/rI_801DD7D4/types.h"
struct Pt { s16 x, y; };
extern "C" Pt* fn_801E2204(void*, Pt*, Pt*);
struct W { virtual void v08(); virtual void v0C(); virtual void v10(); virtual void v14(); virtual void v18(); virtual void v1C(); virtual void v20(); virtual void v24(); virtual void v28(); virtual void v2C(); virtual void v30(); virtual void v34(); virtual void v38(); virtual void v3C(); virtual void v40(); virtual int v44();
  u8 p4[0x1a]; s16 x1e, x20; u8 p22[0x34]; s16 x56; u8 p58[6]; s16 x5e, x60, x62; };
extern "C" Pt fn_80223900(W* o) {
    Pt out;
    Pt p;
    s16 cols;
    s16 cur;
    s16 top;
    s16 h;
    int q;
    int w;
    s16 x;
    s16 y;
    w = o->v44();
    {
    cols = o->x60;
    cur = o->x56;
    top = o->x5e;
    h = o->x62;
    { int m = w * (s16)(cur % cols); x = m + o->x1e; }
    q = cur / cols;
    { s16 d = (s16)q - top; d = (s16)(int)d; int m2 = h * d; y = m2 + o->x20; }
    }
    p.x = x;
    p.y = y;
    return *fn_801E2204(o, &out, &p);
}
