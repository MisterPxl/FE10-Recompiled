#ifndef FE10_NATIVE_AI_BATTLE_SPEC_H
#define FE10_NATIVE_AI_BATTLE_SPEC_H

struct Unit;

struct BA {
    Unit *u;
    signed char x, y, p;
    unsigned char e;
    void *a;
    unsigned char fc, fd, fe, ff;
};

typedef char NativeBattleSpecItemOffset[__builtin_offsetof(BA, a) == 2 * sizeof(void*) ? 1 : -1];
typedef char NativeBattleSpecFlagsOffset[__builtin_offsetof(BA, fc) == 3 * sizeof(void*) ? 1 : -1];

#endif
