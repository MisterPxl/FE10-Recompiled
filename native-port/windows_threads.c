/* Wii OS threads on Windows.
 *
 * The Wii runs one thread at a time on its single core and always the runnable thread of the best
 * priority (0 is the best, 31 the worst). Threads of equal priority never share time: a running thread
 * keeps the core until it blocks, suspends itself, yields or is preempted by a better one. The game relies
 * on that order, so this file keeps it.
 *
 * Every OSThread gets a host thread, but only the thread that holds the baton (`current`) runs game code.
 * Each host thread waits on its own gate event; handing over the baton signals the next gate. State is
 * protected by one lock that is released while a thread waits for its gate. Switching happens where the
 * Wii switches: inside the calls that block a thread or make another one runnable. A timer thread makes
 * sleeping threads runnable again; a better thread woken that way runs at the next call into this file,
 * since a running game thread cannot be interrupted from outside.
 *
 * Wait queues are ordered by priority, behind threads of equal priority, and a mutex owner inherits the
 * priority of its best waiter, as in the SDK (and as previouslevelgames/recharged does, CC0).
 * The OSThread, OSMutex, OSMessageQueue and OSSemaphore storage the game provides is only a key: the
 * native layout differs from the Wii one, so the state lives here.
 */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "os_clock.h"

_Noreturn void OSPanic(const char *file, int line, const char *format, ...);
#define PANIC(text) OSPanic(__FILE__, __LINE__, text)

enum {
    PRIORITY_MAX = 31,
    MAIN_PRIORITY = 16,
    HOST_STACK_BYTES = 4 << 20,
    BUCKETS = 256,
    MAIN_RECORD_BYTES = 0x318,
};

enum { STATE_FREE, STATE_READY, STATE_RUNNING, STATE_WAITING, STATE_DEAD };
enum { KIND_MUTEX = 1, KIND_QUEUE, KIND_SEMAPHORE, KIND_THREAD_QUEUE };

typedef struct Thread Thread;
typedef struct Object Object;
typedef struct Wait { Thread *head, *tail; } Wait;

struct Thread {
    void *key;
    void *(*entry)(void *);
    void *argument;
    HANDLE host, gate;
    int base, priority, suspend, state;
    bool started, detached, cancelled, host_wait;
    uint64_t order;
    Wait *list;
    Thread *next, *prev;
    Object *blocked, *held;
    void *value;
    Wait joiners;
    int64_t wake_at;
    Thread *hash_next, *all_next;
};

struct Object {
    Object *hash_next;
    void *key;
    int kind;
    Thread *owner;
    int count;
    Object *next_held;
    Wait wait, senders;
    void **messages;
    int capacity, first, used;
};

static CRITICAL_SECTION lock;
static INIT_ONCE once = INIT_ONCE_STATIC_INIT;
static Thread *threads[BUCKETS], *all_threads, *current, *main_thread;
static Object *objects[BUCKETS];
static uint64_t order_sequence;
static int scheduler_disabled;
static HANDLE timer_wake, timer_host, timer_clock;
static _Thread_local Thread *self_thread;
static _Alignas(16) unsigned char main_record[MAIN_RECORD_BYTES];
static _Alignas(16) unsigned char idle_record[MAIN_RECORD_BYTES];

static BOOL CALLBACK init_lock(PINIT_ONCE o, PVOID p, PVOID *c)
{
    (void)o; (void)p; (void)c;
    InitializeCriticalSection(&lock);
    return TRUE;
}

static void enter(void)
{
    InitOnceExecuteOnce(&once, init_lock, NULL, NULL);
    EnterCriticalSection(&lock);
}

static void leave(void) { LeaveCriticalSection(&lock); }

static unsigned bucket(const void *key) { return (unsigned)(((uintptr_t)key >> 4) % BUCKETS); }

static Thread *find_thread(const void *key)
{
    for (Thread *t = threads[bucket(key)]; t; t = t->hash_next)
        if (t->key == key) return t;
    return NULL;
}

