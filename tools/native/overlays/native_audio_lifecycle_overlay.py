"""Share audio initializer storage and register native destructor records.

The nw4r objects of the sound manager (sHeap, sMember60, sPad098, sGroups, sEffect, sEffA, sEffB) are native
objects of native-port/nw4r_sound_objects.cpp: sndmgr.h declares them without a size, fn_8025EBF0 (__sinit)
constructs them through fe10_construct_sound_objects, and the game's reads and writes at their Wii offsets
(fn_8024CF54, fn_80256BF8, fn_80257CC8, the glue of fn_8025EEF0.cpp) go through the accessors of
native_audio_lifecycle.h; fn_80257154.cpp reads the group names of the game's registry records as big-endian
window addresses (sound_group_label_edits). Not rewritten, because not reached by the boot: the sound players of fn_80251838.cpp
(Wii layouts of 0x60 and 0xE0 bytes holding a SoundHandle and a Sound3DActor, and sEffect + 0xC as the
SoundStartable) and the thunks of the subclass vtable in the glue (fn_8025F238, fn_8025F3B8..fn_8025F3C8),
which the native vtable of the subclass replaces."""

from pathlib import Path


AUDIO = Path('src/game/rS_8023FD30')
GLUE = Path('src/game/rN_8025EEF0/fn_8025EEF0.cpp')
LAYOUT = '#include "native_audio_lifecycle.h"'


def audio_lifecycle_edits(edit):
    sound_storage_edits(edit)
    sound_initializer_edits(edit)
    sound_cleanup_edits(edit)
    sound_mutex_edits(edit)
    sound_thread_edits(edit)
    sound_player_edits(edit)

    for name in ('8024CF54', '80257CC8', '802577F8', '80259718'):
        path = AUDIO / f'fn_{name}.cpp'
        declaration_body = 'struct FlagSet { u32 pad; u32 w[1]; };' if name == '80259718' else (
            'struct FlagSet {\n    u32 pad;\n    u32 w[1];\n};')
        edit(path, declaration_body, LAYOUT)
        declaration = 'extern "C" FlagSet' if name == '80259718' else 'extern FlagSet'
        edit(path, f'{declaration} lbl_804CBFE8;\n', '')
    path = AUDIO / 'fn_8024DEF0.cpp'
    edit(path, 'extern u32 lbl_804CBFE8[2];\n', '')
    edit(path, 'lbl_804CBFE8[1]', 'lbl_804CBFE8.w[0]')


