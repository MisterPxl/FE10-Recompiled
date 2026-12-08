/* Included by the Proc interpreter after the scheduler type is declared. */

#include "native_text_draw_proc.h"

namespace {
struct WiiScripts {
    __UINTPTR_TYPE__ start;
    __SIZE_TYPE__ bytes;
    Fe10ProcWiiResolver data;
    Fe10ProcWiiResolver code;
};

WiiScripts wiiScripts;

bool is_wii_command(const void *command) {
    __UINTPTR_TYPE__ p = reinterpret_cast<__UINTPTR_TYPE__>(command);
    return p >= wiiScripts.start && p - wiiScripts.start < wiiScripts.bytes;
}

__SIZE_TYPE__ wii_bytes_left(const void *command) {
    return wiiScripts.bytes - (reinterpret_cast<__UINTPTR_TYPE__>(command) - wiiScripts.start);
}

__UINTPTR_TYPE__ script_slot(const void *command, unsigned int slot) {
    if (!command) return 0;
    const unsigned char *p = static_cast<const unsigned char *>(command);
    if (is_wii_command(command)) {
        if (slot >= wii_bytes_left(command) / 4) return 0;
        return fe10_ld32(p + slot * 4);
    }
    __UINTPTR_TYPE__ value;
    __builtin_memcpy(&value, p + slot * sizeof(void *), sizeof(value));
    return value;
}

void *script_reference(const void *command, unsigned int slot, bool callback) {
    __UINTPTR_TYPE__ ref = script_slot(command, slot);
    if (!ref || !is_wii_command(command)) return reinterpret_cast<void *>(ref);
    Fe10ProcWiiResolver resolve = callback ? wiiScripts.code : wiiScripts.data;
    return resolve(static_cast<__UINT32_TYPE__>(ref));
}

template <typename Callback>
Callback script_callback(const void *command, unsigned int slot) {
    return reinterpret_cast<Callback>(script_reference(command, slot, true));
}
}

extern "C" {
int fe10_proc_bind_wii_scripts(const void *start, __SIZE_TYPE__ bytes,
                              Fe10ProcWiiResolver data, Fe10ProcWiiResolver code) {
    __UINTPTR_TYPE__ p = reinterpret_cast<__UINTPTR_TYPE__>(start);
    if ((!start && bytes) || (start && (!data || !code || bytes < 4 || p % 4 || bytes % 4)) ||
        bytes > __UINTPTR_MAX__ - p) {
        return 0;
    }
    wiiScripts.start = p;
    wiiScripts.bytes = bytes;
    wiiScripts.data = data;
    wiiScripts.code = code;
    return 1;
}

__UINT32_TYPE__ fe10_proc_script_word(const void *command, unsigned int slot) {
    return static_cast<__UINT32_TYPE__>(script_slot(command, slot));
}

void *fe10_proc_script_reference(const void *command, unsigned int slot) {
    return script_reference(command, slot, false);
}

void *fe10_proc_resolve_wii_code(__UINT32_TYPE__ address) {
    return address && wiiScripts.code ? wiiScripts.code(address) : 0;
}

const void *fe10_proc_current(Proc *proc) {
    return proc->cur;
}

void *fe10_proc_script_callback(const void *command, unsigned int slot) {
    return script_reference(command, slot, true);
}

const void *fe10_proc_script_next(const void *command, unsigned int slots) {
    if (!command || slots == 0) return 0;
    const unsigned char *p = static_cast<const unsigned char *>(command);
    if (is_wii_command(command)) {
        if (slots >= wii_bytes_left(command) / 4) return 0;
        return p + slots * 4;
    }
    return p + slots * sizeof(void *);
}

void fe10_proc_advance(Proc *proc, unsigned int slots) {
    proc->cur = (u32 *)fe10_proc_script_next(proc->cur, slots);
}

void fe10_proc_jump_to_label(Proc *proc, int label) {
    const void *command = proc->script;
    while (command) {
        u32 word = fe10_proc_script_word(command, 0);
        if (word == 0) return;
        if ((word & 0xFFF) == 1 && (s16)(word >> 16) == label) {
            proc->cur = (u32 *)command;
            proc->loop = 0;
            return;
        }
        command = fe10_proc_script_next(command, (word >> 12) & 0xF);
    }
}
}