static Object *find_object(void *key, int kind, bool create)
{
    for (Object *o = objects[bucket(key)]; o; o = o->hash_next)
        if (o->key == key) {
            if (o->kind != kind && create) {
                /* The address was reused for another kind of object. */
                free(o->messages);
                memset((char *)o + offsetof(Object, kind), 0, sizeof *o - offsetof(Object, kind));
                o->kind = kind;
            }
            return o->kind == kind ? o : NULL;
        }
    if (!create) return NULL;
    Object *o = calloc(1, sizeof *o);
    if (!o) PANIC("out of memory");
    o->key = key;
    o->kind = kind;
    o->hash_next = objects[bucket(key)];
    objects[bucket(key)] = o;
    return o;
}

static void wait_remove(Thread *t)
{
    Wait *w = t->list;
    if (!w) return;
    if (t->prev) t->prev->next = t->next; else w->head = t->next;
    if (t->next) t->next->prev = t->prev; else w->tail = t->prev;
    t->list = NULL;
    t->next = t->prev = NULL;
}

/* Ascending priority, behind the threads of equal priority. */
static void wait_insert(Wait *w, Thread *t)
{
    Thread *after = w->tail;
    while (after && after->priority > t->priority) after = after->prev;
    t->list = w;
    t->prev = after;
    t->next = after ? after->next : w->head;
    if (after) after->next = t; else w->head = t;
    if (t->next) t->next->prev = t; else w->tail = t;
}

static void make_ready(Thread *t)
{
    if (t->state != STATE_WAITING) return;
    t->wake_at = 0;
    t->state = STATE_READY;
    t->order = ++order_sequence;
}

static void wake_all(Wait *w)
{
    while (w->head) {
        Thread *t = w->head;
        wait_remove(t);
        make_ready(t);
    }
}

static Thread *pick(void)
{
    Thread *best = NULL;
    for (Thread *t = all_threads; t; t = t->all_next) {
        if (t->state != STATE_READY || t->suspend > 0) continue;
        if (!best || t->priority < best->priority ||
            (t->priority == best->priority && t->order < best->order))
            best = t;
    }
    return best;
}

static DWORD WINAPI host_main(void *argument);

static void give(Thread *t)
{
    t->state = STATE_RUNNING;
    current = t;
    if (!t->started) {
        t->started = true;
        t->host = CreateThread(NULL, HOST_STACK_BYTES, host_main, t, STACK_SIZE_PARAM_IS_A_RESERVATION, NULL);
        if (!t->host) PANIC("cannot start a host thread");
    } else {
        SetEvent(t->gate);
    }
}

static void await_baton(Thread *me)
{
    leave();
    WaitForSingleObject(me->gate, INFINITE);
    enter();
    if (me->cancelled) {
        leave();
        ExitThread(0);
    }
}

/* Called with the lock held after a state change. Hands the baton to the best thread if that is not the
 * caller, and returns once the caller runs again. `me` is NULL for a host thread that is not a game
 * thread (the timer): it cannot hand over anything it does not hold. */
static void schedule(Thread *me, bool yielding)
{
    if (!me) {
        Thread *best = pick();
        if (!current) {
            if (best) give(best);
        }
        /* A better thread made runnable while another one runs takes over at that thread's next call here. */
        return;
    }
    if (scheduler_disabled > 0 && me->state == STATE_RUNNING) return;
    Thread *best = pick();
    if (me->state == STATE_RUNNING) {
        if (!best || (yielding ? best->priority > me->priority : best->priority >= me->priority)) return;
        me->state = STATE_READY;
        me->order = ++order_sequence;
    }
    if (best) give(best); else current = NULL;
    if (me->state == STATE_DEAD) return;
    await_baton(me);
}

static Thread *register_main(void)
{
    Thread *t = calloc(1, sizeof *t);
    if (!t) PANIC("out of memory");
    t->key = main_record;
    t->base = t->priority = MAIN_PRIORITY;
    t->state = STATE_RUNNING;
    t->started = true;
    t->detached = true;
    t->gate = CreateEventA(NULL, FALSE, FALSE, NULL);
    /* Debuggers and the probes' watchdog need a handle to the main thread too. */
    DuplicateHandle(GetCurrentProcess(), GetCurrentThread(), GetCurrentProcess(), &t->host, 0, FALSE,
                    DUPLICATE_SAME_ACCESS);
    t->hash_next = threads[bucket(t->key)];
    threads[bucket(t->key)] = t;
    t->all_next = all_threads;
    all_threads = t;
    current = main_thread = t;
    self_thread = t;
    return t;
}