def sound_storage_edits(edit):
    # These helpers only force the order of the Wii constant pool. Separate
    # native source objects have no use for three external definitions each.
    edit(AUDIO / 'sndlit.h', '\nvoid sndlit_order', '\nstatic inline void sndlit_order')
    path = AUDIO / 'sndmgr.h'
    edit(path, '#include "game/rS_8023FD30/sndlit.h"',
         '#include "game/rS_8023FD30/sndlit.h"\n' + LAYOUT)
    edit(path, '#pragma push\n#pragma force_active on\nnamespace sndmgr_bss {',
         '#ifdef FE10_DEFINE_AUDIO_STORAGE\n#define FE10_AUDIO_STORAGE\n'
         '#else\n#define FE10_AUDIO_STORAGE extern\n#endif\nnamespace sndmgr_bss {')
    edit(path, '#pragma pop\n#define sMutex', '#undef FE10_AUDIO_STORAGE\n#define sMutex')

    for suffix, count in (('01C', 3), ('054', 3), ('088', 4), ('0F0', 3),
                          ('288', 3), ('380', 3), ('518', 3)):
        edit(path, f'static u32 sChain{suffix}[{count}];',
             f'// Wii destructor record +0x{suffix} has native storage in the initializer.')

    # The nw4r objects: native storage and types in native-port/nw4r_sound_objects.cpp.
    edit(path, 'static u8 sHeap[0x54 - 0x28];       /* +0x028 */',
         'extern "C" u8 fe10_sound_heap[];   /* +0x028 TARGET_PC: nw4r::snd::SoundHeap */\n'
         '#define sHeap fe10_sound_heap')
    edit(path, 'static u8 sMember60[0x88 - 0x60];   /* +0x060 passed to fn_802AB9E4 */',
         'extern "C" u8 fe10_sound_3d_manager[]; /* +0x060 TARGET_PC: nw4r::snd::Sound3DManager */\n'
         '#define sMember60 fe10_sound_3d_manager')
    edit(path, 'static u8 sEffect[0x380 - 0x294];   /* +0x294 effect object (fields at +0x8, +0xC, +0xE0..) */',
         'extern "C" u8 fe10_sound_archive_player[]; /* +0x294 TARGET_PC: FE10\'s SoundArchivePlayer subclass */\n'
         '#define sEffect fe10_sound_archive_player')
    for declaration, label in (('u8 lbl_8042E830[0xF0 - 0x98];', 'Sound3DListener'),
                               ('u8 lbl_8042E894[0x288 - 0xFC];', 'DvdSoundArchive'),
                               ('u8 lbl_8042EB24[0x518 - 0x38C];', 'FxReverbHi'),
                               ('u8 lbl_8042ECBC[0x5F0 - 0x524];', 'FxChorus')):
        name = declaration.split('[')[0]
        edit(path, '\n' + declaration, f'\nextern {name}[]; /* TARGET_PC: nw4r::snd::{label} */')

    for symbol in ('sStack', 'sCmdQueue', 'sCmdMsgs'):
        edit(path, f'static u8 {symbol}[', f'FE10_AUDIO_STORAGE u8 {symbol}[')
    for suffix in ('Default', '6A4', '6B8', '6CC'):
        edit(path, f'static SndFader sFader{suffix};',
             f'FE10_AUDIO_STORAGE SndFader sFader{suffix};')

    for kind in ('SndLockRaw', 'u8', 'SndPlayer*', 'SndFader', 'SndCmd'):
        edit(path, f'\n{kind} lbl_', f'\nFE10_AUDIO_STORAGE {kind} lbl_')


def sound_mutex_edits(edit):
    path = AUDIO / 'sndmgr.h'
    edit(path, 'struct SndLockRaw {\n    void* vt;\n    u8 mutex[0x18];        /* OSMutex */\n};\n\n'
         'class SndLockable {\npublic:\n    virtual void lock();   /* +0x08 */\n'
         '    virtual void v0C();\n    virtual void unlock(); /* +0x10 */\n    u8 mutex[0x18];\n};',
         'typedef NativeAudioMutex SndLockable;')
    edit(path, 'class SndCmdLock {\npublic:\n    virtual void lock();\n    virtual void v0C();\n'
         '    virtual void unlock();\n    u8 mutex[0x18];\n};', 'typedef NativeAudioMutex SndCmdLock;')
    edit(path, 'namespace sndmgr_bss {\nextern "C" {\nFE10_AUDIO_STORAGE SndLockRaw lbl_8042E798;'
         '            /* +0x000 sMutexRaw */\n}\n}\n#define sMutexRaw sndmgr_bss::lbl_8042E798',
         'extern "C" {\nFE10_AUDIO_STORAGE NativeAudioMutex lbl_8042E798;\n}')
    edit(path, 'FE10_AUDIO_STORAGE SndLockRaw lbl_80430548;',
         'FE10_AUDIO_STORAGE NativeAudioMutex lbl_80430548;')
    edit(path, '#define sCmdMutexRaw lbl_80430548\n', '')
    edit(path, '#define sMutex (*(SndLockable*)&sMutexRaw)\n#define sCmdMutex (*(SndCmdLock*)&sCmdMutexRaw)',
         '#define sMutex lbl_8042E798\n#define sCmdMutex lbl_80430548')

    path = AUDIO / 'audio.h'
    edit(path, 'class SndMutex {\npublic:\n    virtual void lock();   /* +0x08 */\n'
         '    virtual void v0C();\n    virtual void unlock(); /* +0x10 */\n    u8 pad[0x1FF0];\n};',
         LAYOUT + '\ntypedef NativeAudioMutex SndMutex;')
    edit(path, 'extern SndMutex lbl_8042E798;\n', '')

    path = AUDIO / 'fn_8025EBF0.cpp'
    edit(path, 'void fn_8031DD0C(void*);        /* OSInitMutex */\n', '')
    edit(path, 'extern u8 lbl_80380888[];\n', '')
    edit(path, 'static inline void lockInit(SndLockRaw& l) {\n'
         '    l.vt = lbl_80380888;\n    fn_8031DD0C(l.mutex);\n}\n', '')
    edit(path, 'lockInit(sMutexRaw);', 'sMutex.init();')
    edit(path, 'lockInit(sCmdMutexRaw);', 'sCmdMutex.init();')


