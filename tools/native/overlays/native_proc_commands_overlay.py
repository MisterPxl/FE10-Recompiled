"""Run the group 2 Proc commands (lbl_8037DD18) on native and Wii scripts alike.

The handlers of rC2_8005259C/fn_800539F8.cpp read the script through ``ScriptCtx::pc``, a u32 pointer at
offset 4 of the procedure. On the PC the procedure starts with pointer-sized fields and a native script has
one pointer-sized slot per Wii word (native_dol_proc_scripts.py), so the port reads the command and its
operands through the interpreter accessors of native-port/proc_script.h. Each handler keeps the effect of
the console one; the original code stays in the #else branch.
"""

from native_call_overlay import Edit, GAME
from native_compat_overlay import target_pc

COMMANDS = GAME / 'rC2_8005259C/fn_800539F8.cpp'

CONSOLE = '''extern "C" int fn_80053AEC(ScriptCtx* c) {
    u32 w = *c->pc;
    if ((w >> 24) == lbl_803CA870.b0c) {
        fn_80083DC4(c, (w >> 16) & 0xff);
    }
    c->pc++;
    return 1;
}

extern "C" int fn_80053B4C(ScriptCtx* c) {
    if (lbl_804CB728 == 9) {
        fn_80083DC4(c, (*c->pc >> 16) & 0xff);
    }
    c->pc++;
    return 1;
}

extern "C" int fn_80053BA0(ScriptCtx* c) {
    c->pc++;
    return 1;
}

extern "C" int fn_80053BB4(ScriptCtx* c) {
    c->pc++;
    return 1;
}

typedef void (*ScriptFn)(ScriptCtx*);
extern "C" int fn_80053BC8(ScriptCtx* c) {
    if (lbl_804CB728 == 9) {
        ScriptFn f = (ScriptFn)c->pc[1];
        c->pc += 2;
        f(c);
        c->pc -= 2;
    }
    c->pc += 2;
    return 1;
}

extern "C" int fn_80053C30(ScriptCtx* c) {
    fn_800310E4((const char*)c->pc[1], 0, 0x28, 0);
    c->pc += 2;
    return 1;
}

extern "C" int fn_80053C80(ScriptCtx* c) {
    fn_800310E4(fn_800D0864((const char*)c->pc[1]), 0, 0x28, 0);
    c->pc += 2;
    return 1;
}

extern "C" int fn_80053CD4(ScriptCtx* c) {
    if (fn_8012FCD8(0)) {
        return 0;
    }
    c->pc++;
    return 1;
}

extern "C" int fn_80053D24(ScriptCtx* c) {
    c->pc++;
    return 1;
}

extern "C" int fn_80053D38(ScriptCtx* c) {
    c->pc++;
    return 1;
}

extern "C" int fn_80053D4C(ScriptCtx* c) {
    c->pc++;
    return 1;
}

extern "C" int fn_80053D60(ScriptCtx* c) {
    fn_800CD4A4((s16)(*c->pc >> 16));
    c->pc++;
    return 1;
}
'''

# fn_80053BC8 moves pc past the command, calls the function, then takes the two words back and adds them
# again: the callee sees the next command and its own moves are kept. A label jump (fn_80083DC4) lands on
# the label command and the handler then steps over it, as on the console.
PORT = '''#include "proc_script.h"

static Proc* fe10_group2_proc(ScriptCtx* c) {
    return reinterpret_cast<Proc*>(c);
}

static u32 fe10_group2_word(ScriptCtx* c) {
    return fe10_proc_script_word(fe10_proc_current(fe10_group2_proc(c)), 0);
}

static int fe10_group2_next(ScriptCtx* c, unsigned int slots) {
    fe10_proc_advance(fe10_group2_proc(c), slots);
    return 1;
}

extern "C" int fn_80053AEC(ScriptCtx* c) {
    u32 w = fe10_group2_word(c);
    if ((w >> 24) == lbl_803CA870.b0c) {
        fn_80083DC4(c, (w >> 16) & 0xff);
    }
    return fe10_group2_next(c, 1);
}

extern "C" int fn_80053B4C(ScriptCtx* c) {
    if (lbl_804CB728 == 9) {
        fn_80083DC4(c, (fe10_group2_word(c) >> 16) & 0xff);
    }
    return fe10_group2_next(c, 1);
}

extern "C" int fn_80053BA0(ScriptCtx* c) {
    return fe10_group2_next(c, 1);
}

extern "C" int fn_80053BB4(ScriptCtx* c) {
    return fe10_group2_next(c, 1);
}

typedef void (*ScriptFn)(ScriptCtx*);
extern "C" int fn_80053BC8(ScriptCtx* c) {
    if (lbl_804CB728 == 9) {
        ScriptFn f = reinterpret_cast<ScriptFn>(
            fe10_proc_script_callback(fe10_proc_current(fe10_group2_proc(c)), 1));
        if (!f) return 0;
        fe10_group2_next(c, 2);
        f(c);
        return 1;
    }
    return fe10_group2_next(c, 2);
}

extern "C" int fn_80053C30(ScriptCtx* c) {
    const char* name = static_cast<const char*>(
        fe10_proc_script_reference(fe10_proc_current(fe10_group2_proc(c)), 1));
    fn_800310E4(name, 0, 0x28, 0);
    return fe10_group2_next(c, 2);
}

extern "C" int fn_80053C80(ScriptCtx* c) {
    const char* name = static_cast<const char*>(
        fe10_proc_script_reference(fe10_proc_current(fe10_group2_proc(c)), 1));
    fn_800310E4(fn_800D0864(name), 0, 0x28, 0);
    return fe10_group2_next(c, 2);
}

extern "C" int fn_80053CD4(ScriptCtx* c) {
    if (fn_8012FCD8(0)) {
        return 0;
    }
    return fe10_group2_next(c, 1);
}

extern "C" int fn_80053D24(ScriptCtx* c) {
    return fe10_group2_next(c, 1);
}

extern "C" int fn_80053D38(ScriptCtx* c) {
    return fe10_group2_next(c, 1);
}

extern "C" int fn_80053D4C(ScriptCtx* c) {
    return fe10_group2_next(c, 1);
}

extern "C" int fn_80053D60(ScriptCtx* c) {
    fn_800CD4A4((s16)(fe10_group2_word(c) >> 16));
    return fe10_group2_next(c, 1);
}
'''


def proc_command_edits(edit: Edit) -> None:
    edit(COMMANDS, CONSOLE, target_pc(PORT, CONSOLE))
