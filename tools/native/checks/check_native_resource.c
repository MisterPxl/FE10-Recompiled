/* Windows probe for the archive manager's unloading (native-port/windows_resource.h), with the port's
 * lists, expanded heap and unit heap (windows_arenas.c). The game functions around it are recorded stubs.
 *
 * Eviction (fn_8023E264 on list A, fn_8023E8EC on list B): the filters on name, reference count, group,
 * data, loaded state, child flag, the three modes and the one-second hold of entries flagged 0x80000; the
 * freeing of MEM1 data by fn_80078E24 and of MEM2 data to the expanded heap; the list removal, destructor
 * call with -1 and return of the entry to the unit heap.
 * Group unloading (fn_8023CD24): the wait for a pending load, the skipped child entry, the release of a
 * list B entry to a zero count, the parent references down five levels, and the group reset to -1.
 * Every case also checks the lock balance, that no DVD cancel or sleep happens under the lock, and that
 * the entry vectors are freed. */
#include "memory_ranges.h"
#include "windows_arenas.h"
#include "windows_resource.h"

#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

void fn_802BC1B0(void *list, int offset);
void fn_802BC1C8(void *list, void *object);
uint32_t MEMGetAllocatableSizeForExpHeapEx(uintptr_t heap, int32_t alignment);
uint32_t MEMCalcHeapSizeForUnitHeap(uint32_t block_size, uint32_t count, int32_t alignment);

unsigned char fe10_fe_sA[0x20] __attribute__((aligned(8)));
unsigned char fe10_fe_sB[0x20] __attribute__((aligned(8)));
unsigned char fe10_fe_sLock[0x40] __attribute__((aligned(8)));
void *lbl_804CBF90;
void *lbl_804CBF94;

#define MAX_EVENTS 256

static void require(int condition, const char *description)
{
    if (!condition) {
        fprintf(stderr, "FAIL: %s\n", description);
        exit(1);
    }
}

static int lock_depth;
static int lock_count;
static unsigned int fake_seconds = 1000;
static int vector_blocks;
static int sleeps;
static FE *pending;
static int pending_sleeps;

static FE *cancelled[MAX_EVENTS];
static int cancel_count;
static FE *destroyed[MAX_EVENTS];
static int destroy_count;
static void *mem1_freed[MAX_EVENTS];
static int mem1_free_count;
static FE *archive_closed[MAX_EVENTS];
static int archive_close_count;
static FE *archive_dropped[MAX_EVENTS];
static int archive_drop_count;
static FE *deep_parents[MAX_EVENTS];
static int deep_parent_count;

static void lock_enter(void *self)
{
    require(self == fe10_fe_sLock, "the lock method receives the lock object");
    ++lock_depth;
    ++lock_count;
}

static void lock_try(void *self) { (void)self; require(0, "the try-lock method is not used"); }

static void lock_leave(void *self)
{
    require(self == fe10_fe_sLock, "the unlock method receives the lock object");
    require(lock_depth > 0, "unlock follows lock");
    --lock_depth;
}

static Fe10ResourceLockMethod const lock_table[3] = {lock_enter, lock_try, lock_leave};

static FE *entry_destructor(FE *entry, int release)
{
    require(release == -1, "the destructor is called with -1");
    require(destroy_count < MAX_EVENTS, "destructor log");
    destroyed[destroy_count++] = entry;
    entry->name[0] = 0;
    return entry;
}

static Fe10ResourceEntryDestructor const entry_table[1] = {entry_destructor};

long long fn_8028C418(long long dividend, long long divisor)
{
    require(divisor == FE10_WII_TIMEBASE_HZ, "seconds use the Wii timebase");
    (void)dividend;
    return fake_seconds;
}

void fn_80320978(long long ticks)
{
    require(ticks == 5LL * (FE10_WII_TIMEBASE_HZ / 1000), "the wait sleeps 5 ms");
    require(lock_depth == 0, "no sleep under the lock");
    ++sleeps;
    if (pending && ++pending_sleeps == 3)
        pending->flags |= 0x10000u;
}

