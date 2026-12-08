#ifndef FE10_NATIVE_SKILL_PANEL_H
#define FE10_NATIVE_SKILL_PANEL_H

#include "game/rH_80112B48/unit.h"

struct NativeSkillPanel {
    unsigned char beforeCursor[0x50];
    short cursor;
    unsigned char beforeUnit[0xA];
    Unit* unit;
};

struct NativeSkillSlot {
    FE10_P32(unsigned char) item;
    unsigned char uses;
    unsigned char flags;
};

typedef char NativeSkillSlotSize[sizeof(NativeSkillSlot) == 8 ? 1 : -1];

static inline NativeSkillSlot* native_visible_skill(Unit* unit, int index) {
    if (!unit || index < 0) return 0;
    NativeSkillSlot* slots = reinterpret_cast<NativeSkillSlot*>(unit->skills);
    for (unsigned int i = 0; i < sizeof(unit->skills) / sizeof(*slots); ++i) {
        const unsigned char* item = slots[i].item;
        if (item && item[0x1F] && index-- == 0) return &slots[i];
    }
    return 0;
}

#endif