/* The calling game thread, or NULL for a host thread the OS does not know. The first caller is the main
 * thread. Called with the lock held. */
static Thread *self(void)
{
    if (!self_thread && !main_thread) register_main();
    return self_thread;
}

static void update_priority(Thread *t)
{
    for (int guard = 0; t && guard < 64; ++guard) {
        int effective = t->base;
        for (Object *m = t->held; m; m = m->next_held)
            if (m->wait.head && m->wait.head->priority < effective) effective = m->wait.head->priority;
        if (effective == t->priority) return;
        t->priority = effective;
        if (t->list) {
            Wait *w = t->list;
            wait_remove(t);
            wait_insert(w, t);
        }
        t = t->blocked ? t->blocked->owner : NULL;
    }
}

static void release_mutexes(Thread *t)
{
    for (Object *m = t->held; m;) {
        Object *next = m->next_held;
        m->owner = NULL;
        m->count = 0;
        m->next_held = NULL;
        wake_all(&m->wait);
        m = next;
    }
    t->held = NULL;
}

static void kill_thread(Thread *t)
{
    wait_remove(t);
    release_mutexes(t);
    t->blocked = NULL;
    t->wake_at = 0;
    t->state = STATE_DEAD;
    wake_all(&t->joiners);
}

static void finish(Thread *t, void *value)
{
    enter();
    t->value = value;
    kill_thread(t);
    schedule(t, false);
    leave();
}

static DWORD WINAPI host_main(void *argument)
{
    Thread *t = argument;
    self_thread = t;
    void *value = t->entry(t->argument);
    finish(t, value);
    return 0;
}

/* Sleeping threads wake from a host thread with a high-resolution timer. */
static DWORD WINAPI timer_main(void *unused)
{
    (void)unused;
    LARGE_INTEGER frequency;
    QueryPerformanceFrequency(&frequency);
    for (;;) {
        enter();
        LARGE_INTEGER now;
        QueryPerformanceCounter(&now);
        int64_t earliest = INT64_MAX;
        bool woke = false;
        for (Thread *t = all_threads; t; t = t->all_next) {
            if (t->state != STATE_WAITING || !t->wake_at) continue;
            if (t->wake_at <= now.QuadPart) {
                make_ready(t);
                woke = true;
            } else if (t->wake_at < earliest) {
                earliest = t->wake_at;
            }
        }
        if (woke) schedule(NULL, false);
        leave();
        HANDLE handles[2] = {timer_wake, timer_clock};
        DWORD count = timer_clock ? 2 : 1;
        if (earliest == INT64_MAX) {
            if (timer_clock) CancelWaitableTimer(timer_clock);
            WaitForMultipleObjects(1, handles, FALSE, INFINITE);
        } else if (timer_clock) {
            LARGE_INTEGER due = {.QuadPart = -((earliest - now.QuadPart) * 10000000 / frequency.QuadPart + 1)};
            SetWaitableTimer(timer_clock, &due, 0, NULL, NULL, FALSE);
            WaitForMultipleObjects(count, handles, FALSE, INFINITE);
        } else {
            DWORD ms = (DWORD)((earliest - now.QuadPart) * 1000 / frequency.QuadPart + 1);
            WaitForMultipleObjects(1, handles, FALSE, ms);
        }
    }
}

static void start_timer(void)
{
    if (timer_host) return;
    timer_wake = CreateEventA(NULL, FALSE, FALSE, NULL);
    /* CREATE_WAITABLE_TIMER_HIGH_RESOLUTION; older Windows falls back to millisecond waits. */
    timer_clock = CreateWaitableTimerExW(NULL, NULL, 0x2, TIMER_ALL_ACCESS);
    timer_host = CreateThread(NULL, 0, timer_main, NULL, 0, NULL);
    if (!timer_host) PANIC("cannot start the timer thread");
}

