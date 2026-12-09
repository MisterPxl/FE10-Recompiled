#ifndef FE10_NATIVE_AUDIO_LIFECYCLE_H
#define FE10_NATIVE_AUDIO_LIFECYCLE_H

// The nw4r objects of the sound manager are native (native-port/nw4r_sound_objects.cpp): the game reaches what
// it read or wrote at their Wii offsets through these functions.
extern "C" {
void fe10_construct_sound_objects(void);
unsigned int fe10_sound_archive_header_size(void);
unsigned int fe10_sound_archive_label_string_size(void);
void fe10_sound_3d_setup(int max_priority_reduction);
const void* fe10_sound_reverb_param(void);
float* fe10_sound_player_float(void* player, int index);
void* fe10_sound_startable(void* player);
void fe10_sound_3d_manager_destroy(void* manager);
void fe10_sound_fx_destroy(void* fx);
int fe10_sound_heap_level(void);
int fe10_sound_heap_save(void);
void fe10_sound_heap_restore(int level);
int fe10_sound_load_group(unsigned int id, unsigned int block_size);
void fe10_sound_handle_start(void* handle);
void fe10_sound_handle_stop(void* handle, int fade_frames);
void fe10_sound_handle_detach(void* handle);
}

struct NativeAudioFlags {
    const void* vtable;
    __UINT32_TYPE__ w[1];
};

extern "C" NativeAudioFlags lbl_804CBFE8;

// Matches the native Dolphin OSMutex fields: thread queue, owner, recursion
// count, and links in the owning thread's mutex list.
struct NativeAudioMutex;
struct OSThread;
struct NativeAudioMutex {
    OSThread* queueHead;
    OSThread* queueTail;
    OSThread* owner;
    __INT32_TYPE__ count;
    NativeAudioMutex* next;
    NativeAudioMutex* previous;

    void init();
    void lock();
    void unlock();
};

extern "C" {
void fn_8031DD0C(NativeAudioMutex*);
void fn_8031DD44(NativeAudioMutex*);
void fn_8031DE20(NativeAudioMutex*);
}

inline void NativeAudioMutex::init() { fn_8031DD0C(this); }
inline void NativeAudioMutex::lock() { fn_8031DD44(this); }
inline void NativeAudioMutex::unlock() { fn_8031DE20(this); }

extern "C" NativeAudioMutex lbl_8042E798;

#endif
