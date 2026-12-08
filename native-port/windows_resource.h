#ifndef FE10_NATIVE_WINDOWS_RESOURCE_H
#define FE10_NATIVE_WINDOWS_RESOURCE_H

/* Unloading of the archive manager's entries (rI_801DD7D4), for the precompiled fallbacks of fn_8023CD24,
 * fn_8023E264 and fn_8023E8EC (tools/native/fallbacks/native_resource_fallbacks.py).
 *
 * The console code reaches the manager's file statics from their first label, lbl_80425478, at the
 * console offsets: list A at +0, list B at +0xC, the lock object at +0x24. In the native link that label is
 * zero-filled storage; the statics are fe10_fe_sA, fe10_fe_sB and fe10_fe_sLock (fn_fe.h, defined once by
 * fn_802383F4.cpp), and the entry has the layout of archive_entry.h.
 * The lists keep the SDK layout of nw4r::ut::List (windows_arenas.c): archive-word links, count at +8.
 * The lock keeps the console's table pointer at +0, lbl_80380888 (lock, try-lock, unlock).
 *
 * The behaviour is the one of the public decompilation's reconstruction (src/game/rI_801DD7D4/wip/r18i,
 * CC0), whose calls and flag masks match main.dol. Only the vector growth of std::vector is simplified:
 * both loops reserve the list's count first, so the growth path is not taken. */

#include "archive_entry.h"
#include "memory_ranges.h"
#include "os_clock.h"

