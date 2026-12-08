/* Windows probe for the priority scheduler of native-port/windows_threads.c. Every scenario runs on the
 * single-runner model of the Wii OS, so each expected event order is exact. */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>

#include <stdint.h>
#include <stdio.h>
#include <string.h>

int fn_8031FC48(void *thread, void *(*entry)(void *), void *argument, void *stack_top, unsigned int stack_size,
                int priority, unsigned short attributes);
int fn_803202B0(void *thread);
int fn_80320548(void *thread);
int fn_8031F6A8(void *thread);
int fn_8031F6BC(void *thread);
void fn_8031FF98(void *thread);
void fn_80320978(int64_t ticks);
void *fn_8031F69C(void);
void *fn_803208BC(void *(*function)(void *), void *argument, void *stack, unsigned int stack_size);
void fn_8031DD0C(void *mutex);
void fn_8031DD44(void *mutex);
void fn_8031DE20(void *mutex);
int fn_8031DF54(void *mutex);
void fn_8031D224(void *queue, void *buffer, int count);
int fn_8031D284(void *queue, void *message, int flags);
int fn_8031D34C(void *queue, void **message, int flags);
void OSInitSemaphore(void *semaphore, int count);
int fn_8031F2B4(void *semaphore);
int fn_8031F324(void *semaphore);
void OSYieldThread(void);

enum { TICKS_PER_MS = 243000000 / 4 / 1000 };

typedef struct { _Alignas(16) unsigned char bytes[0x318]; } Storage;
static Storage thread_a, thread_b, thread_c, thread_d, thread_low, thread_high, thread_mid, thread_worker;
static Storage mutex_m, queue_in, queue_out, semaphore, mutex_free;
static char log_text[128];
static int failures;

static void note(char c)
{
    size_t n = strlen(log_text);
    if (n + 1 < sizeof log_text) { log_text[n] = c; log_text[n + 1] = 0; }
}

static void sleep_ms(int ms) { fn_80320978((int64_t)ms * TICKS_PER_MS); }

static void create(Storage *s, void *(*entry)(void *), int priority, void *argument)
{
    if (!fn_8031FC48(s, entry, argument, s, 0x1000, priority, 1)) {
        printf("FAIL: create at priority %d\n", priority);
        failures++;
    }
}

static void expect(const char *name, const char *want)
{
    const int ok = strcmp(log_text, want) == 0;
    printf("%s %s: got \"%s\"%s%s%s\n", ok ? "PASS" : "FAIL", name, log_text, ok ? "" : ", want \"", ok ? "" : want,
           ok ? "" : "\"");
    failures += !ok;
    log_text[0] = 0;
}

static void check(const char *name, int condition)
{
    printf("%s %s\n", condition ? "PASS" : "FAIL", name);
    failures += !condition;
}

static void *log_a(void *x) { (void)x; note('A'); return 0; }
static void *log_b(void *x) { (void)x; note('B'); return 0; }
static void *log_c(void *x) { (void)x; note('C'); return 0; }

static void *low_thread(void *x)
{
    (void)x;
    fn_8031DD44(&mutex_m);
    note('l');
    fn_803202B0(&thread_high);
    fn_803202B0(&thread_mid);
    note('k');
    fn_8031DE20(&mutex_m);
    note('z');
    return 0;
}

static void *high_thread(void *x)
{
    (void)x;
    note('h');
    fn_8031DD44(&mutex_m);
    note('H');
    fn_8031DE20(&mutex_m);
    return 0;
}

static void *mid_thread(void *x) { (void)x; note('M'); return 0; }

static void *looping(void *x)
{
    (void)x;
    for (;;) {
        note('d');
        sleep_ms(1);
    }
}

static void *semaphore_waiter(void *x)
{
    (void)x;
    fn_8031F2B4(&semaphore);
    note('w');
    return 0;
}

static void *idler(void *x)
{
    (void)x;
    note('i');
    for (;;) sleep_ms(1);
}

static void *consumer(void *x)
{
    (void)x;
    uintptr_t sum = 0;
    for (;;) {
        void *m;
        fn_8031D34C(&queue_in, &m, 1);
        if (!m) break;
        sum += (uintptr_t)m;
    }
    fn_8031D284(&queue_out, (void *)sum, 1);
    return 0;
}

static void *echo(void *x)
{
    (void)x;
    for (;;) {
        void *m;
        fn_8031D34C(&queue_in, &m, 1);
        fn_8031D284(&queue_out, m, 1);
        if (!m) return 0;
    }
}