def sound_initializer_edits(edit):
    path = AUDIO / 'fn_8025EBF0.cpp'
    edit(path, '#include "game/rS_8023FD30/sndmgr.h"',
         '#define FE10_DEFINE_AUDIO_STORAGE\n#include "game/rS_8023FD30/sndmgr.h"')
    edit(path, 'struct Effect { u8 pad0[8]; void* vt8; void* vtC; u8 pad10[0xd0]; f32 xe0, xe4, xe8; };\n'
         '#define sEffectObj (*(Effect*)sEffect)',
         '/* TARGET_PC: the nw4r objects and FE10\'s SoundArchivePlayer subclass are constructed, and their\n'
         '   destructors registered, by fe10_construct_sound_objects (native-port/nw4r_sound_objects.cpp). */')
    edit(path, 'extern void* lbl_804CBFE8;\n', '')
    edit(path, CONSTRUCTIONS, '    fe10_construct_sound_objects();\n')
    edit(path, 'lbl_804CBFE8 = lbl_80391150;', 'lbl_804CBFE8.vtable = lbl_80391150;')
    edit(path, 'extern u8 lbl_80391150[];', 'extern u8 lbl_80391150[];\nNativeAudioFlags lbl_804CBFE8;')


CONSTRUCTIONS = '''    fn_802B1628(sHeap);
    __register_global_object(sHeap, fn_802B1670, sChain01C);
    fn_802ACE64(sMember60);
    __register_global_object(sMember60, fn_8025EEF0, sChain054);
    fn_802ACC2C(sPad098);
    __register_global_object(sPad098, fn_8025EF50, sChain088);
    fn_802A47F4(sGroups);
    __register_global_object(sGroups, fn_802A4840, sChain0F0);
    fn_802AEFEC(&sEffectObj);
    sEffectObj.vt8 = lbl_80391840;
    sEffectObj.vtC = lbl_80391840 + 0x14;
    sEffectObj.xe0 = 1.0f;
    sEffectObj.xe4 = 0.0f;
    sEffectObj.xe8 = 0.0f;
    __register_global_object(&sEffectObj, fn_8025F1D4, sChain288);
    fn_802A6310(sEffA);
    __register_global_object(sEffA, __dt__Q34nw4r3snd10FxReverbHiFv, sChain380);
    fn_802A5F28(sEffB);
    __register_global_object(sEffB, __dt__Q34nw4r3snd8FxChorusFv, sChain518);
'''


