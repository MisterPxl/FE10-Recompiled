// TARGET_PC: the nw4r objects of FE10's sound manager (the block at lbl_8042E798, src/game/rS_8023FD30/sndmgr.h),
// with the layouts of the native nw4r classes instead of the Wii byte arrays.
//
// The game keeps naming them through the sndmgr.h labels (unsized declarations after the overlay of
// native_audio_lifecycle_overlay.py) and calls the nw4r methods by their DOL names, which the link aliases to
// the native nw4r objects (native_nw4r_aliases.py). What it read or wrote at Wii offsets inside these objects
// goes through the accessors below.
//
// sEffect: FE10 derives a class from nw4r::snd::SoundArchivePlayer (vtable lbl_80391840, 18 entries). It keeps
// the base's entries and adds a destructor (fn_8025F1D4) and six virtual functions that set and read three
// floats after the base (fn_8025F01C..fn_8025F02C set +0xE0, +0xE4, +0xE8; fn_8025F1AC..fn_8025F1BC read them).
// Fe10SoundArchivePlayer is that class. Its base is the ogws source of SoundArchivePlayer, an APPROXIMATION of
// FE10's (native_nw4r_sap_approximation.py).
//
// Compiled at link time by native_link_public.py with the flags and the overlay of the nw4r objects, so that
// the layouts here are those of the objects that use them.

#include <nw4r/snd.h>
#include <nw4r/ut.h>

#include <new>

namespace {

class Fe10SoundArchivePlayer : public nw4r::snd::SoundArchivePlayer {
public:
    Fe10SoundArchivePlayer() : mVolume(1.0f), mReverbVolume(0.0f), mChorusVolume(0.0f) {}
    virtual ~Fe10SoundArchivePlayer() {}                                    // fn_8025F1D4

    virtual void SetVolume(f32 value) { mVolume = value; }                  // fn_8025F01C (+0x30)
    virtual void SetReverbVolume(f32 value) { mReverbVolume = value; }      // fn_8025F024 (+0x34)
    virtual void SetChorusVolume(f32 value) { mChorusVolume = value; }      // fn_8025F02C (+0x38)
    virtual f32 GetVolume() const { return mVolume; }                       // fn_8025F1AC (+0x3C)
    virtual f32 GetReverbVolume() const { return mReverbVolume; }           // fn_8025F1B4 (+0x40)
    virtual f32 GetChorusVolume() const { return mChorusVolume; }           // fn_8025F1BC (+0x44)

    f32 mVolume;        // Wii +0xE0
    f32 mReverbVolume;  // Wii +0xE4
    f32 mChorusVolume;  // Wii +0xE8
};

template <typename T>
struct Slot {
    union {
        unsigned char bytes[sizeof(T)];
        double align_double;
        void *align_pointer;
        long long align_long;
    };
    T *get() { return reinterpret_cast<T *>(bytes); }
};

} // namespace

// The storage, under the names sndmgr.h gives the objects (lbl_ names where the DOL has a label).
extern "C" {
Slot<nw4r::snd::SoundHeap> fe10_sound_heap;                // +0x028 sHeap
Slot<nw4r::snd::Sound3DManager> fe10_sound_3d_manager;     // +0x060 sMember60
Slot<nw4r::snd::Sound3DListener> lbl_8042E830;             // +0x098 sPad098
Slot<nw4r::snd::DvdSoundArchive> lbl_8042E894;             // +0x0FC sGroups
Slot<Fe10SoundArchivePlayer> fe10_sound_archive_player;    // +0x294 sEffect
Slot<nw4r::snd::FxReverbHi> lbl_8042EB24;                  // +0x38C sEffA
Slot<nw4r::snd::FxChorus> lbl_8042ECBC;                    // +0x524 sEffB
}

static void fe10_destroy_sound_objects() {
    // Reverse order of construction, as the Wii destructor chain runs them.
    lbl_8042ECBC.get()->~FxChorus();
    lbl_8042EB24.get()->~FxReverbHi();
    fe10_sound_archive_player.get()->~Fe10SoundArchivePlayer();
    lbl_8042E894.get()->~DvdSoundArchive();
    lbl_8042E830.get()->~Sound3DListener();
    fe10_sound_3d_manager.get()->~Sound3DManager();
    fe10_sound_heap.get()->~SoundHeap();
}

extern "C" int atexit(void (*)(void));

// nw4r::math is not compiled (math_types.cpp is paired-single assembly). The Sound3DListener constructor
// needs MTX34Zero: every element 0, as the console's version stores.
namespace nw4r {
namespace math {
MTX34* MTX34Zero(MTX34* pMtx) {
    for (int row = 0; row < 3; row++) {
        for (int column = 0; column < 4; column++) {
            pMtx->m[row][column] = 0.0f;
        }
    }
    return pMtx;
}
} // namespace math
} // namespace nw4r