int main(void)
{
    /* Priorities are better when lower; the first caller is the main thread at priority 16. */
    check("the main thread has an identity", fn_8031F69C() != NULL);
    check("a thread that was never created is terminated", fn_8031F6BC(&thread_a) == 1);

    create(&thread_a, log_a, 5, 0);
    check("a created thread starts suspended", fn_8031F6A8(&thread_a) == 1);
    note('m');
    fn_803202B0(&thread_a);
    note('n');
    expect("a better thread preempts at resume", "mAn");
    check("it ran to the end", fn_8031F6BC(&thread_a) == 1);

    create(&thread_b, log_b, 16, 0);
    fn_803202B0(&thread_b);
    note('x');
    OSYieldThread();
    note('y');
    expect("an equal thread waits for a yield", "xBy");

    create(&thread_c, log_c, 20, 0);
    fn_803202B0(&thread_c);
    note('p');
    sleep_ms(5);
    note('q');
    expect("a worse thread runs while the better one sleeps", "pCq");

    fn_8031DD0C(&mutex_m);
    create(&thread_low, low_thread, 20, 0);
    create(&thread_high, high_thread, 5, 0);
    create(&thread_mid, mid_thread, 10, 0);
    fn_803202B0(&thread_low);
    sleep_ms(20);
    expect("a mutex owner inherits the priority of its waiter", "lhkHMz");

    create(&thread_d, looping, 10, 0);
    fn_803202B0(&thread_d);
    fn_80320548(&thread_d);
    check("a suspended thread reports it", fn_8031F6A8(&thread_d) == 1);
    sleep_ms(8);
    fn_803202B0(&thread_d);
    fn_80320548(&thread_d);
    fn_803202B0(&thread_d);
    note('.');
    fn_8031FF98(&thread_d);
    check("a cancelled thread is terminated", fn_8031F6BC(&thread_d) == 1);
    sleep_ms(8);
    expect("a suspended thread does not run, a cancelled one stops", "dd.");

    OSInitSemaphore(&semaphore, 0);
    create(&thread_worker, semaphore_waiter, 10, 0);
    fn_803202B0(&thread_worker);
    note('m');
    fn_8031F324(&semaphore);
    note('n');
    expect("a signal wakes a better waiter at once", "mwn");

    fn_803208BC(idler, 0, 0, 0);
    sleep_ms(6);
    fn_803208BC(0, 0, 0, 0);
    expect("the idle thread runs when nothing else can", "i");

    fn_8031DD0C(&mutex_free);
    check("a free mutex can be tried", fn_8031DF54(&mutex_free) == 1);
    check("a recursive try works", fn_8031DF54(&mutex_free) == 1);
    fn_8031DE20(&mutex_free);
    fn_8031DE20(&mutex_free);

    fn_8031D224(&queue_in, 0, 2);
    fn_8031D224(&queue_out, 0, 2);
    create(&thread_worker, consumer, 12, 0);
    fn_803202B0(&thread_worker);
    uintptr_t want = 0;
    for (uintptr_t i = 1; i <= 50; ++i) {
        fn_8031D284(&queue_in, (void *)i, 1);
        want += i;
    }
    fn_8031D284(&queue_in, 0, 1);
    void *sum = 0;
    fn_8031D34C(&queue_out, &sum, 1);
    check("a full queue blocks the sender and every message arrives", (uintptr_t)sum == want);
    check("a non-blocking receive on an empty queue fails", fn_8031D34C(&queue_out, &sum, 0) == 0);

    create(&thread_worker, echo, 8, 0);
    fn_803202B0(&thread_worker);
    const DWORD start = GetTickCount();
    enum { ROUNDS = 20000 };
    int ok = 1;
    for (uintptr_t i = 1; i <= ROUNDS; ++i) {
        void *back = 0;
        fn_8031D284(&queue_in, (void *)i, 1);
        fn_8031D34C(&queue_out, &back, 1);
        ok &= (uintptr_t)back == i;
    }
    fn_8031D284(&queue_in, 0, 1);
    void *last;
    fn_8031D34C(&queue_out, &last, 1);
    const DWORD elapsed = GetTickCount() - start;
    check("20000 round trips keep their order", ok);
    printf("INFO: %u ms for %d round trips (%d thread switches)\n", (unsigned)elapsed, (int)ROUNDS, 2 * (int)ROUNDS);

    printf("%s\n", failures ? "FAILED" : "ALL PASSED");
    return failures != 0;
}
