#ifndef FE10_NATIVE_BATTLE_SCENE_STATE_H
#define FE10_NATIVE_BATTLE_SCENE_STATE_H

#include "proc_layout.h"

typedef struct BattleStartupProc {
    unsigned char header[FE10_PROC_PAYLOAD_OFFSET];
    unsigned char reserved[0x54 - 0x30];
    void *script;
} BattleStartupProc;

#ifdef __cplusplus
extern "C" {
#endif

void *fe10_battle_slot(void *scene, unsigned int i);
void *fe10_battle_live_unit(void *slot);
unsigned int fe10_battle_flags(const void *scene);
const void *fe10_battle_actor_status(const void *slot);
int fe10_battle_attack_speed(const void *slot);
void *fe10_battle_actor_skills(void *slot);
int fe10_battle_slot_side(const void *slot);
int fe10_battle_slot_message(const void *slot);
int fe10_battle_slot_hp(const void *slot);
void *fe10_battle_log(void *scene);

#ifdef __cplusplus
}
#endif

#endif