extern "C" {

// Replaces the constructions of fn_8025EBF0 (__sinit), in its order: fn_802B1628, fn_802ACE64, fn_802ACC2C,
// fn_802A47F4, fn_802AEFEC plus the subclass vtables and floats 1, 0, 0, fn_802A6310, fn_802A5F28, each followed
// by __register_global_object. One exit handler runs the seven destructors.
void fe10_construct_sound_objects(void) {
    new (fe10_sound_heap.bytes) nw4r::snd::SoundHeap();
    new (fe10_sound_3d_manager.bytes) nw4r::snd::Sound3DManager();
    new (lbl_8042E830.bytes) nw4r::snd::Sound3DListener();
    new (lbl_8042E894.bytes) nw4r::snd::DvdSoundArchive();
    new (fe10_sound_archive_player.bytes) Fe10SoundArchivePlayer();
    new (lbl_8042EB24.bytes) nw4r::snd::FxReverbHi();
    new (lbl_8042ECBC.bytes) nw4r::snd::FxChorus();
    atexit(fe10_destroy_sound_objects);
}

// fn_8024CF54 read the sizes at sGroups + 0x124 and + 0x11C.
u32 fe10_sound_archive_header_size(void) {
    return lbl_8042E894.get()->GetHeaderSize();
}
u32 fe10_sound_archive_label_string_size(void) {
    return lbl_8042E894.get()->GetLabelStringDataSize();
}

// fn_8024CF54: sMember60 + 0x1C = 0x20, then the listener (its node at +0x50) pushed on the list at + 0xC.
void fe10_sound_3d_setup(int max_priority_reduction) {
    nw4r::snd::Sound3DManager *manager = fe10_sound_3d_manager.get();
    manager->SetMaxPriorityReduction(max_priority_reduction);
    manager->GetListenerList().PushBack(lbl_8042E830.get());
}

// fn_80256EE8 copies the reverb parameters it read at sEffA + 0x18.
const nw4r::snd::FxReverbHi::ReverbHiParam *fe10_sound_reverb_param(void) {
    return &lbl_8042EB24.get()->fe10_GetParam();
}

// The three floats of the subclass (Wii +0xE0, +0xE4, +0xE8), for fn_80257CC8 and the glue of fn_8025EEF0.cpp.
f32 *fe10_sound_player_float(void *player, int index) {
    Fe10SoundArchivePlayer *self = static_cast<Fe10SoundArchivePlayer *>(
        static_cast<nw4r::snd::SoundArchivePlayer *>(player));
    return index == 0 ? &self->mVolume : index == 1 ? &self->mReverbVolume : &self->mChorusVolume;
}

// The SoundStartable inside a SoundArchivePlayer (Wii + 0xC).
void *fe10_sound_startable(void *player) {
    return static_cast<nw4r::snd::SoundStartable *>(static_cast<nw4r::snd::SoundArchivePlayer *>(player));
}

// The game's out-of-line destructors of fn_8025EEF0.cpp (glue): ~Sound3DManager (fn_8025EEF0, which destroyed
// the list at Wii + 0xC) and the copies of ~FxReverbHi and ~FxChorus (which wrote the Wii vtable).
void fe10_sound_3d_manager_destroy(void *manager) {
    static_cast<nw4r::snd::Sound3DManager *>(manager)->~Sound3DManager();
}
void fe10_sound_fx_destroy(void *fx) {
    static_cast<nw4r::snd::FxBase *>(fx)->~FxBase();
}

// The sound thread (fe10_sound_thread, overlay of fn_8024CF54.cpp): what fn_8024CCF8 did with sHeap and sEffect.
// fn_8024CCF8 inlines SoundHeap::GetCurrentLevel (the heap's mutex at Wii +0x4, its FrameHeap at +0x1C).
int fe10_sound_heap_level(void) {
    return fe10_sound_heap.get()->GetCurrentLevel();
}
int fe10_sound_heap_save(void) {
    return fe10_sound_heap.get()->SaveState();
}
void fe10_sound_heap_restore(int level) {
    fe10_sound_heap.get()->LoadState(level);
}
int fe10_sound_load_group(u32 id, u32 block_size) {
    nw4r::snd::SoundMemoryAllocatable *heap = fe10_sound_heap.get();
    return fe10_sound_archive_player.get()->LoadGroup(id, heap, block_size);
}
void fe10_sound_handle_start(void *handle) {
    static_cast<nw4r::snd::SoundHandle *>(handle)->StartPrepared();
}
void fe10_sound_handle_stop(void *handle, int fade_frames) {
    static_cast<nw4r::snd::SoundHandle *>(handle)->Stop(fade_frames);
}
void fe10_sound_handle_detach(void *handle) {
    static_cast<nw4r::snd::SoundHandle *>(handle)->DetachSound();
}

} // extern "C"
