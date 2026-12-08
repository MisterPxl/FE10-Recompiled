#ifndef FE10_NATIVE_RANGE_MAP_UNIT_H
#define FE10_NATIVE_RANGE_MAP_UNIT_H

#include "game/rH_80112B48/unit.h"

/* A range callback receives a live roster entry, indexed by UnitGet. */
typedef Unit MapUnit;

static inline MapUnit* fe10_range_carried_unit(const MapUnit* unit)
{
    return (MapUnit*)unit->actor;
}

#endif
