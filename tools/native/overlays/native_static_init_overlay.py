"""Run the static initializers of the DOL's .ctors table that the native game depends on."""

from pathlib import Path

from native_call_overlay import Edit, GAME


# The console runs the 55 entries of .ctors in order before main. The native build has no such table, so
# an initializer the game needs is a constructor function with the priority 110 plus its position in the
# table (fn_8023FC24, entry 35, is set up by the archive overlay). Each entry is verified by the run
# of the bench, one at a time, not assumed.
STATIC_INITIALIZERS = (
    # Entry 18: the two resource holder objects of the camera scenes, with their vtables.
    ('rG_800A3D88/fn_800CCEEC.cpp', 'void fn_800CCEEC() {', 128),
    # Entry 20: the vtables of two objects whose class has its vptr first on x64 and at +0x44 on the Wii.
    ('rK_800CF8BC/fn_800CF890.cpp', 'void fn_800CF890() {', 130),
    # Entries 11, 13 and 14: the locks of the name table (lbl_803CD828), of lbl_803CD8A8 and of
    # lbl_803E4E88. As the archive lock, they write the vtable lbl_80380888 and name the mutex by the
    # address of the object plus 4, which the native threads key their mutexes by.
    ('auto/80070000/fn_800772EC.c', 'void fn_800772EC(void) {', 121),
    ('auto/80070000/fn_80079990.c', 'void fn_80079990(void) {', 123),
    ('auto/80080000/fn_80089494.c', 'void fn_80089494(void) {', 124),
    # Entry 38: the sound manager (sndmgr.h): its locks, the nw4r objects (fe10_construct_sound_objects,
    # native_audio_lifecycle_overlay.py) and the faders. fn_8024CF54 uses them all. The nw4r library's own
    # entries (40 to 48) are the native nw4r objects' C++ initializers, which the C runtime runs.
    ('rS_8023FD30/fn_8025EBF0.cpp', 'void fn_8025EBF0(void) {', 148),
)


def static_init_edits(edit: Edit) -> None:
    edit(GAME / 'rK_800CF8BC/fn_800CF890.cpp', 'struct GObj44 { u8 pad[0x44]; void* vt; };',
         'struct GObj44 { void* vt; u8 pad[0x44]; };')
    for relative, signature, priority in STATIC_INITIALIZERS:
        edit(GAME / relative, signature, f'__attribute__((constructor({priority}))) {signature}')


# Entry 20's objects name the files of their scene with the virtual call vcall (slot 9), which returns
# a string. The generated code declares it s32 and widens it into the 32-bit argument of fn_8023F1A0.
def scene_object_edits(edit: Edit) -> None:
    path = GAME.parent / 'game/auto/800C0000/fn_800CE018.cpp'
    edit(path, 'virtual s32 vcall();', 'virtual const char* vcall();')
    edit(path, 'FE10_PROTO void fn_8023F1A0(p32arg, s32);', 'void fn_8023F1A0(const char*, s32);')


# The save record's log entries are cleared through a pointer to member that the sources name LogE::clear.
# The original passes fn_8024CCAC (0x8039110C: delta 0, no virtual index), which stores -1 in the byte at +8.
def save_log_edits(edit: Edit) -> None:
    edit(GAME / 'rS_8023FD30/fn_80244D90.cpp', '    void clear();\n    u8 pad[0x18];',
         '    void clear() { pad[8] = 0xFF; }\n    u8 pad[0x18];')


# The error thread (fn_80022CCC) keeps a DVD status result in the user pointer of its command block,
# which is at +0x30 in the native record (+0x2C on the Wii), and fn_80022CB8 receives the result as an int.
def drive_status_edits(edit: Edit) -> None:
    path = Path('src/game/auto/80020000/fn_80022CB8.c')
    edit(path, 'void fn_80022CB8(s8 *arg0, s8 *arg1) {', 'void fn_80022CB8(s32 arg0, s8 *arg1) {')
    edit(path, 'temp_r5 = M2C_FIELD(arg1, s8 **, 0x2C);', 'temp_r5 = M2C_FIELD(arg1, s8 **, 0x30);')
    edit(path, 'M2C_FIELD(arg1, s8 **, 0x2C) = arg0;', 'M2C_FIELD(arg1, s8 **, 0x30) = (s8 *) (long long) arg0;')


# The idle function of the game (fn_800227BC) runs the process tree 9 in an endless loop without a call
# into the OS. On the console the interrupts preempt it, as it has the worst priority. The native threads
# take turns, so the loop yields to a thread made ready by another host thread (a DVD callback) once per
# run of the tree, which is a safe point.
def idle_edits(edit: Edit) -> None:
    path = Path('src/game/auto/80020000/fn_800227BC.c')
    edit(path, 'FE10_PROTO void fn_80083B58(int);',
         'FE10_PROTO void fn_80083B58(int);\nvoid fe10_os_idle_yield(void);')
    edit(path, '    fn_80083B58(9);\n    goto loop_1;', '    fn_80083B58(9);\n    fe10_os_idle_yield();\n    goto loop_1;')
