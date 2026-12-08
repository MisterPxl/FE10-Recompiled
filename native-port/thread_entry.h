#ifndef FE10_NATIVE_THREAD_ENTRY_H
#define FE10_NATIVE_THREAD_ENTRY_H

typedef void *(*Fe10ThreadEntry)(void *);

#ifdef __cplusplus
extern "C" {
#endif

int fn_8031FC48(void *thread, Fe10ThreadEntry entry, void *argument,
               void *stack_top, unsigned int stack_size, int priority, unsigned short attributes);
int fn_803202B0(void *thread);

#ifdef __cplusplus
}

template<void (*Worker)(void *)>
inline void *fe10_void_thread(void *argument)
{
    Worker(argument);
    return 0;
}

template<void (*Worker)()>
inline void *fe10_void_thread(void *)
{
    Worker();
    return 0;
}
#endif

#endif