/* ---- threads ---- */

void *OSGetCurrentThread(void)
{
    enter();
    Thread *t = self();
    void *key = t ? t->key : NULL;
    leave();
    return key;
}

void *fn_8031F69C(void) { return OSGetCurrentThread(); }

static int create_thread(void *key, void *(*entry)(void *), void *argument, int priority, unsigned short attributes)
{
    if (priority < 0 || priority > PRIORITY_MAX) return 0;
    enter();
    self();
    Thread *t = find_thread(key);
    if (t && t->state != STATE_DEAD && t->state != STATE_FREE) {
        leave();
        PANIC("OSCreateThread on a thread that is still alive");
    }
    if (!t) {
        t = calloc(1, sizeof *t);
        if (!t) PANIC("out of memory");
        t->key = key;
        t->hash_next = threads[bucket(key)];
        threads[bucket(key)] = t;
        t->all_next = all_threads;
        all_threads = t;
    }
    if (t->host) CloseHandle(t->host);
    if (!t->gate) t->gate = CreateEventA(NULL, FALSE, FALSE, NULL);
    t->host = NULL;
    t->entry = entry;
    t->argument = argument;
    t->base = t->priority = priority;
    t->suspend = 1;
    t->state = STATE_READY;
    t->started = t->cancelled = false;
    t->detached = attributes & 1;
    t->value = (void *)(uintptr_t)0xFFFFFFFFu;
    t->wake_at = 0;
    leave();
    return 1;
}

int fn_8031FC48(void *thread, void *(*entry)(void *), void *argument, void *stack_top, unsigned int stack_size,
                int priority, unsigned short attributes)
{
    /* The host gives each thread its own stack: the Wii stacks are far too small for native frames. */
    (void)stack_top; (void)stack_size;
    return create_thread(thread, entry, argument, priority, attributes);
}

int fn_803202B0(void *thread)
{
    enter();
    Thread *me = self();
    Thread *t = find_thread(thread);
    if (!t) { leave(); PANIC("OSResumeThread on an unknown thread"); }
    int previous = t->suspend;
    if (previous > 0) {
        t->suspend = previous - 1;
        if (t->suspend == 0 && t->state != STATE_DEAD) schedule(me, false);
    }
    leave();
    return previous;
}

int fn_80320548(void *thread)
{
    enter();
    Thread *me = self();
    Thread *t = find_thread(thread);
    if (!t) { leave(); PANIC("OSSuspendThread on an unknown thread"); }
    int previous = t->suspend++;
    if (t == me && t->state == STATE_RUNNING) {
        t->state = STATE_READY;
        schedule(me, false);
    }
    leave();
    return previous;
}

int fn_8031F6A8(void *thread)
{
    enter();
    Thread *t = find_thread(thread);
    int suspended = t && t->suspend > 0;
    leave();
    return suspended;
}

int fn_8031F6BC(void *thread)
{
    enter();
    Thread *t = find_thread(thread);
    int terminated = !t || t->state == STATE_DEAD || t->state == STATE_FREE;
    leave();
    return terminated;
}

void fn_8031FF98(void *thread)
{
    enter();
    Thread *me = self();
    Thread *t = find_thread(thread);
    if (!t || t->state == STATE_DEAD || t->state == STATE_FREE) { leave(); return; }
    if (t == me) {
        leave();
        finish(t, NULL);
        ExitThread(0);
    }
    kill_thread(t);
    if (t->started) {
        t->cancelled = true;
        SetEvent(t->gate);
    }
    schedule(me, false);
    leave();
}

void fn_8031FEB4(void *value)
{
    enter();
    Thread *me = self();
    leave();
    if (!me) PANIC("OSExitThread outside a game thread");
    finish(me, value);
    ExitThread(0);
}

int fn_80320170(void *thread, void **value)
{
    enter();
    Thread *me = self();
    Thread *t = find_thread(thread);
    if (!t || t->detached || t->state == STATE_FREE) { leave(); return 0; }
    while (t->state != STATE_DEAD) {
        me->state = STATE_WAITING;
        wait_insert(&t->joiners, me);
        schedule(me, false);
    }
    if (value) *value = t->value;
    leave();
    return 1;
}