def sound_cleanup_edits(edit):
    edit(GLUE, '#include "game/rN_8025EEF0/types.h"',
         '#include "game/rN_8025EEF0/types.h"\n' + LAYOUT)
    edit(GLUE, '        void* m = self + 0xC;\n        if (m != 0) {\n            fn_802BC2C4(m, 0);\n        }\n',
         '        fe10_sound_3d_manager_destroy(self); /* TARGET_PC: the list was at Wii + 0xC */\n')
    for effect in ('10FxReverbHi', '8FxChorus'):
        edit(GLUE, f'((VtPtr*)self)->vt = __vt__Q34nw4r3snd{effect};\n        self->v10();\n        self->v20();',
             'fe10_sound_fx_destroy(self); /* TARGET_PC: the native destructor */')
    for index, offset in enumerate(('E0', 'E4', 'E8')):
        edit(GLUE, f'*(f32*)(p + 0x{offset})', f'*fe10_sound_player_float(p, {index})')

    path = AUDIO / 'fn_80257CC8.cpp'
    for index, (offset, fader) in enumerate((('E0', '6A4'), ('E4', '6E0'), ('E8', '6F4'))):
        edit(path, f'*(f32*)(sEffect + 0x{offset}) = upd(sFader{fader});',
             f'*fe10_sound_player_float(sEffect, {index}) = upd(sFader{fader});')

    path = AUDIO / 'fn_8024CF54.cpp'
    edit(path, 'n1 = *(u32*)(sGroups + 0x124);', 'n1 = fe10_sound_archive_header_size(); /* TARGET_PC */')
    edit(path, 'n2 = *(u32*)(sGroups + 0x11C);', 'n2 = fe10_sound_archive_label_string_size(); /* TARGET_PC */')
    edit(path, '        g->m1C = 0x20;\n',
         '        fe10_sound_3d_setup(0x20); /* TARGET_PC: Wii + 0x1C, then the listener pushed on the list */\n')
    edit(path, '        ((Obj60*)sMember60)->list.pushBack(sPad098);\n', '')
    # The DEMO allocator (fn_8030ECD8, windows_arenas.c) answers a Wii address; nw4r's SoundHeap takes a pointer.
    edit(path, 'fn_802B16E0(MEM28, fn_8030ECD8(lbl_8041F080, 0x1800000), 0x1800000);',
         'fn_802B16E0(MEM28, fe10_native_archive_decode((u32)(__UINTPTR_TYPE__)fn_8030ECD8(lbl_8041F080, 0x1800000)),\n'
         '                0x1800000); /* TARGET_PC: Wii address to host pointer */')

    path = AUDIO / 'fn_80256BF8.cpp'
    edit(path, 'SndParams* p = (SndParams*)(lbl_8042EB24 + 0x18);',
         'SndParams* p = (SndParams*)fe10_sound_reverb_param(); /* TARGET_PC: Wii + 0x18 */')
    sound_group_label_edits(edit)


def sound_thread_edits(edit):
    """fn_8024CCF8, the sound thread, has no exact source: the fallback batch compiles equiv/fn_8024CCF8.cpp,
    which declares its own copy of the manager block (queue, command lock, Wii offsets of the loader) and so
    waits on a queue nobody initializes. fn_8024CF54, its only caller, starts fe10_sound_thread instead: the
    same commands on the shared queue and lock of sndmgr.h and the native SoundHeap and SoundArchivePlayer.
    The macro comes before the declaration that native_thread_types_overlay.py rewrites after this overlay."""
    path = AUDIO / 'fn_8024CF54.cpp'
    edit(path, 'extern u8 lbl_8041F080[];\nvoid fn_8024CCF8(void*);',
         'extern u8 lbl_8041F080[];\n'
         '#define fn_8024CCF8 fe10_sound_thread /* TARGET_PC: defined below */\n'
         'void fn_8024CCF8(void*);')
    edit(path, 'int fn_803202B0(void*);\n\nstatic inline void finit(',
         'int fn_803202B0(void*);\n' + SOUND_THREAD + '\nstatic inline void finit(')


