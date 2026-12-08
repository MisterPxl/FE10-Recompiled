#ifndef FE10_NATIVE_ACTOR_FIELDS_H
#define FE10_NATIVE_ACTOR_FIELDS_H

typedef struct GActor GActor;

#ifdef __cplusplus
extern "C" {
#endif
void fe10_native_configure_actor(GActor *actor, void *parent, void *animation, unsigned int flags);
void *fe10_native_actor_transform(GActor *actor);
#ifdef __cplusplus
}
#endif

#endif