void *fn_80079150(unsigned int size)
{
    ++vector_blocks;
    return malloc(size);
}

void fn_80079210(void *block)
{
    --vector_blocks;
    free(block);
}

void fn_802FAED4(void *block)
{
    require(lock_depth == 0, "no DVD cancel under the lock");
    require(cancel_count < MAX_EVENTS, "cancel log");
    cancelled[cancel_count++] = (FE *)((unsigned char *)block - offsetof(FE, task));
}

void fn_8023B894(FE *entry) { archive_closed[archive_close_count++] = entry; }
void fn_8023B9D8(FE *entry) { archive_dropped[archive_drop_count++] = entry; }

int fn_80238EE8(FE *entry)
{
    deep_parents[deep_parent_count++] = entry;
    return 0;
}

void fn_80078E24(void *block)
{
    require(lock_depth == 0, "MEM1 data is freed outside the lock");
    mem1_freed[mem1_free_count++] = block;
}

static unsigned char *mem1_data;
static unsigned char *units;
static uint32_t unit_size;
static uint32_t exp_free_size;

static void reset(void)
{
    lbl_804CBF94 = MEMCreateUnitHeapEx(units, unit_size, (uint32_t)sizeof(FE), 8, 0);
    require(lbl_804CBF94 != NULL, "the probe unit heap is created");
    fn_802BC1B0(fe10_fe_sA, (int)offsetof(FE, a4));
    fn_802BC1B0(fe10_fe_sB, (int)offsetof(FE, a4));
    lock_depth = lock_count = 0;
    sleeps = cancel_count = destroy_count = mem1_free_count = 0;
    archive_close_count = archive_drop_count = deep_parent_count = 0;
    pending = NULL;
    pending_sleeps = 0;
}

static FE *make(int in_b, const char *name, signed char group, unsigned int flags, unsigned short rc)
{
    static int serial;
    FE *entry = (FE *)MEMAllocFromUnitHeap(lbl_804CBF94);
    require(entry != NULL, "the unit heap has room for the probe entries");
    memset(entry, 0, sizeof *entry);
    entry->vt = (void *)entry_table;
    snprintf(entry->name, sizeof entry->name, "%s", name);
    entry->a4b = group;
    entry->flags = flags;
    entry->rc = rc;
    if (in_b) {
        void *data = MEMAllocFromExpHeapEx((uintptr_t)lbl_804CBF90, 0x40, 32);
        require(data != NULL, "the expanded heap has room for the probe data");
        entry->data = fe10_native_archive_encode(data);
        fn_802BC1C8(fe10_fe_sB, entry);
    } else {
        entry->data = fe10_native_archive_encode(mem1_data + 0x100 * serial++);
        fn_802BC1C8(fe10_fe_sA, entry);
    }
    return entry;
}

static int listed(unsigned char *list, FE *entry)
{
    for (FE *e = fe10_resource_next(list, NULL); e; e = fe10_resource_next(list, e))
        if (e == entry)
            return 1;
    return 0;
}

static int was_destroyed(FE *entry)
{
    for (int i = 0; i < destroy_count; ++i)
        if (destroyed[i] == entry)
            return 1;
    return 0;
}

static void require_balanced(const char *description)
{
    require(lock_depth == 0 && lock_count > 0, description);
    require(vector_blocks == 0, "the entry vectors are freed");
}

