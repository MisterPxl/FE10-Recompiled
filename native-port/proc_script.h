#ifndef FE10_NATIVE_PROC_SCRIPT_H
#define FE10_NATIVE_PROC_SCRIPT_H

typedef struct Proc Proc;
typedef int (*Fe10ProcCommand)(Proc *);
typedef void *(*Fe10ProcWiiResolver)(__UINT32_TYPE__ address);

#ifdef __cplusplus
extern "C" {
#endif

/* Register the mapped range containing big-endian Wii scripts before starting
 * the scheduler. With no registered range, scripts are native void* arrays. */
int fe10_proc_bind_wii_scripts(const void *start, __SIZE_TYPE__ bytes,
                              Fe10ProcWiiResolver data, Fe10ProcWiiResolver code);
void fe10_proc_reset_dispatch(void);
int fe10_proc_group1_command(Proc *proc, unsigned int opcode);
void fe10_proc_register_group1(void);
__UINT32_TYPE__ fe10_proc_script_word(const void *command, unsigned int slot);
void *fe10_proc_script_reference(const void *command, unsigned int slot);
void *fe10_proc_resolve_wii_code(__UINT32_TYPE__ address);
/* The command the procedure runs next, and a function operand of a command (Wii or native). */
const void *fe10_proc_current(Proc *proc);
void *fe10_proc_script_callback(const void *command, unsigned int slot);
const void *fe10_proc_script_next(const void *command, unsigned int slots);
void fe10_proc_advance(Proc *proc, unsigned int slots);
void fe10_proc_jump_to_label(Proc *proc, int label);

#ifdef __cplusplus
}
#endif

#endif