extern "C" {
void fn_800106AC(int, void *, void *);
void fn_800C835C(int, int);
u32 fn_800C7F90(void);
u32 fn_800C9020(void);
u32 fn_8007857C(void);
int fn_800785FC(const char *, u32);
void fn_800787E4(void);
void *fn_80076F54(const char *);
void fn_8009E554(void *, void *);
void fn_800CDF54(void);
void fn_800CDF7C(void);
int fn_80011E20(void);
int fn_8023F87C(void);
int fn_80257740(void);
void fn_80081A90(Proc *);
void fn_8023FC00(void);
void fn_8023FC0C(void);
extern unsigned char lbl_803CAB38[0x988];

int fe10_proc_group1_command(Proc *proc, unsigned int opcode) {
    static const unsigned char lengths[] = {3, 2, 2, 2, 1, 3, 1, 2, 1, 2, 2,
                                             2, 2, 2, 2, 1, 1, 1, 1, 1, 1};
    const void *command = proc->cur;
    const u32 word = fe10_proc_script_word(command, 0);
    if (opcode >= sizeof(lengths) || ((word >> 12) & 0xF) != lengths[opcode]) return 0;
    const s16 argument = static_cast<s16>(word >> 16);
    switch (opcode) {
    case 0:
    case 7: {
        void *callback = script_reference(command, 1, true);
        void *context = opcode == 7 ? proc : fe10_proc_script_reference(command, 2);
        if (!callback || (opcode == 0 && !context && fe10_proc_script_word(command, 2) != 0)) return 0;
        fn_800106AC(argument, callback, context);
        fe10_proc_advance(proc, opcode == 7 ? 2 : 3);
        return 1;
    }
    case 1:
        fe10_proc_advance(proc, 2);
        return 1;
    case 2:
    case 3: {
        u8 channel = static_cast<u8>(argument);
        fn_800C835C(channel, static_cast<s32>(fe10_proc_script_word(command, 1)));
        fe10_proc_advance(proc, 2);
        return opcode == 3 || channel != 7;
    }
    case 4:
        if (fn_800C7F90() != 0) return 0;
        break;
    case 5: {
        const char *name = static_cast<const char *>(fe10_proc_script_reference(command, 1));
        if (!name) return 0;
        const s32 amount = static_cast<s32>(fe10_proc_script_word(command, 2));
        fe10_proc_advance(proc, 3);
        fn_800785FC(name, amount < 0 ? fn_8007857C() : static_cast<u32>(amount));
        return 1;
    }
    case 6:
        fn_800787E4();
        break;
    case 8:
        if (fn_800C9020() != 0) return 0;
        break;
    case 9:
    case 10:
    case 11: {
        char *name = static_cast<char *>(fe10_proc_script_reference(command, 1));
        if (!name) return 0;
        fe10_proc_advance(proc, 2);
        bool exists = fn_80076F54(name) != 0;
        if (opcode == 11) {
            if (!exists) return 1;
            fn_8009E554(name, proc);
            return 0;
        }
        if (exists == (opcode == 9)) fe10_proc_jump_to_label(proc, static_cast<u8>(argument));
        return 1;
    }
    case 12: {
        if (is_wii_command(command)) {
            u32 address = fe10_proc_script_word(command, 1);
            if (!address) return 0;
            fe10_proc_advance(proc, 2);
            return fn_80177284(address, proc) != 0;
        }
        Fe10TextDrawCallback callback = script_callback<Fe10TextDrawCallback>(command, 1);
        if (!callback) return 0;
        fe10_proc_advance(proc, 2);
        return fe10_native_register_draw(callback, proc) != 0;
    }
    case 13:
    case 14:
        fe10_proc_advance(proc, 2);
        if (opcode == 13) fn_800CDF54();
        else fn_800CDF7C();
        return 1;
    case 15:
        if (fn_80011E20() != 0) return 0;
        break;
    case 16:
        if (fn_8023F87C() == 0) return 0;
        break;
    case 17:
        lbl_803CAB38[0x9C] = static_cast<u8>(argument);
        break;
    case 18:
        if (fn_80257740() == 0) return 0;
        break;
    case 19:
        fn_80081A90(proc);
        return 1;
    case 20:
        fn_8023FC00();
        fn_8023FC0C();
        break;
    default:
        return 0;
    }
    fe10_proc_advance(proc, 1);
    return 1;
}
}
