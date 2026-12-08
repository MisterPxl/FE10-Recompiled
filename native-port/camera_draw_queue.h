#ifndef FE10_NATIVE_CAMERA_DRAW_QUEUE_H
#define FE10_NATIVE_CAMERA_DRAW_QUEUE_H

typedef void (*Fe10CameraDrawCallback)(void*);

#ifdef __cplusplus
extern "C" {
#endif

void fe10_native_camera_add_draw(int layer, unsigned char priority, Fe10CameraDrawCallback callback, void* argument);
void fn_80011CBC(Fe10CameraDrawCallback callback, void* argument);

#ifdef __cplusplus
}

extern "C++" {
template<void (*Draw)()>
static void fe10_camera_draw_without_argument(void*) {
    Draw();
}

template<class T, void (*Draw)(T*)>
static void fe10_camera_draw_with_argument(void* argument) {
    Draw(static_cast<T*>(argument));
}
}
#endif

#endif