SOUND_THREAD = '''int fn_8031D34C(void*, void*, int); /* OSReceiveMessage */
s32 fn_802FAA84(void);               /* DVDGetDriveStatus */

/* fn_8024CCF8's command loop (wip/fn_8024CCF8.cpp). result holds the heap level the command saved. */
static int fe10_sound_load(SndCmd* c) {
    c->result = fe10_sound_heap_level();
    int fail = 0;
    while (!fe10_sound_load_group(c->id, c->arg)) {
        if (fn_802FAA84() != -1) {
            fe10_sound_heap_restore(c->result);
        } else {
            fail = 1;
            break;
        }
    }
    fe10_sound_heap_save();
    return fail;
}

void fe10_sound_thread(void) {
    while (1) {
        SndCmd* c;
        fn_8031D34C(sCmdQueue, &c, 1);
        sCmdMutex.lock();
        c->cancel = 1;
        sCmdMutex.unlock();
        int fail = 0;
        switch ((s8)c->type) {
        case 2:
            fail = fe10_sound_load(c);
            break;
        case 3:
            c->result = fe10_sound_heap_level();
            fe10_sound_heap_save();
            break;
        case 4:
            fe10_sound_heap_restore(c->result);
            break;
        case 5:
            fe10_sound_heap_restore(c->result);
            fail = fe10_sound_load(c);
            break;
        case 6:
            fe10_sound_heap_restore(c->result);
            c->result = fe10_sound_heap_level();
            fe10_sound_heap_save();
            break;
        }
        sCmdMutex.lock();
        if (c->cancel != 0 && fail == 0) {
            c->cancel = 0;
            c->busy = 1;
        }
        sCmdMutex.unlock();
    }
}
'''


def sound_group_label_edits(edit):
    """The group names (SND_GROUP_STATIC...) are symbols of the game's registry (fn_80077064): records of a
    loaded data file that stay big-endian, whose word 1 is the label string as a 32-bit window address
    (fn_80075874 relocates it with fe10_c32). fn_802AD3C0 is SoundArchive::ConvertLabelStringToGroupId and
    takes the host pointer."""
    path = AUDIO / 'fn_80257154.cpp'
    edit(path, 'u32 fn_802AD3C0(void*, u32);',
         'u32 fn_802AD3C0(void*, const char*); /* TARGET_PC: SoundArchive::ConvertLabelStringToGroupId */\n'
         '/* TARGET_PC: word 1 of a registry record, a big-endian window address */\n'
         'static inline const char* fe10_record_label(const u32* p) {\n'
         '    return (const char*)fe10_p32(fe10_ld32(&p[1]));\n}')
    edit(path, 'fn_802AD3C0(sGroups, p[1])', 'fn_802AD3C0(sGroups, fe10_record_label(p))')
    edit(path, 'fn_802AD3C0((u8*)&sMutex + 0xFC, p[1])',
         'fn_802AD3C0(sGroups, fe10_record_label(p)) /* TARGET_PC: Wii sMutex + 0xFC is sGroups */')
    edit(path, 'fn_802AD3C0(sGroups, fn_80077064(name)[1])',
         'fn_802AD3C0(sGroups, fe10_record_label(fn_80077064(name)))')