void OSYieldThread(void)
{
    enter();
    schedule(self(), true);
    leave();
}

void fn_80320978(int64_t ticks)
{
    enter();
    Thread *me = self();
    if (!me) { leave(); PANIC("OSSleepTicks outside a game thread"); }
    if (ticks <= 0) {
        schedule(me, true);
        leave();
        return;
    }
    LARGE_INTEGER frequency, now;
    QueryPerformanceFrequency(&frequency);
    QueryPerformanceCounter(&now);
    me->wake_at = now.QuadPart + (int64_t)((__int128)ticks * frequency.QuadPart / FE10_WII_TIMEBASE_HZ) + 1;
    me->state = STATE_WAITING;
    start_timer();
    SetEvent(timer_wake);
    schedule(me, false);
    me->wake_at = 0;
    leave();
}

/* OSSetIdleFunction: the idle thread runs the function at the worst priority, as OSIdle.c does. */
void *fn_803208BC(void *(*function)(void *), void *argument, void *stack, unsigned int stack_size)
{
    (void)stack; (void)stack_size;
    enter();
    Thread *idle = find_thread(idle_record);
    bool exists = idle && idle->state != STATE_DEAD && idle->state != STATE_FREE;
    leave();
    if (function) {
        if (exists) return NULL;
        create_thread(idle_record, function, argument, PRIORITY_MAX, 1);
        fn_803202B0(idle_record);
        return idle_record;
    }
    if (exists) fn_8031FF98(idle_record);
    return NULL;
}

/* ---- safe points and interrupt context ---- */

/* The audio hardware (windows_audio.c) registers the function that raises and runs its pending interrupts.
 * The game threads call it where the console could have taken an interrupt: here at the idle thread's turn
 * and after a retrace wait (windows_aurora.c). It runs without the lock, on the thread holding the baton. */
static void (*safe_point_hook)(void);

void fe10_os_set_safe_point(void (*hook)(void)) { safe_point_hook = hook; }

void fe10_os_safe_point(void)
{
    if (safe_point_hook) safe_point_hook();
}

/* True on the game thread that holds the baton: the only place an interrupt handler may run. */
int fe10_os_is_running_game_thread(void)
{
    enter();
    Thread *me = self();
    int running = me && me == current && me->state == STATE_RUNNING;
    leave();
    return running;
}

/* The console does not switch threads inside an interrupt handler: a thread a handler makes ready takes over
 * when the handler returns. The handler's own thread keeps the baton until then. */
void fe10_os_interrupt_begin(void)
{
    enter();
    ++scheduler_disabled;
    leave();
}

void fe10_os_interrupt_end(void)
{
    enter();
    if (scheduler_disabled <= 0) { leave(); PANIC("interrupt end without a beginning"); }
    --scheduler_disabled;
    Thread *me = self();
    if (me && !scheduler_disabled) schedule(me, false);
    leave();
}

/* The idle function's turn point: a thread another host thread made ready (a DVD callback, the timer) takes
 * over here, as an interrupt would preempt the idle thread on the console. */
void fe10_os_idle_yield(void)
{
    fe10_os_safe_point();
    enter();
    Thread *me = self();
    if (me) schedule(me, true);
    leave();
    SwitchToThread();
}

/* ---- thread queues ---- */

static void block_on(Thread *me, Wait *w);

/* OSInitThreadQueue, OSSleepThread and OSWakeupThread. The game's OSThreadQueue is only a key, as the other
 * objects: the sleeping threads wait here. */
void OSInitThreadQueue(void *queue)
{
    enter();
    Object *q = find_object(queue, KIND_THREAD_QUEUE, true);
    q->wait = (Wait){0};
    leave();
}

void OSSleepThread(void *queue)
{
    enter();
    Thread *me = self();
    if (!me) { leave(); PANIC("OSSleepThread outside a game thread"); }
    block_on(me, &find_object(queue, KIND_THREAD_QUEUE, true)->wait);
    leave();
}

