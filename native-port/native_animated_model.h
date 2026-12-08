#ifndef FE10_NATIVE_ANIMATED_MODEL_H
#define FE10_NATIVE_ANIMATED_MODEL_H

void *fe10_native_model_host(void *proc);
unsigned int fe10_native_model_flags(void *proc);
unsigned short fe10_native_model_definition_flags(void *proc);
short fe10_native_model_priority(void *proc);
const char *fe10_native_model_definition_name(void *proc);
void fe10_native_model_set_seed(void *proc, unsigned int seed);

#endif
