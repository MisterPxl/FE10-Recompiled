#include "camera_ring_proc.h"

struct Map;
extern struct Map lbl_803EC898;
extern const float lbl_804CD860;
void fn_8013E7FC(void);
void fn_8013EE5C(int, int, fe10_rgba);
void fn_80021BA4(int, int, int, int);
float fn_8001EF44(int, int, float, float);
int fn_8028DB44(int);
int fn_80117A0C(struct Map*, signed char, signed char);
void* fn_801181E8(struct Map*, signed char, signed char);
void fn_80011838(int);

void fn_800D6D10(CameraRingProc* ring)
{
    fn_8013E7FC();
    fn_80021BA4(1, 4, 5, 0);
    fe10_rgba color = ring->color;
    color.a = (unsigned char)fn_8001EF44(ring->duration, ring->frame, lbl_804CD860, color.a);
    const int radius = ring->radius;
    for (int y = ring->y - radius; y <= ring->y + radius; ++y) {
        for (int x = ring->x - radius; x <= ring->x + radius; ++x) {
            if (fn_8028DB44(y - ring->y) + fn_8028DB44(x - ring->x) > radius) continue;
            if (fn_80117A0C(&lbl_803EC898, (signed char)x, (signed char)y)) continue;
            const unsigned char* tile = fn_801181E8(&lbl_803EC898, (signed char)x, (signed char)y);
            const unsigned char* attributes = tile ? fe10_p32(fe10_ld32(tile + 8)) : 0;
            if (attributes && !(attributes[7] & 1)) fn_8013EE5C(x, y, color);
        }
    }
    fn_80011838(-1);
}
