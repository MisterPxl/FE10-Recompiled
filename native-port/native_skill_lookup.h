#ifndef FE10_NATIVE_SKILL_LOOKUP_H
#define FE10_NATIVE_SKILL_LOOKUP_H

#ifdef __cplusplus
extern "C" {
#endif

struct Unit;

int fn_8011B77C(void* list, void* id);
int fe10_native_unit_has_skill(struct Unit* unit, void* id);

#ifdef __cplusplus
}
#endif

#endif