static void check_evict_mode0(void)
{
    reset();
    fake_seconds = 1000;
    FE *loaded = make(0, "loaded", 3, 0x10000u, 0);
    FE *referenced = make(0, "referenced", 3, 0x10000u, 1);
    FE *other_group = make(0, "other", 4, 0x10000u, 0);
    FE *kept = make(0, "kept", 3, 0x10000u | 0x1000u, 0);
    FE *not_loaded = make(0, "not-loaded", 3, 0, 0);
    FE *child = make(0, "child", 3, 0x10000u | 0x10000000u, 0);
    FE *held = make(0, "held", 3, 0x20000u | 0x80000u, 0);
    held->a58 = 1000;
    FE *expired = make(0, "expired", 3, 0x20000u | 0x80000u, 0);
    expired->a58 = 998;
    FE *empty = make(0, "empty", 3, 0x10000u, 0);
    empty->data = 0;
    FE *archived = make(0, "archived", 3, 0x200000u, 0);
    void *loaded_data = fe10_native_archive_decode(loaded->data);
    void *expired_data = fe10_native_archive_decode(expired->data);
    void *archived_data = fe10_native_archive_decode(archived->data);

    fe10_resource_evict(fe10_fe_sA, 3, 0);
    require_balanced("evict mode 0: the lock is balanced");
    require(destroy_count == 3 && destroyed[0] == loaded && destroyed[1] == expired && destroyed[2] == archived,
            "evict mode 0: the loaded, expired and archived entries go, in list order");
    require(mem1_free_count == 3 && mem1_freed[0] == loaded_data && mem1_freed[1] == expired_data
                && mem1_freed[2] == archived_data, "evict mode 0: their MEM1 data is freed");
    require(cancel_count == 3 && cancelled[0] == loaded, "evict mode 0: each freed entry's DVD block is cancelled");
    require(archive_close_count == 1 && archive_closed[0] == archived && archive_drop_count == 1
                && archive_dropped[0] == archived, "evict mode 0: an archived entry closes its archive");
    require(!listed(fe10_fe_sA, loaded) && !listed(fe10_fe_sA, expired) && !listed(fe10_fe_sA, archived),
            "evict mode 0: freed entries leave list A");
    require(fe10_resource_list_count(fe10_fe_sA) == 7, "evict mode 0: seven entries stay");
    require(listed(fe10_fe_sA, referenced) && listed(fe10_fe_sA, other_group) && listed(fe10_fe_sA, kept)
                && listed(fe10_fe_sA, not_loaded) && listed(fe10_fe_sA, child) && listed(fe10_fe_sA, held)
                && listed(fe10_fe_sA, empty), "evict mode 0: the filtered entries stay");
    require(sleeps == 0, "evict: loaded entries need no wait");
}

static void check_evict_modes(void)
{
    reset();
    FE *plain = make(0, "plain", 1, 0x10000u, 0);
    FE *keep = make(0, "keep", 2, 0x10000u | 0x1000u, 0);
    FE *evictable = make(0, "evictable", 5, 0x10000u | 0x2000u, 0);
    fe10_resource_evict(fe10_fe_sA, -1, 0x2000);
    require_balanced("evict mode 0x2000: the lock is balanced");
    require(destroy_count == 1 && destroyed[0] == evictable,
            "evict mode 0x2000: only entries flagged 0x2000 go, from every group");
    fe10_resource_evict(fe10_fe_sA, -1, 0);
    require(destroy_count == 2 && destroyed[1] == plain, "evict mode 0 with group -1: entries flagged 0x1000 stay");
    fe10_resource_evict(fe10_fe_sA, -1, 0x1000);
    require(destroy_count == 3 && destroyed[2] == keep, "evict mode 0x1000: entries flagged 0x1000 go too");
    require(fe10_resource_list_count(fe10_fe_sA) == 0, "evict: list A is empty");
}

static void check_evict_b(void)
{
    reset();
    FE *first = make(1, "first", 7, 0x10000u, 0);
    FE *second = make(1, "second", 7, 0x10000u, 2);
    FE *third = make(1, "third", 7, 0x10000u, 0);
    fe10_resource_evict(fe10_fe_sB, 7, 0);
    require_balanced("evict list B: the lock is balanced");
    require(destroy_count == 2 && destroyed[0] == first && destroyed[1] == third && mem1_free_count == 0,
            "evict list B: MEM2 entries go without fn_80078E24");
    require(listed(fe10_fe_sB, second) && fe10_resource_list_count(fe10_fe_sB) == 1,
            "evict list B: freed entries leave list B");
    second->rc = 0;
    fe10_resource_evict(fe10_fe_sB, 7, 0);
    require(MEMGetAllocatableSizeForExpHeapEx((uintptr_t)lbl_804CBF90, 4) == exp_free_size,
            "evict list B: the MEM2 data returns to the expanded heap");
    for (int i = 0; i < 64; ++i)
        require(MEMAllocFromUnitHeap(lbl_804CBF94) != NULL, "freed entries return to the unit heap");
}

