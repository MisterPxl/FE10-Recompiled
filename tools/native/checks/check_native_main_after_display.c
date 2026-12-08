/* Windows probe: the compiled main() of the complete native link starts from the compiled
 * program entry and runs until it reaches a function the port has not provided or crashes.
 * Every unresolved function is linked to a fixture that reports its name and the call stack,
 * then ends the process. A fault reports its address, the access and the call stack. */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>

#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>

bool fe10_aurora_start(const char *disc, bool headless);
void fe10_aurora_stop(void);
int fe10_smoke_main(void);

extern void *lbl_804CB0F4;
extern volatile unsigned int lbl_804CB5F4;

static const char *image_base(void) { return (const char *)GetModuleHandleA(NULL); }

static void print_frames(void)
{
    void *frames[24];
    const USHORT count = CaptureStackBackTrace(0, 24, frames, NULL);
    for (USHORT i = 0; i < count; ++i)
        printf("FRAME %u: 0x%llx\n", (unsigned)i,
               (unsigned long long)((const char *)frames[i] - image_base()));
}

/* Walk the faulting thread with the unwind data of the images, as the handler's own stack is not it. */
static void print_fault_frames(CONTEXT context)
{
    const char *base = image_base();
    const IMAGE_NT_HEADERS *headers = (const IMAGE_NT_HEADERS *)(base + ((const IMAGE_DOS_HEADER *)base)->e_lfanew);
    const DWORD64 size = headers->OptionalHeader.SizeOfImage;
    if (!context.Rip) {
        /* A call through a null pointer: the return address is on top of the stack. */
        puts("NULL CALL");
        context.Rip = *(const DWORD64 *)context.Rsp;
        context.Rsp += 8;
    }
    for (unsigned i = 0; i < 24 && context.Rip; ++i) {
        const DWORD64 offset = context.Rip - (DWORD64)base;
        if (offset < size)
            printf("FRAME %u: 0x%llx\n", i, (unsigned long long)offset);
        else
            printf("EXTERNAL %u: 0x%llx\n", i, (unsigned long long)context.Rip);
        DWORD64 image = 0, frame = 0;
        PVOID handler_data = NULL;
        PRUNTIME_FUNCTION entry = RtlLookupFunctionEntry(context.Rip, &image, NULL);
        if (!entry) {
            context.Rip = *(const DWORD64 *)context.Rsp;
            context.Rsp += 8;
        } else {
            RtlVirtualUnwind(UNW_FLAG_NHANDLER, image, context.Rip, entry, &context, &handler_data, &frame, NULL);
        }
    }
}

void fe10_os_visit_threads(void (*visit)(void *key, int state, int base, int priority, int suspend, void *host,
                                         const char *waiting));

static void visit_thread(void *key, int state, int base, int priority, int suspend, void *host, const char *waiting)
{
    static const char *const names[] = {"free", "ready", "running", "waiting", "dead"};
    printf("THREAD %p %s%s%s base %d priority %d suspend %d\n", key, names[state], *waiting ? " " : "", waiting,
           base, priority, suspend);
    if (!host || state == 4) return;
    /* A thread of the compiled game is stopped where it waits and unwound like a faulting one. */
    SuspendThread(host);
    CONTEXT context = {.ContextFlags = CONTEXT_CONTROL | CONTEXT_INTEGER};
    if (GetThreadContext(host, &context)) print_fault_frames(context);
    ResumeThread(host);
}

/* A game that neither calls a missing function nor faults may be waiting for good. */
static DWORD WINAPI watchdog(void *seconds)
{
    Sleep((DWORD)(uintptr_t)seconds * 1000);
    printf("WATCHDOG: no missing call and no fault after %u s\n", (unsigned)(uintptr_t)seconds);
    fe10_os_visit_threads(visit_thread);
    printf("STATE: main thread token %s; lbl_804CB5F4 0x%x\n", lbl_804CB0F4 ? "set" : "NULL",
           (unsigned)lbl_804CB5F4);
    fflush(stdout);
    TerminateProcess(GetCurrentProcess(), 5);
    return 0;
}

static LONG WINAPI report_crash(EXCEPTION_POINTERS *info)
{
    const EXCEPTION_RECORD *record = info->ExceptionRecord;
    /* Informational and C++ exceptions are not faults. */
    if ((record->ExceptionCode & 0xF0000000) != 0xC0000000)
        return EXCEPTION_CONTINUE_SEARCH;

    printf("CRASH: code 0x%08lx at 0x%llx", record->ExceptionCode,
           (unsigned long long)record->ExceptionAddress);
    if (record->ExceptionCode == EXCEPTION_ACCESS_VIOLATION && record->NumberParameters >= 2)
        printf(", %s address 0x%llx",
               record->ExceptionInformation[0] == 8 ? "executing" : record->ExceptionInformation[0] ? "writing" : "reading",
               (unsigned long long)record->ExceptionInformation[1]);
    printf("\n");
    print_fault_frames(*info->ContextRecord);
    fflush(stdout);
    ExitProcess(4);
}

_Noreturn void fe10_fixture_hit(const char *name)
{
    printf("FIXTURE HIT: %s\n", name);
    print_frames();
    printf("STATE: main thread token %s; lbl_804CB5F4 0x%x\n",
           lbl_804CB0F4 ? "set" : "NULL", (unsigned)lbl_804CB5F4);
    fflush(stdout);
    /* No orderly shutdown here: closing Aurora's DVD completes the reads still in flight, and the game's
     * archive read callback (fn_8023BB70) queues the next chunk from inside it (rd4 -> fn_802F6BA8), so
     * fe10_aurora_stop() never returned when a fixture hit during a file load (watchdog, exit code 5, in
     * check-20261205-x64-sjis and check-20261206-x64-axsdk). The report is written: end the process. */
    TerminateProcess(GetCurrentProcess(), 0);
    for (;;) {}
}

int main(int argc, char **argv)
{
    if (argc != 2) {
        fprintf(stderr, "usage: check_main_after_display DISC\n");
        return 2;
    }
    if (!fe10_aurora_start(argv[1], true)) {
        fprintf(stderr, "FAIL: mount local disc through Aurora\n");
        return 1;
    }
    AddVectoredExceptionHandler(1, report_crash);
    const char *limit = getenv("FE10_WATCHDOG_SECONDS");
    CreateThread(NULL, 0, watchdog, (void *)(uintptr_t)(limit ? atoi(limit) : 20), 0, NULL);
    puts("main: starting the compiled program entry");
    fflush(stdout);
    fe10_smoke_main();
    puts("main returned");
    fe10_aurora_stop();
    return 0;
}
