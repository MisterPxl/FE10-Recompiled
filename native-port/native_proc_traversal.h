#ifndef FE10_NATIVE_PROC_TRAVERSAL_H
#define FE10_NATIVE_PROC_TRAVERSAL_H

struct Proc;

#ifdef __cplusplus
extern "C" {
#endif

typedef void (*Fe10ProcVisit)(struct Proc*);
void fn_80083E20(Fe10ProcVisit visit);
void fn_80083E90(void* script, Fe10ProcVisit visit);

#ifdef __cplusplus
}
#endif

#endif