static void check_unload_group(void)
{
    reset();
    FE *waiting = make(0, "waiting", 2, 0, 0);
    FE *child_a = make(0, "child-a", 2, 0x10000u | 0x10000000u, 1);
    FE *stranger = make(0, "stranger", 5, 0x10000u, 0);
    FE *released = make(1, "released", 2, 0x10000u, 2);
    FE *timed = make(1, "timed", 2, 0x10000u | 0x80000u, 1);
    FE *parent = make(1, "parent", 9, 0x10000u, 3);
    FE *child_b = make(1, "child-b", 2, 0x10000u | 0x10000000u, 1);
    child_b->parent = parent;
    FE *chain[6];
    chain[5] = make(1, "root", 9, 0x10000u, 1);
    for (int i = 4; i >= 1; --i) {
        char name[8];
        snprintf(name, sizeof name, "p%d", i);
        chain[i] = make(1, name, 9, 0x10000u | 0x10000000u, 2);
        chain[i]->parent = chain[i + 1];
    }
    chain[0] = make(1, "deep", 2, 0x10000u | 0x10000000u, 1);
    chain[0]->parent = chain[1];
    pending = waiting;
    fake_seconds = 2000;

    fe10_resource_unload_group(2);
    require_balanced("unload: the lock is balanced");
    require(pending_sleeps == 3 && was_destroyed(waiting) && !listed(fe10_fe_sA, waiting),
            "unload: a pending list A entry is waited for, then freed");
    require(!was_destroyed(child_a) && listed(fe10_fe_sA, child_a) && child_a->a4b == 2,
            "unload: a child list A entry stays");
    require(listed(fe10_fe_sA, stranger), "unload: other groups stay");
    require(was_destroyed(released) && !listed(fe10_fe_sB, released),
            "unload: a list B entry is released to zero, then freed");
    require(!was_destroyed(timed) && timed->rc == 1 && timed->a4b == 2, "unload: an entry flagged 0x80000 stays");
    require(!was_destroyed(child_b) && listed(fe10_fe_sB, child_b) && child_b->rc == 0 && child_b->a4b == -1
                && child_b->a58 == 2000, "unload: a child list B entry is released and leaves the group");
    require(parent->rc == 2, "unload: the child's release drops one parent reference");
    require(chain[0]->rc == 0 && chain[0]->a4b == -1, "unload: the deep child is released");
    require(chain[1]->rc == 1 && chain[2]->rc == 1 && chain[3]->rc == 1 && chain[4]->rc == 1,
            "unload: four parent levels lose a reference");
    require(deep_parent_count == 1 && deep_parents[0] == chain[5] && chain[5]->rc == 1,
            "unload: the fifth level goes through fn_80238EE8");
    require(destroy_count == 2, "unload: only the waited and released entries are freed");
}

int main(void)
{
    *(Fe10ResourceLockMethod const **)fe10_fe_sLock = lock_table;
    mem1_data = (unsigned char *)fe10_native_archive_decode(OSGetMEM1ArenaLo()) + 0x10000;
    units = mem1_data + 0x100000;
    unit_size = MEMCalcHeapSizeForUnitHeap((uint32_t)sizeof(FE), 64, 8);
    lbl_804CBF90 = MEMCreateExpHeapEx(OSGetMEM2ArenaLo(), 0x100000, 0);
    require(lbl_804CBF90 != NULL, "the probe expanded heap is created");
    exp_free_size = MEMGetAllocatableSizeForExpHeapEx((uintptr_t)lbl_804CBF90, 4);

    check_evict_mode0();
    check_evict_modes();
    check_evict_b();
    check_unload_group();
    printf("resource probe: all checks passed\n");
    return 0;
}
