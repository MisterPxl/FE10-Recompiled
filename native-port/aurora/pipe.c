/* The immediate-mode primitives of the game. GXEnd is an empty inline function in the Wii SDK, so the game never
 * calls it, and Aurora refuses a GXBegin while the previous one is still open. Aurora takes the vertex count from
 * GXBegin and finds the end of the vertices without GXEnd: closing a primitive at the next GXBegin, or before the
 * frame is copied out or ended, leaves its FIFO unchanged. */
#include <stdbool.h>

#include <dolphin/gx.h>

#include <stdint.h>
#include <stdio.h>

static bool primitive_open;
static uint32_t begins;

void fe10_gx_close_primitive(void)
{
    if (!primitive_open)
        return;
    primitive_open = false;
    GXEnd();
}

uint32_t fe10_gx_begin_count(void)
{
    return begins;
}

/* GXBegin */
void fn_80304314(GXPrimitive type, GXVtxFmt format, u16 vertices)
{
    fe10_gx_close_primitive();
    ++begins;
    GXBegin(type, format, vertices);
    primitive_open = true;
}

/* GXSetTevKColor. Aurora indexes its constant colors by id without a check, and some callers still pass a
 * pointer where the id or the color goes (fn_8014348C.cpp, fallbacks fn_80141650 and fn_801420B0): an id out
 * of range is dropped and reported once rather than written past the table. */
void fn_80306EA0(GXTevKColorID id, GXColor color)
{
    static bool reported;
    if ((u32)id >= GX_MAX_KCOLOR) {
        if (!reported)
            fprintf(stderr, "fe10_aurora: GXSetTevKColor ignored, constant color id 0x%X out of range\n", (unsigned)id);
        reported = true;
        return;
    }
    GXSetTevKColor(id, color);
}