void OSWakeupThread(void *queue)
{
    enter();
    Object *q = find_object(queue, KIND_THREAD_QUEUE, true);
    wake_all(&q->wait);
    schedule(self(), false);
    leave();
}

/* ---- mutexes ---- */

void fn_8031DD0C(void *mutex)
{
    enter();
    Object *m = find_object(mutex, KIND_MUTEX, true);
    m->owner = NULL;
    m->count = 0;
    leave();
}

static int lock_mutex(void *mutex, bool block)
{
    enter();
    Thread *me = self();
    if (!me) { leave(); PANIC("mutex used outside a game thread"); }
    Object *m = find_object(mutex, KIND_MUTEX, true);
    for (;;) {
        if (!m->owner) {
            m->owner = me;
            m->count = 1;
            m->next_held = me->held;
            me->held = m;
            leave();
            return 1;
        }
        if (m->owner == me) {
            ++m->count;
            leave();
            return 1;
        }
        if (!block) {
            leave();
            return 0;
        }
        me->blocked = m;
        me->state = STATE_WAITING;
        wait_insert(&m->wait, me);
        update_priority(m->owner);
        schedule(me, false);
        me->blocked = NULL;
    }
}

void fn_8031DD44(void *mutex) { lock_mutex(mutex, true); }
int fn_8031DF54(void *mutex) { return lock_mutex(mutex, false); }

void fn_8031DE20(void *mutex)
{
    enter();
    Thread *me = self();
    Object *m = find_object(mutex, KIND_MUTEX, false);
    if (!m || m->owner != me || --m->count > 0) { leave(); return; }
    for (Object **link = &me->held; *link; link = &(*link)->next_held)
        if (*link == m) { *link = m->next_held; break; }
    m->next_held = NULL;
    m->owner = NULL;
    update_priority(me);
    wake_all(&m->wait);
    schedule(me, false);
    leave();
}

/* ---- message queues ---- */

void fn_8031D224(void *queue, void *buffer, int count)
{
    /* The game's buffer holds four-byte Wii messages; native messages are pointers, so the queue owns its storage. */
    (void)buffer;
    if (count <= 0) PANIC("OSInitMessageQueue with no room");
    enter();
    Object *q = find_object(queue, KIND_QUEUE, true);
    free(q->messages);
    q->messages = calloc((size_t)count, sizeof *q->messages);
    if (!q->messages) PANIC("out of memory");
    q->capacity = count;
    q->first = q->used = 0;
    q->wait = (Wait){0};
    q->senders = (Wait){0};
    leave();
}

/* FE10_TRACE_QUEUES=1 prints every send, jam and receive with the thread that made it. */
static bool trace_queues(void)
{
    static int enabled = -1;
    if (enabled < 0) enabled = getenv("FE10_TRACE_QUEUES") != NULL;
    return enabled;
}
static void trace_queue(const char *what, void *queue, void *message, int used, int capacity)
{
    if (trace_queues())
        fprintf(stderr, "QUEUE %s %p message %p used %d/%d thread %p\n", what, queue, message, used, capacity,
                (void *)self());
}
#define TRACE_QUEUE(what, queue, message, q) trace_queue(what, queue, (void *)(message), (q)->used, (q)->capacity)

static Object *queue_of(void *queue)
{
    Object *q = find_object(queue, KIND_QUEUE, false);
    if (!q || !q->messages) PANIC("message queue used before OSInitMessageQueue");
    return q;
}

static void block_on(Thread *me, Wait *w)
{
    me->state = STATE_WAITING;
    wait_insert(w, me);
    schedule(me, false);
}

int fn_8031D284(void *queue, void *message, int flags)
{
    enter();
    Thread *me = self();
    Object *q = queue_of(queue);
    while (q->used == q->capacity) {
        if (!(flags & 1) || !me) { leave(); return 0; }
        block_on(me, &q->senders);
    }
    q->messages[(q->first + q->used++) % q->capacity] = message;
    TRACE_QUEUE("send", queue, message, q);
    wake_all(&q->wait);
    schedule(me, false);
    leave();
    return 1;
}