#ifdef __cplusplus
extern "C" {
#endif

extern unsigned char fe10_fe_sA[0x20];
extern unsigned char fe10_fe_sB[0x20];
extern unsigned char fe10_fe_sLock[0x40];
extern void *lbl_804CBF90;
extern void *lbl_804CBF94;

__attribute__((noreturn)) void OSPanic(const char *file, int line, const char *format, ...);
long long OSGetTime(void);
long long fn_8028C418(long long dividend, long long divisor);
void fn_80320978(long long ticks);
void *fn_80079150(unsigned int size);
void fn_80079210(void *block);
void *fn_802BC2A4(void *list, void *object);
void fn_802BC238(void *list, void *object);
void fn_802FAED4(void *block);
void fn_8023B894(FE *entry);
void fn_8023B9D8(FE *entry);
int fn_80238EE8(FE *entry);
void fn_80078E24(void *block);
void fn_8030E3F4(void *heap, void *block);
void fn_8030EC2C(void *heap, void *block);

enum {
    FE10_ENTRY_LOADED = 0x00030000u,
    FE10_ENTRY_ARCHIVED = 0x00200000u,
    FE10_ENTRY_SETTLED = 0x00230000u,
    FE10_ENTRY_TIMED = 0x00080000u,
    FE10_ENTRY_CHILD = 0x10000000u,
    FE10_ENTRY_KEEP = 0x00001000u,
    FE10_ENTRY_EVICTABLE = 0x00002000u,
    FE10_ENTRY_RELEASE_DATA = 0x00000120u
};

typedef void (*Fe10ResourceLockMethod)(void *self);
typedef FE *(*Fe10ResourceEntryDestructor)(FE *entry, int release);

typedef struct Fe10ResourceVector {
    FE **data;
    unsigned int size;
    unsigned int capacity;
} Fe10ResourceVector;

static inline void fe10_resource_lock_slot(unsigned int slot)
{
    Fe10ResourceLockMethod const *table = *(Fe10ResourceLockMethod const *const *)fe10_fe_sLock;
    table[slot](fe10_fe_sLock);
}

static inline void fe10_resource_lock(void) { fe10_resource_lock_slot(0); }
static inline void fe10_resource_unlock(void) { fe10_resource_lock_slot(2); }

static inline unsigned int fe10_resource_list_count(const unsigned char *list)
{
    unsigned short count;
    __builtin_memcpy(&count, list + 8, sizeof count);
    return count;
}

static inline FE *fe10_resource_next(unsigned char *list, FE *entry)
{
    return (FE *)fn_802BC2A4(list, entry);
}

static inline void fe10_resource_reserve(Fe10ResourceVector *vector, unsigned int capacity)
{
    if (capacity <= vector->capacity)
        return;
    FE **data = (FE **)fn_80079150(capacity * (unsigned int)sizeof(FE *));
    if (!data)
        OSPanic(__FILE__, __LINE__, "archive entries: no memory for %u entry pointers", capacity);
    if (vector->size)
        __builtin_memcpy(data, vector->data, vector->size * sizeof(FE *));
    if (vector->data)
        fn_80079210(vector->data);
    vector->data = data;
    vector->capacity = capacity;
}

static inline void fe10_resource_push(Fe10ResourceVector *vector, FE *entry)
{
    if (vector->size == vector->capacity)
        fe10_resource_reserve(vector, vector->capacity ? vector->capacity * 2 : 1);
    vector->data[vector->size++] = entry;
}

static inline void fe10_resource_vector_free(Fe10ResourceVector *vector)
{
    if (vector->data)
        fn_80079210(vector->data);
}

static inline unsigned int fe10_resource_seconds(void)
{
    return (unsigned int)fn_8028C418(OSGetTime(), FE10_WII_TIMEBASE_HZ);
}

static inline void fe10_resource_wait(FE *entry)
{
    fn_802FAED4(entry->task);
    while (!(entry->flags & FE10_ENTRY_SETTLED)) {
        fn_80320978(5LL * (FE10_WII_TIMEBASE_HZ / 1000));
        if (entry->name[0] == 0)
            break;
    }
}

static inline void fe10_resource_free_entry(FE *entry)
{
    if (entry->name[0] == 0)
        return;
    if (entry->flags & FE10_ENTRY_ARCHIVED) {
        fn_8023B894(entry);
        fn_8023B9D8(entry);
    }
    if (!fe10_native_archive_is_mem2(entry->data))
        fn_80078E24(fe10_native_archive_decode(entry->data));
    else
        fn_8030E3F4(lbl_804CBF90, fe10_native_archive_decode(entry->data));
    fe10_resource_lock();
    fn_802BC238(fe10_native_archive_is_mem2(entry->data) ? fe10_fe_sB : fe10_fe_sA, entry);
    fe10_resource_unlock();
    ((Fe10ResourceEntryDestructor const *)entry->vt)[0](entry, -1);
    fn_8030EC2C(lbl_804CBF94, entry);
}

static inline void fe10_resource_drop(FE *entry)
{
    if (entry->name[0] == 0 || (entry->flags & FE10_ENTRY_CHILD))
        return;
    fe10_resource_wait(entry);
    fe10_resource_free_entry(entry);
}

/* A child entry holds a reference on its parent. The console inlines four levels, then calls fn_80238EE8. */
static inline void fe10_resource_unref(FE *entry, int depth)
{
    if (entry->flags & FE10_ENTRY_CHILD) {
        if (depth == 4)
            fn_80238EE8(entry->parent);
        else
            fe10_resource_unref(entry->parent, depth + 1);
    }
    --entry->rc;
}

static inline void fe10_resource_release(FE *entry)
{
    fn_802FAED4(entry->task);
    while (!(entry->flags & FE10_ENTRY_SETTLED)) {
        fn_80320978(5LL * (FE10_WII_TIMEBASE_HZ / 1000));
        if (entry->name[0] == 0)
            break;
    }
    if (entry->name[0] == 0)
        return;
    entry->a58 = fe10_resource_seconds();
    if (entry->flags & FE10_ENTRY_CHILD)
        fe10_resource_unref(entry->parent, 1);
    unsigned short count = (unsigned short)(entry->rc - 1);
    entry->rc = count;
    if (count != 0)
        return;
    if (entry->flags & FE10_ENTRY_ARCHIVED)
        fn_8023B894(entry);
    if ((!(entry->flags & FE10_ENTRY_ARCHIVED) || (entry->flags & FE10_ENTRY_RELEASE_DATA))
        && !(entry->flags & FE10_ENTRY_CHILD)) {
        fe10_resource_wait(entry);
        fe10_resource_free_entry(entry);
    }
}

/* fn_8023CD24: unload every entry of heap group `group` (fn_8023F7B0, when fn_800787E4 removes a heap).
 * List A entries are freed; list B entries not flagged 0x80000 are released to a zero count and leave
 * the group. */
static inline void fe10_resource_unload_group(signed char group)
{
    Fe10ResourceVector first = {0, 0, 0};
    Fe10ResourceVector second = {0, 0, 0};
    FE *entry;
    fe10_resource_lock();
    fe10_resource_reserve(&first, fe10_resource_list_count(fe10_fe_sA));
    fe10_resource_reserve(&second, fe10_resource_list_count(fe10_fe_sB));
    for (entry = fe10_resource_next(fe10_fe_sA, 0); entry; entry = fe10_resource_next(fe10_fe_sA, entry))
        if (entry->name[0] != 0 && entry->a4b == group)
            fe10_resource_push(&first, entry);
    for (entry = fe10_resource_next(fe10_fe_sB, 0); entry; entry = fe10_resource_next(fe10_fe_sB, entry))
        if (entry->name[0] != 0 && entry->a4b == group && !(entry->flags & FE10_ENTRY_TIMED))
            fe10_resource_push(&second, entry);
    fe10_resource_unlock();
    for (unsigned int i = 0; i < first.size; ++i)
        fe10_resource_drop(first.data[i]);
    for (unsigned int i = 0; i < second.size; ++i) {
        entry = second.data[i];
        if (entry->name[0] == 0)
            continue;
        while (entry->rc != 0)
            fe10_resource_release(entry);
        entry->a4b = -1;
    }
    fe10_resource_vector_free(&second);
    fe10_resource_vector_free(&first);
}

/* fn_8023E264 (list A) and fn_8023E8EC (list B): free the unreferenced loaded entries of a group (all
 * groups when negative) to make room. Mode 0 keeps the entries flagged 0x1000, mode 0x2000 takes only the
 * entries flagged 0x2000, mode 0x1000 takes them all. An entry flagged 0x80000 stays one second after its
 * last release. */
static inline void fe10_resource_evict(unsigned char *list, int unit, int mode)
{
    const signed char group = (signed char)unit;
    Fe10ResourceVector found = {0, 0, 0};
    FE *entry;
    fe10_resource_lock();
    const unsigned int now = fe10_resource_seconds();
    fe10_resource_reserve(&found, fe10_resource_list_count(list));
    for (entry = fe10_resource_next(list, 0); entry; entry = fe10_resource_next(list, entry)) {
        if (entry->name[0] == 0 || entry->rc != 0 || (group >= 0 && group != entry->a4b) || entry->data == 0)
            continue;
        if (!(entry->flags & FE10_ENTRY_LOADED) && !(entry->flags & FE10_ENTRY_ARCHIVED))
            continue;
        if (entry->flags & FE10_ENTRY_CHILD)
            continue;
        if (mode == 0 && (entry->flags & FE10_ENTRY_KEEP))
            continue;
        if (mode == 0x2000 && !(entry->flags & FE10_ENTRY_EVICTABLE))
            continue;
        if ((entry->flags & FE10_ENTRY_TIMED) && now < entry->a58 + 1)
            continue;
        fe10_resource_push(&found, entry);
    }
    fe10_resource_unlock();
    for (unsigned int i = 0; i < found.size; ++i)
        fe10_resource_drop(found.data[i]);
    fe10_resource_vector_free(&found);
}

#ifdef __cplusplus
}
#endif

#endif
