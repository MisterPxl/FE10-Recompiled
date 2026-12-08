#ifndef FE10_NATIVE_COMBAT_EVENT_CALLBACK_H
#define FE10_NATIVE_COMBAT_EVENT_CALLBACK_H

/* The rE animation event with two participants. */
struct CombatEventProc;
typedef void (*Fe10CombatEventCallback)(struct CombatEventProc*);

#ifdef __cplusplus
extern "C" {
#endif

void fn_800E7260(void* parent, Fe10CombatEventCallback finish);
void fn_800E8048(void* parent, Fe10CombatEventCallback finish);
void fn_800E8098(void* parent, Fe10CombatEventCallback finish);
void fn_800E80E8(void* parent, Fe10CombatEventCallback finish);
void fn_800E8138(void* parent, Fe10CombatEventCallback finish);
void fn_800E8188(void* parent, Fe10CombatEventCallback finish);
void fn_800E81EC(void* parent, Fe10CombatEventCallback finish);
void fn_800E8428(void* parent, Fe10CombatEventCallback finish);
void fn_800E8478(void* parent, Fe10CombatEventCallback finish);
void fn_800E84C8(void* parent, Fe10CombatEventCallback finish);
void fn_800E8518(void* parent, Fe10CombatEventCallback finish);
void fn_800E8568(void* parent, Fe10CombatEventCallback finish);
void fn_800E85B8(void* parent, Fe10CombatEventCallback finish);
void fn_800E8608(void* parent, Fe10CombatEventCallback finish);
void fn_800E8B20(void* parent, Fe10CombatEventCallback finish);
void fn_800484AC(struct CombatEventProc* parent);
void fn_800485B8(struct CombatEventProc* parent);

#ifdef __cplusplus
}

template<void (*Finish)()>
static void fe10_combat_event_noarg(CombatEventProc*) {
    Finish();
}

template<void (*Finish)(void*)>
static void fe10_combat_event_forward(CombatEventProc* proc) {
    Finish(proc);
}
#endif

#endif