/* OSJamMessage: the message goes to the front. */
int fn_8031D428(void *queue, void *message, int flags)
{
    enter();
    Thread *me = self();
    Object *q = queue_of(queue);
    while (q->used == q->capacity) {
        if (!(flags & 1) || !me) { leave(); return 0; }
        block_on(me, &q->senders);
    }
    q->first = (q->first + q->capacity - 1) % q->capacity;
    q->messages[q->first] = message;
    ++q->used;
    TRACE_QUEUE("jam", queue, message, q);
    wake_all(&q->wait);
    schedule(me, false);
    leave();
    return 1;
}

int fn_8031D34C(void *queue, void **message, int flags)
{
    enter();
    Thread *me = self();
    Object *q = queue_of(queue);
    while (q->used == 0) {
        if (!(flags & 1) || !me) { leave(); return 0; }
        block_on(me, &q->wait);
    }
    if (message) *message = q->messages[q->first];
    q->first = (q->first + 1) % q->capacity;
    --q->used;
    TRACE_QUEUE("receive", queue, q->messages[(q->first + q->capacity - 1) % q->capacity], q);
    wake_all(&q->senders);
    schedule(me, false);
    leave();
    return 1;
}

/* ---- semaphores ---- */

void OSInitSemaphore(void *semaphore, int count)
{
    enter();
    Object *s = find_object(semaphore, KIND_SEMAPHORE, true);
    s->count = count;
    s->wait = (Wait){0};
    leave();
}

int fn_8031F2B4(void *semaphore)
{
    enter();
    Thread *me = self();
    Object *s = find_object(semaphore, KIND_SEMAPHORE, true);
    while (s->count <= 0) {
        if (!me) { leave(); PANIC("OSWaitSemaphore outside a game thread"); }
        block_on(me, &s->wait);
    }
    int previous = s->count--;
    leave();
    return previous;
}

int fn_8031F324(void *semaphore)
{
    enter();
    Thread *me = self();
    Object *s = find_object(semaphore, KIND_SEMAPHORE, true);
    int previous = s->count++;
    wake_all(&s->wait);
    schedule(me, false);
    leave();
    return previous;
}

/* ---- waits in the host ---- */

/* A call into the host that blocks (the wait for a retrace) must not stop the other game threads: on the
 * Wii the thread sleeps and the others run. The thread gives up its turn for the length of the call and
 * takes its place in the run order again afterwards. */
void fe10_os_host_wait_begin(void)
{
    enter();
    Thread *me = self();
    if (me && me == current && me->state == STATE_RUNNING) {
        me->state = STATE_WAITING;
        me->host_wait = true;
        Thread *best = pick();
        if (best) give(best); else current = NULL;
    }
    leave();
}

void fe10_os_host_wait_end(void)
{
    enter();
    Thread *me = self_thread;
    if (me && me->host_wait) {
        me->host_wait = false;
        me->state = STATE_READY;
        me->order = ++order_sequence;
        if (!current) {
            Thread *best = pick();
            /* give() would arm the caller's gate, which nothing consumes here: its next await_baton would then
             * return without the baton. */
            if (best == me) {
                me->state = STATE_RUNNING;
                current = me;
            } else if (best) {
                give(best);
            }
        }
        if (me->state != STATE_RUNNING) await_baton(me);
    }
    leave();
}

/* ---- diagnostics ---- */

/* Lists every thread with its state while holding the scheduler lock, so that no thread can change state
 * or hold the lock while the callback inspects it (the probes use it to find a hang). */
void fe10_os_visit_threads(void (*visit)(void *key, int state, int base, int priority, int suspend, void *host,
                                         const char *waiting))
{
    enter();
    for (Thread *t = all_threads; t; t = t->all_next) {
        const char *waiting = t->state != STATE_WAITING ? "" : t->blocked ? "mutex" : t->wake_at ? "sleep"
                              : t->list ? "queue" : "join";
        visit(t->key, t->state, t->base, t->priority, t->suspend, t->host, waiting);
    }
    leave();
}
