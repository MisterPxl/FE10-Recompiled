#ifndef FE10_NATIVE_MODEL_PARAMETERS_H
#define FE10_NATIVE_MODEL_PARAMETERS_H

#ifdef __cplusplus
extern "C" {
#endif

void *fe10_native_model_pointer(void *proc, int index);
int fe10_native_model_integer(void *proc, int index);
void fe10_native_model_set_pointer(void *proc, int index, void *value);
void fe10_native_model_set_integer(void *proc, int index, int value);
void *fe10_native_model_transform(void *proc);
void fe10_native_model_add_flags(void *proc, unsigned int flags);
void *fe10_native_model_definition(void *proc);
unsigned short fe10_native_model_mark(void *proc);
void fe10_native_model_set_mark(void *proc, unsigned short value);
void fe10_native_prepare_battle_model(void *proc);
void fe10_native_model_run_end_callback(void *proc);
void *fe10_native_model_data(void *proc);

#ifdef __cplusplus
}
#endif

#endif
