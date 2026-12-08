#include <chrono>

#include "actor_layout.h"
#include "actor_material.h"
#include "native_item_slot_storage.h"

extern "C" {
extern const GColor lbl_804CDC08;
unsigned int fn_80011E28();
void fn_80013C54(GActor *, void *, void *, GMaterial *, void *);
void fn_800140A0(GActor *, void *);
void fn_80013CF0(GActor *, void *, GMaterial *);
int fn_800125A8(GActor *, void *, void *, GMaterial *);
void fn_80021CB4(unsigned int, unsigned int, unsigned int, unsigned int);
void fn_80021EF8(unsigned int, unsigned int);
float fn_8001EF44(int, int, float, float);

void fn_8010830C(GActor *actor, void *drawContext, GMaterial *material, void *resource)
{
    const NativeItemSlot *slot = actor->x88;
    if (material->nLayers != 0) {
        fn_80013C54(actor, nullptr, drawContext, material, resource);
    } else {
        unsigned int stage = fn_80011E28();
        fn_80021CB4(stage, 0xff, 0xff, 4);
        fn_80021EF8(stage, 4);
    }

    GColor color = lbl_804CDC08;
    if (slot != nullptr) {
        // NativeItemSlot widens only the leading item pointer. The tail keeps
        // the flag and RGBA bytes at their original offsets from the uses byte.
        if (slot->rest[0] & 0x20)
            __builtin_memcpy(&color, slot->rest + (0x22 - 5), sizeof(color));
    } else {
        using namespace std::chrono;
        const int period = 1000;
        const int phase = duration_cast<milliseconds>(steady_clock::now().time_since_epoch()).count() % period;
        color.r = static_cast<unsigned char>(fn_8001EF44(period, phase, 0.0f, 255.0f));
        color.g = color.b = 0x80;
    }

    GColor saved = actor->color;
    actor->color.r = color.r;
    actor->color.g = color.g;
    actor->color.b = color.b;
    fn_800140A0(actor, drawContext);
    fn_80013CF0(actor, drawContext, material);
    fn_800125A8(actor, nullptr, drawContext, material);
    actor->color = saved;
}
}
