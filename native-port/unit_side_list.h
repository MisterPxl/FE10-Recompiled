#ifndef FE10_NATIVE_UNIT_SIDE_LIST_H
#define FE10_NATIVE_UNIT_SIDE_LIST_H

struct Unit;

typedef struct Fe10UnitSide {
    struct Unit *head, *tail;
    unsigned int idx;
} Fe10UnitSide;

static inline unsigned int fe10_unit_side_index(const void *side)
{
    return ((const Fe10UnitSide *)side)->idx;
}

#ifdef __cplusplus
extern "C" {
#endif
void fn_8010DF10(Fe10UnitSide *list, int side);
void fn_8010E168(Fe10UnitSide *list, struct Unit *unit);
void fn_8010E27C(Fe10UnitSide *list, struct Unit *unit);
void fe10_native_reorder_side_units(void);
#ifdef __cplusplus
}
#endif

#endif
