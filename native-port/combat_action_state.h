#ifndef FE10_NATIVE_COMBAT_ACTION_STATE_H
#define FE10_NATIVE_COMBAT_ACTION_STATE_H

struct Unit;
struct Inv;

typedef struct Pos8 {
    unsigned char x, y;
} Pos8;

/* Map command state, followed by its two path buffers. */
typedef struct CombatActionState {
    union {
        struct { struct Unit *unit, *unit2; };
        struct { struct Unit *unit, *unit2; } pair;
    };
    unsigned char pad8[4];
    union { unsigned char action, b0c; };
    union { unsigned char fd, padd; };
    union { unsigned char item; signed char itemIdx; };
    union {
        struct { unsigned char x0, y0; };
        unsigned char padf[2];
    };
    union {
        struct { unsigned char cx, cy; };
        struct { signed char x11, y12; };
    };
    union {
        struct { unsigned char x, y; };
        Pos8 pos13;
    };
    union { unsigned char f15, pad15; };
    union { unsigned char f16; signed char b16; };
    unsigned char pad17;
    union { int f18, i18; };
    union {
        int f1c;
        unsigned char pad1c[12];
    };
    union { unsigned char f28, b28; };
    union {
        struct {
            unsigned char path_padding[7];
            char buf30[0x80], bufB0[0x80];
        };
        unsigned char pad29[0x130 - 0x29];
    };
    /* The carried unit saved by actions 28/29 before they change its carrier. */
    struct Unit *carried;
} CombatActionState;

typedef struct CombatUnitVisitor {
    void *vt;
    struct Unit *unit;
} CombatUnitVisitor;

typedef struct CombatTileVisitor {
    void *vt;
    struct Unit *unit;
    unsigned char flags;
} CombatTileVisitor;

#ifdef __cplusplus
extern "C" {
#endif

struct Inv *fe10_combat_inventory_slot(struct Unit *unit, int item);
void *fe10_combat_item_data(struct Inv *slot);
void *fe10_combat_unit_person(struct Unit *unit);
struct Unit *fe10_combat_unit_partner(struct Unit *unit);
void fe10_combat_mark_target(void *layer, struct Unit *unit);
void fn_800482F8(CombatActionState *state, const unsigned char *mask);

#ifdef __cplusplus
}
#endif

#endif
