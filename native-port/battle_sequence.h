#ifndef FE10_NATIVE_BATTLE_SEQUENCE_H
#define FE10_NATIVE_BATTLE_SEQUENCE_H

/* A native view of the battle playback stream. Only the combatant reference
 * widens. The command header and numeric values keep their original types. */
typedef struct Fe10BattleEquipment {
    void *u;
    unsigned char x4, x5;
    short x6, x8, xA, xC, xE, x10, x12, x14, x16, x18, x1A, x1C, x1E;
} Fe10BattleEquipment;

typedef struct Fe10BattleSequence {
    signed char x0;
    unsigned char x1;
    short x2, x4, x6;
    unsigned char x8, x9, xA, xB, xC, padD;
    unsigned short xE[32];
    Fe10BattleEquipment x50[3];
    short xB0;
} Fe10BattleSequence;

static inline Fe10BattleEquipment *fe10_battle_sequence_equipment(void *sequence, int index) {
    return index >= 0 && index < 3 ? &((Fe10BattleSequence *)sequence)->x50[index] : 0;
}

#ifdef __cplusplus
extern "C" {
#endif
int fe10_battle_sequence_side_bit(const void *combatant);
#ifdef __cplusplus
}
#endif

#endif