def sound_player_edits(edit):
    """Rewrite SndCfg (big-endian registry record) and SndPlay (native vtable, 8-byte SoundHandle,
    and fe10_sound_startable) in fn_80251838.cpp."""
    path = AUDIO / 'fn_80251838.cpp'
    edit(path, '#include "game/rS_8023FD30/sndmgr.h"',
         '#include "game/rS_8023FD30/sndmgr.h"\n' + LAYOUT)
    edit(path, '''struct SndCfg {
    const char* name;
    u8 pad04[4];
    u8 type;
    u8 pad09;
    s16 v0A;
    s8 v0C;
    u8 pad0D[8];
    s8 limit;      /* +0x15 */
    s16 rndA;      /* +0x16 */
    s16 rndB;      /* +0x18 */
    s8 v1A;
    s8 v1B;
    u16 v1C;
};''', '''struct Fe10SndBeStr {
    u8 raw[4];
    operator const char*() const { return (const char*)fe10_p32(fe10_ld32(raw)); }
};
struct Fe10SndBeS16 {
    u8 raw[2];
    operator s16() const { return (s16)(((u16)raw[0] << 8) | raw[1]); }
};
struct Fe10SndBeU16 {
    u8 raw[2];
    operator u16() const { return (u16)(((u16)raw[0] << 8) | raw[1]); }
};
struct SndCfg {
    Fe10SndBeStr name;   /* +0x00 */
    Fe10SndBeStr label;  /* +0x04 */
    u8 type;             /* +0x08 */
    u8 pad09;
    Fe10SndBeS16 v0A;    /* +0x0A */
    s8 v0C;              /* +0x0C */
    u8 pad0D[8];
    s8 limit;            /* +0x15 */
    Fe10SndBeS16 rndA;   /* +0x16 */
    Fe10SndBeS16 rndB;   /* +0x18 */
    s8 v1A;              /* +0x1A */
    s8 v1B;              /* +0x1B */
    Fe10SndBeU16 v1C;    /* +0x1C */
};
typedef char fe10_sndcfg_size_check[sizeof(SndCfg) == 0x1E ? 1 : -1];
extern "C" void fn_8030E3F4(void*, void*);''')
    edit(path, '''class SndPlay {
public:
    virtual void destroy(int);
    virtual void v0C();
    virtual int isActive();    /* +0x10 */
    virtual void v14();
    virtual void v18();
    virtual void v1C();
    virtual void start(s32);    /* +0x20 */
    virtual void stop(s32);    /* +0x24 */
    virtual void v28();
    virtual void v2C();
    virtual void v30();
    virtual void v34();
    virtual void v38();
    virtual void v3C();
    virtual void v40();
    virtual void v44();
    virtual void v48f();
    virtual void v4C();
    virtual void v50();
    virtual void v54();
    virtual void v58f();
    virtual void v5C();
    virtual void v60f();
    virtual void v64();
    virtual void v68();
    virtual void v6C();
    virtual void v70();
    virtual void v74();
    virtual void v78();
    virtual void v7C();
    virtual void v80();
    virtual void v84();
    virtual void v88();
    virtual void v8C();
    virtual void v90();
    virtual void v94();
    virtual void v98();
    virtual void v9C();
    virtual void vA0();
    virtual void vA4();
    virtual void vA8();
    virtual void vAC();
    virtual void setArg(void*);   /* +0xB0 */
    void* groups;
    void* mgr;
    SndCfg* cfg;
    u32 v10, v14f;
    f32 a0, a1, a2, a3;
    f32 b0, b1, b2, b3, b4, b5;
    f32 vol;
    f32 pan;
    s8 v48;
    s8 countdown;
    u8 pad4A[6];
    s64 time;
    u32 v58;
    u32 handle;
    u8 v60[0x10];
};''', '''extern "C" void* lbl_804CBFDC;
class SndPlay {
public:
    virtual void destroy(int freeSelf) {
        fe10_sound_handle_detach(&handle);
        if (freeSelf & 1) {
            fn_8030E3F4(lbl_804CBFDC, this);
        }
    }
    virtual void v0C() {}
    virtual int isActive() { return handle != 0; }
    virtual void v14() {}
    virtual void v18() {}
    virtual void v1C() {}
    virtual void start(s32) { fe10_sound_handle_start(&handle); }
    virtual void stop(s32 fade) { fe10_sound_handle_stop(&handle, fade); }
    virtual void v28() {}
    virtual void v2C() {}
    virtual void v30() {}
    virtual void v34() {}
    virtual void v38() {}
    virtual void v3C() {}
    virtual void v40() {}
    virtual void v44() {}
    virtual void v48f() {}
    virtual void v4C() {}
    virtual void v50() {}
    virtual void v54() {}
    virtual void v58f() {}
    virtual void v5C() {}
    virtual void v60f() {}
    virtual void v64() {}
    virtual void v68() {}
    virtual void v6C() {}
    virtual void v70() {}
    virtual void v74() {}
    virtual void v78() {}
    virtual void v7C() {}
    virtual void v80() {}
    virtual void v84() {}
    virtual void v88() {}
    virtual void v8C() {}
    virtual void v90() {}
    virtual void v94() {}
    virtual void v98() {}
    virtual void v9C() {}
    virtual void vA0() {}
    virtual void vA4() {}
    virtual void vA8() {}
    virtual void vAC() {}
    virtual void setArg(void*) {}
    virtual void vB4() {}
    virtual void vB8() {}
    virtual void update(int) {}
    virtual void vC0() {}
    virtual void vC4() {}
    virtual void vC8() {}
    virtual void vCC() {}
    void* groups;
    void* mgr;
    SndCfg* cfg;
    u32 v10, v14f;
    f32 a0, a1, a2, a3;
    f32 b0, b1, b2, b3, b4, b5;
    f32 vol;
    f32 pan;
    s8 v48;
    s8 countdown;
    u8 pad4A[6];
    s64 time;
    u32 v58;
    void* handle;
    u8 v60[0x100];
};''')
    edit(path, 'u32 fn_802AD3B0(void*, u32);', 'u32 fn_802AD3B0(void*, const char*);')
    edit(path, '    *(void**)p = lbl_80391780; \\',
         '    { SndPlay fe10_vptr_init; __builtin_memcpy(p, &fe10_vptr_init, sizeof(void*)); } \\')
    edit(path, '''        p = (SndPlay*)fn_8030E344(lbl_804CBFDC, 0x60, 0x20); \\
    } \\
    if (p != 0) { \\
        OBJ_BASE() \\
        *(void**)p = vt; \\
        { \\
            SndGuard g2(sMutex); \\
            u32 id = fn_802AD3B0(sGroups, *(u32*)((u8*)p->cfg + 4)); \\
            if (id != 0xFFFFFFFF) { \\
                fn_802B22B4((u8*)p->mgr + 0xC, &p->handle, id, 0); \\''',
         '''        p = (SndPlay*)fn_8030E344(lbl_804CBFDC, sizeof(SndPlay), 0x20); \\
    } \\
    if (p != 0) { \\
        OBJ_BASE() \\
        (void)(vt); \\
        { \\
            SndGuard g2(sMutex); \\
            u32 id = fn_802AD3B0(sGroups, p->cfg->label); \\
            if (id != 0xFFFFFFFF) { \\
                fn_802B22B4(fe10_sound_startable(p->mgr), &p->handle, id, 0); \\''')
    edit(path, '''            p = (SndPlay*)heapAlloc(0xE0); \\
            if (p != 0) { \\
                OBJ_BASE() \\
                *(void**)p = lbl_80391180; \\
                fn_802AB9E4(p->v60, sEffect, sMember60); \\
                { \\
                    SndGuard g2(sMutex); \\
                    u32 id = fn_802AD3B0(sGroups, *(u32*)((u8*)p->cfg + 4)); \\
                    if (id != 0xFFFFFFFF) { \\
                        fn_802B22B4(p->v60, &p->handle, id, 0); \\''',
         '''            p = (SndPlay*)heapAlloc(sizeof(SndPlay)); \\
            if (p != 0) { \\
                OBJ_BASE() \\
                fn_802AB9E4(p->v60, sEffect, sMember60); \\
                { \\
                    SndGuard g2(sMutex); \\
                    u32 id = fn_802AD3B0(sGroups, p->cfg->label); \\
                    if (id != 0xFFFFFFFF) { \\
                        fn_802B22B4(fe10_sound_startable(p->mgr), &p->handle, id, 0); \\''')
