#ifndef FE10_NATIVE_SCRIPT_MODEL_CALLBACKS_H
#define FE10_NATIVE_SCRIPT_MODEL_CALLBACKS_H

typedef struct ModelProc ModelProc;
enum { FE10_REWARP_NO_SKILL = -129 };

#ifdef __cplusplus
extern "C" {
#endif

unsigned int fe10_native_model_flags(ModelProc* model);
void* fe10_native_model_host(ModelProc* model);
void* fe10_native_model_parent(ModelProc* model);
void fe10_native_model_set_frame_callback(ModelProc* model, void (*callback)(ModelProc*));
void fe10_native_model_set_position(ModelProc* model, float x, float y, float z);
void fe10_native_model_set_frame_duration(ModelProc* model, int frames);
void fe10_native_model_set_visibility(ModelProc* model, int visible);
int fe10_native_rewarp_variant(void* unit, void* skill);
void fn_801018F8(ModelProc* model);
void fn_80101B80(ModelProc* model);
void fn_801CD994(ModelProc* model);

#ifdef __cplusplus
}
#endif

#endif
