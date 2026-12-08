#ifndef FE10_NATIVE_BATTLE_SKILL_EFFECT_H
#define FE10_NATIVE_BATTLE_SKILL_EFFECT_H

#include "native_resource_table.h"

/* Relocated FE10BSkill archive rows keep their five big-endian offsets. */
struct BattleSkillEffect {
    unsigned char effect[4], skill[4], attack[4], reaction[4], finish[4];
};

typedef char BattleSkillEffectLayout[sizeof(BattleSkillEffect) == 0x14 ? 1 : -1];

extern "C" {
BattleSkillEffect* fn_800A7D44(const char* effect);
BattleSkillEffect* fn_800A7E34(const void* skill);
void fn_800A6790(const BattleSkillEffect*);
struct ModelProc;
void fe10_native_set_effect_rotation_order(ModelProc*, unsigned char order);
void fe10_native_set_battle_effect_callbacks(ModelProc*, unsigned char variant,
                                             void (*spawn)(ModelProc*), void (*update)(ModelProc*));
}

#endif
