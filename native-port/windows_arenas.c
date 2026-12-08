#include "windows_arenas.h"
#include "memory_ranges.h"
#include "pointer_slots.h"

#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>

_Noreturn void OSPanic(const char *file, int line, const char *format, ...);

enum { MEM1_SIZE = 24 * 1024 * 1024, MEM2_SIZE = 64 * 1024 * 1024 };
static const uint32_t mem1_base = 0x80000000U;
static const uint32_t mem2_base = 0x90000000U;
static unsigned char *window;
static INIT_ONCE arena_once = INIT_ONCE_STATIC_INIT;
static CRITICAL_SECTION game_heap_lock;
static uint32_t mem1_lo, mem2_lo;

static BOOL CALLBACK initialize_arenas(PINIT_ONCE once, PVOID parameter, PVOID *context)
{
    (void)once;
    (void)parameter;
    (void)context;
    window = VirtualAlloc(NULL, MEM1_SIZE + MEM2_SIZE, MEM_RESERVE | MEM_COMMIT, PAGE_READWRITE);
    if (!window)
        return FALSE;
    if (!fe10_native_ptr32_set_window(window, MEM1_SIZE + MEM2_SIZE)) {
        VirtualFree(window, 0, MEM_RELEASE);
        window = NULL;
        return FALSE;
    }

    fe10_native_memory_set_ranges(window, MEM1_SIZE, window + MEM1_SIZE, MEM2_SIZE);
    /* A zero pointer-slot offset represents NULL. */
    mem1_lo = mem1_base + 32;
    mem2_lo = mem2_base;
    InitializeCriticalSection(&game_heap_lock);
    return TRUE;
}

static void ensure_arenas(void)
{
    if (!InitOnceExecuteOnce(&arena_once, initialize_arenas, NULL, NULL))
        OSPanic(__FILE__, __LINE__, "Could not allocate the MEM1/MEM2 window");
}

uint32_t OSGetMEM1ArenaLo(void) { ensure_arenas(); return mem1_lo; }
uint32_t OSGetMEM1ArenaHi(void) { ensure_arenas(); return mem1_base + MEM1_SIZE; }
uint32_t OSGetMEM2ArenaLo(void) { ensure_arenas(); return mem2_lo; }
uint32_t OSGetMEM2ArenaHi(void) { ensure_arenas(); return mem2_base + MEM2_SIZE; }

void OSSetMEM1ArenaLo(uint32_t address)
{
    ensure_arenas();
    if (address < mem1_base + 32 || address > OSGetMEM1ArenaHi())
        OSPanic(__FILE__, __LINE__, "Invalid MEM1 arena low address: 0x%08x", address);
    mem1_lo = address;
}

void OSSetMEM2ArenaLo(uint32_t address)
{
    ensure_arenas();
    if (address < mem2_base || address > OSGetMEM2ArenaHi())
        OSPanic(__FILE__, __LINE__, "Invalid MEM2 arena low address: 0x%08x", address);
    mem2_lo = address;
}

void *OSGetArenaLo(void)
{
    uint32_t offset = OSGetMEM1ArenaLo() - mem1_base;
    return window + offset;
}

void *OSGetArenaHi(void)
{
    ensure_arenas();
    return window + MEM1_SIZE;
}

void fe10_native_game_heap_lock(void)
{
    ensure_arenas();
    EnterCriticalSection(&game_heap_lock);
}

void fe10_native_game_heap_unlock(void)
{
    LeaveCriticalSection(&game_heap_lock);
}

/* Expanded heaps follow the Wii SDK model. The heap header sits at the start of its region and
 * every block starts with a 16-byte header. All links are Wii addresses, so that the game's own
 * pointers and the heap agree on one address space. Free blocks form a list sorted by address
 * and used blocks a list in allocation order. */
enum {
    EXP_HEAP_SIGNATURE = 0x45585048,
    BLOCK_FREE = 0x4652,
    BLOCK_USED = 0x5544,
    BLOCK_HEADER = 16,
    MIN_FREE_BLOCK = BLOCK_HEADER + 4,
    MAX_ALIGNMENT = 0x4000,
    HEAP_OPTION_CLEAR = 1,
};

struct exp_heap {
    uint32_t signature;
    uint32_t area_start, area_end;
    uint32_t free_head, free_tail, used_head, used_tail;
    uint32_t options;
    SRWLOCK lock;
};

/* A free block's size excludes the header. A used block's flags hold the padding that precedes
 * its header and its size includes any remainder too small to become a free block. */
struct exp_block {
    uint16_t signature;
    uint16_t flags;
    uint32_t size;
    uint32_t prev, next;
};

_Static_assert(sizeof(struct exp_block) == BLOCK_HEADER, "SDK memory block header");

struct exp_allocator {
    struct exp_heap *heap;
    uint32_t alignment;
};

_Static_assert(sizeof(struct exp_allocator) == 16, "DEMO allocator storage");

static struct exp_block *block_at(uint32_t address) { return fe10_native_archive_decode(address); }

static uint32_t align_up(uint32_t value, uint32_t alignment)
{
    return (uint32_t)(((uint64_t)value + alignment - 1) & ~(uint64_t)(alignment - 1));
}

static void list_remove(uint32_t *head, uint32_t *tail, uint32_t address)
{
    struct exp_block *block = block_at(address);
    if (block->prev) block_at(block->prev)->next = block->next; else *head = block->next;
    if (block->next) block_at(block->next)->prev = block->prev; else *tail = block->prev;
}

static void list_append(uint32_t *head, uint32_t *tail, uint32_t address)
{
    struct exp_block *block = block_at(address);
    block->prev = *tail;
    block->next = 0;
    if (*tail) block_at(*tail)->next = address; else *head = address;
    *tail = address;
}

static void free_insert(struct exp_heap *heap, uint32_t address, uint32_t size)
{
    struct exp_block *block = block_at(address);
    block->signature = BLOCK_FREE;
    block->flags = 0;
    block->size = size;
    uint32_t next = heap->free_head, prev = 0;
    while (next && next < address) {
        prev = next;
        next = block_at(next)->next;
    }
    block->prev = prev;
    block->next = next;
    if (prev) block_at(prev)->next = address; else heap->free_head = address;
    if (next) block_at(next)->prev = address; else heap->free_tail = address;
}

static void free_coalesce(struct exp_heap *heap, uint32_t address)
{
    struct exp_block *block = block_at(address);
    if (block->next && address + BLOCK_HEADER + block->size == block->next) {
        const struct exp_block *next = block_at(block->next);
        block->size += BLOCK_HEADER + next->size;
        list_remove(&heap->free_head, &heap->free_tail, block->next);
    }
    if (block->prev) {
        struct exp_block *prev = block_at(block->prev);
        if (block->prev + BLOCK_HEADER + prev->size == address) {
            prev->size += BLOCK_HEADER + block->size;
            list_remove(&heap->free_head, &heap->free_tail, address);
        }
    }
}

/* Place a used block whose data starts at user inside the free block at address. */
static uint32_t carve(struct exp_heap *heap, uint32_t address, uint32_t user, uint32_t size)
{
    const uint32_t end = address + BLOCK_HEADER + block_at(address)->size;
    const uint32_t leading = user - BLOCK_HEADER - address;
    const uint32_t trailing = end - (user + size);
    list_remove(&heap->free_head, &heap->free_tail, address);

    uint32_t padding = 0, used_size = size;
    if (leading >= MIN_FREE_BLOCK) free_insert(heap, address, leading - BLOCK_HEADER);
    else padding = leading;
    if (trailing >= MIN_FREE_BLOCK) free_insert(heap, user + size, trailing - BLOCK_HEADER);
    else used_size += trailing;

    struct exp_block *block = block_at(user - BLOCK_HEADER);
    block->signature = BLOCK_USED;
    block->flags = (uint16_t)padding;
    block->size = used_size;
    list_append(&heap->used_head, &heap->used_tail, user - BLOCK_HEADER);
    return used_size;
}

/* The handle is what MEMCreateExpHeapEx returned, a host pointer the game keeps, or its Wii address. */
static struct exp_heap *heap_from_word(uintptr_t handle)
{
    /* Wii addresses start at 0x80000000. Pointer slots are offsets into the native window. */
    const uint32_t word = (uint32_t)handle;
    struct exp_heap *heap = fe10_native_memory_contains(handle) ? (struct exp_heap *)handle
        : word >= mem1_base ? fe10_native_archive_decode(word) : fe10_native_ptr32_decode(word);
    if (!heap || heap->signature != EXP_HEAP_SIGNATURE)
        OSPanic(__FILE__, __LINE__, "Not an expanded heap: 0x%08x", word);
    return heap;
}

static uint32_t block_word(uintptr_t block)
{
    return fe10_native_memory_contains(block) ? fe10_native_archive_encode((const void *)block) : (uint32_t)block;
}

void *MEMCreateExpHeapEx(uint32_t start, uint32_t size, int flags)
{
    ensure_arenas();
    uint32_t lo = fe10_native_archive_is_mem2(start) ? mem2_base : mem1_base + 32;
    uint32_t hi = fe10_native_archive_is_mem2(start) ? OSGetMEM2ArenaHi() : OSGetMEM1ArenaHi();
    if (start < lo || start >= hi || size > hi - start || start % _Alignof(struct exp_heap) != 0)
        return NULL;
    const uint32_t area_start = align_up(start + sizeof(struct exp_heap), 16);
    const uint32_t area_end = (start + size) & ~3U;
    if (area_start > area_end || area_end - area_start < MIN_FREE_BLOCK)
        return NULL;

    struct exp_heap *heap = fe10_native_archive_decode(start);
    heap->signature = EXP_HEAP_SIGNATURE;
    heap->area_start = area_start;
    heap->area_end = area_end;
    heap->free_head = heap->free_tail = heap->used_head = heap->used_tail = 0;
    heap->options = (uint32_t)flags;
    InitializeSRWLock(&heap->lock);
    free_insert(heap, area_start, area_end - area_start - BLOCK_HEADER);
    return heap;
}

/* A positive alignment allocates from the low end, a negative one from the high end. */
void *MEMAllocFromExpHeapEx(uintptr_t heap_word, uint32_t size, int32_t alignment)
{
    struct exp_heap *heap = heap_from_word(heap_word);
    const bool from_tail = alignment < 0;
    const uint32_t align = from_tail ? 0U - (uint32_t)alignment : (uint32_t)alignment;
    if (align < 4 || align > MAX_ALIGNMENT || (align & (align - 1)) != 0
        || size > heap->area_end - heap->area_start)
        return NULL;
    size = size ? align_up(size, 4) : 4;

    void *result = NULL;
    AcquireSRWLockExclusive(&heap->lock);
    for (uint32_t address = from_tail ? heap->free_tail : heap->free_head; address;
         address = from_tail ? block_at(address)->prev : block_at(address)->next) {
        const uint32_t end = address + BLOCK_HEADER + block_at(address)->size;
        uint32_t user;
        if (from_tail) {
            if (end - address < BLOCK_HEADER + size)
                continue;
            user = (end - size) & ~(align - 1);
            if (user < address + BLOCK_HEADER)
                continue;
        } else {
            user = align_up(address + BLOCK_HEADER, align);
            if ((uint64_t)user + size > end)
                continue;
        }
        const uint32_t used_size = carve(heap, address, user, size);
        result = fe10_native_archive_decode(user);
        if (heap->options & HEAP_OPTION_CLEAR)
            memset(result, 0, used_size);
        break;
    }
    ReleaseSRWLockExclusive(&heap->lock);
    return result;
}

/* The block is a host pointer or a Wii address, as the original passes either. */
void MEMFreeToExpHeap(uintptr_t heap_word, uintptr_t block)
{
    struct exp_heap *heap = heap_from_word(heap_word);
    const uint32_t user = block_word(block);
    if (user < heap->area_start + BLOCK_HEADER || user >= heap->area_end)
        OSPanic(__FILE__, __LINE__, "Block 0x%08x is outside its expanded heap", user);

    AcquireSRWLockExclusive(&heap->lock);
    const struct exp_block *used = block_at(user - BLOCK_HEADER);
    if (used->signature != BLOCK_USED)
        OSPanic(__FILE__, __LINE__, "Block 0x%08x is not an allocated block", user);
    const uint32_t start = user - BLOCK_HEADER - used->flags;
    const uint32_t end = user + used->size;
    list_remove(&heap->used_head, &heap->used_tail, user - BLOCK_HEADER);
    free_insert(heap, start, end - start - BLOCK_HEADER);
    free_coalesce(heap, start);
    ReleaseSRWLockExclusive(&heap->lock);
}

uint32_t MEMGetAllocatableSizeForExpHeapEx(uintptr_t heap_word, int32_t alignment)
{
    struct exp_heap *heap = heap_from_word(heap_word);
    const uint32_t align = alignment < 0 ? 0U - (uint32_t)alignment : (uint32_t)alignment;
    if (align < 4 || align > MAX_ALIGNMENT || (align & (align - 1)) != 0)
        return 0;

    uint32_t largest = 0;
    AcquireSRWLockShared(&heap->lock);
    for (uint32_t address = heap->free_head; address; address = block_at(address)->next) {
        const uint32_t end = address + BLOCK_HEADER + block_at(address)->size;
        const uint32_t user = align_up(address + BLOCK_HEADER, align);
        if (user < end && ((end - user) & ~3U) > largest)
            largest = (end - user) & ~3U;
    }
    ReleaseSRWLockShared(&heap->lock);
    return largest;
}

void MEMInitAllocatorForExpHeap(void *storage, void *heap, int alignment)
{
    if (alignment <= 0 || (alignment & (alignment - 1)) != 0)
        OSPanic(__FILE__, __LINE__, "Invalid DEMO heap alignment: %d", alignment);
    const struct exp_allocator allocator = {heap, (uint32_t)alignment};
    memcpy(storage, &allocator, sizeof allocator);
}

uint32_t MEMAllocFromAllocator(void *storage, uint32_t size)
{
    struct exp_allocator allocator;
    memcpy(&allocator, storage, sizeof allocator);
    void *block = MEMAllocFromExpHeapEx(fe10_native_archive_encode(allocator.heap), size,
                                        (int32_t)allocator.alignment);
    return block ? fe10_native_archive_encode(block) : 0;
}

void MEMFreeToAllocator(void *storage, uintptr_t block)
{
    struct exp_allocator allocator;
    memcpy(&allocator, storage, sizeof allocator);
    MEMFreeToExpHeap(fe10_native_archive_encode(allocator.heap), block);
}

/* The game calls the SDK by address. */
void *fn_8030E344(uintptr_t heap, uint32_t size, int32_t alignment) { return MEMAllocFromExpHeapEx(heap, size, alignment); }
void fn_8030E3F4(uintptr_t heap, uintptr_t block) { MEMFreeToExpHeap(heap, block); }
uint32_t fn_8030E4C0(uintptr_t heap, int32_t alignment) { return MEMGetAllocatableSizeForExpHeapEx(heap, alignment); }

/* Unit heaps (mem_unitHeap.c of the SDK) hand out fixed-size blocks from a free list. The heap and its
 * blocks live in memory the game supplies, and the game passes and keeps host pointers to both, so
 * nothing here converts addresses. A free block holds the offset of the next free block from the heap
 * header in its first four bytes (zero ends the list), which any block of four bytes or more can hold.
 * The SDK reserves 0x40 bytes of header and one alignment of slack in its size formula
 * (MEMCalcHeapSizeForUnitHeap); the header here fits in the first 0x3c bytes, so a heap sized by that
 * formula holds at least the requested number of blocks. */
enum {
    UNIT_HEAP_SIGNATURE = 0x554E5448,
    UNIT_HEAP_HEADER = 0x40,
    UNIT_HEAP_HEAD_SPACE = 0x3c,
};

struct unit_heap {
    uint32_t signature;
    uint32_t area_start, area_end;   /* offsets from the header */
    uint32_t free_head;              /* offset of the first free block, 0 when none */
    uint32_t block_size;             /* distance between blocks, a multiple of the alignment */
    uint32_t alignment;
    uint32_t options;
    uint32_t free_count;
};

_Static_assert(sizeof(struct unit_heap) <= UNIT_HEAP_HEAD_SPACE, "unit heap header space");

static struct unit_heap *unit_heap_check(void *handle)
{
    struct unit_heap *heap = handle;
    if (!heap || heap->signature != UNIT_HEAP_SIGNATURE)
        OSPanic(__FILE__, __LINE__, "Not a unit heap: %p", handle);
    return heap;
}

static uint32_t unit_block_stride(uint32_t block_size, uint32_t alignment)
{
    return align_up(block_size, alignment);
}

static uint32_t unit_link_get(const struct unit_heap *heap, uint32_t offset)
{
    uint32_t next;
    memcpy(&next, (const unsigned char *)heap + offset, sizeof next);
    return next;
}

static void unit_link_set(struct unit_heap *heap, uint32_t offset, uint32_t next)
{
    memcpy((unsigned char *)heap + offset, &next, sizeof next);
}

uint32_t MEMCalcHeapSizeForUnitHeap(uint32_t block_size, uint32_t count, int32_t alignment)
{
    return (uint32_t)alignment + count * unit_block_stride(block_size, (uint32_t)alignment) + UNIT_HEAP_HEADER;
}

void *MEMCreateUnitHeapEx(void *start, uint32_t size, uint32_t block_size, int32_t alignment, uint16_t options)
{
    if (alignment < 4 || alignment > 32 || (alignment & (alignment - 1)) != 0 || block_size < 4)
        OSPanic(__FILE__, __LINE__, "Invalid unit heap geometry: block %u, alignment %d", block_size, alignment);

    const uintptr_t base = ((uintptr_t)start + 3) & ~(uintptr_t)3;
    const uintptr_t end = ((uintptr_t)start + size) & ~(uintptr_t)3;
    if (base > end || end - base > 0xFFFFFFFFU)
        return NULL;
    const uintptr_t first = (base + UNIT_HEAP_HEAD_SPACE + (uintptr_t)alignment - 1) & ~(uintptr_t)(alignment - 1);
    if (first >= end)
        return NULL;
    const uint32_t stride = unit_block_stride(block_size, (uint32_t)alignment);
    const uint32_t count = (uint32_t)((end - first) / stride);
    if (count == 0)
        return NULL;

    struct unit_heap *heap = (struct unit_heap *)base;
    heap->signature = UNIT_HEAP_SIGNATURE;
    heap->area_start = (uint32_t)(first - base);
    heap->area_end = heap->area_start + count * stride;
    heap->block_size = stride;
    heap->alignment = (uint32_t)alignment;
    heap->options = options;
    heap->free_count = count;
    heap->free_head = heap->area_start;
    for (uint32_t block = 0; block < count; ++block) {
        const uint32_t offset = heap->area_start + block * stride;
        unit_link_set(heap, offset, block + 1 < count ? offset + stride : 0);
    }
    return heap;
}

void MEMDestroyUnitHeap(void *handle)
{
    unit_heap_check(handle)->signature = 0;
}

void *MEMAllocFromUnitHeap(void *handle)
{
    struct unit_heap *heap = unit_heap_check(handle);
    const uint32_t offset = heap->free_head;
    if (!offset)
        return NULL;
    heap->free_head = unit_link_get(heap, offset);
    --heap->free_count;
    unsigned char *block = (unsigned char *)heap + offset;
    if (heap->options & HEAP_OPTION_CLEAR)
        memset(block, 0, heap->block_size);
    return block;
}

void MEMFreeToUnitHeap(void *handle, void *block)
{
    struct unit_heap *heap = unit_heap_check(handle);
    const uintptr_t address = (uintptr_t)block;
    const uintptr_t base = (uintptr_t)heap;
    if (address < base + heap->area_start || address >= base + heap->area_end
        || (address - base - heap->area_start) % heap->block_size != 0)
        OSPanic(__FILE__, __LINE__, "Block %p does not belong to unit heap %p", block, handle);
    const uint32_t offset = (uint32_t)(address - base);
    unit_link_set(heap, offset, heap->free_head);
    heap->free_head = offset;
    ++heap->free_count;
}

/* More SDK calls by address. The creation of an expanded heap takes the region as a host pointer or a
 * Wii address, as the original passes either. */
void *fn_8030E294(uintptr_t start, uint32_t size, int32_t flags)
{
    return MEMCreateExpHeapEx(block_word(start), size, flags);
}

void *fn_8030ECD8(void *storage, uint32_t size) { return (void *)(uintptr_t)MEMAllocFromAllocator(storage, size); }

uint32_t fn_8030EC9C(uint32_t block_size, uint32_t count, int32_t alignment)
{
    return MEMCalcHeapSizeForUnitHeap(block_size, count, alignment);
}

void *fn_8030EA0C(void *start, uint32_t size, uint32_t block_size, int32_t alignment, int32_t options)
{
    return MEMCreateUnitHeapEx(start, size, block_size, alignment, (uint16_t)options);
}

void fn_8030EB68(void *heap) { MEMDestroyUnitHeap(heap); }
void *fn_8030EB98(void *heap) { return MEMAllocFromUnitHeap(heap); }
void fn_8030EC2C(void *heap, void *block) { MEMFreeToUnitHeap(heap, block); }

/* One unit declares fn_8030EC2C without extern "C" and refers to the C++ mangled name. */
void fn_8030EC2C_cpp(void *heap, void *block) __asm__("_Z11fn_8030EC2CPvS_");
void fn_8030EC2C_cpp(void *heap, void *block) { MEMFreeToUnitHeap(heap, block); }

/* nw4r::ut::List (ut_list.cpp, 0x802BC1B0..0x802BC2C4): a doubly linked list of objects that carry their
 * own link at a fixed offset. The head, the tail and the links hold archive words (Wii addresses), as
 * the entries of the archive manager do, so the 12-byte list and the 8-byte link keep the SDK layout.
 * The functions take and return host pointers. The caller gives the offset of the link in its object;
 * the archive manager's entries have the table pointer widened to eight bytes, so it passes the
 * native offset (see tools/native/overlays/native_archive_overlay.py). */
struct ut_list {
    uint32_t head, tail;
    uint16_t count, offset;
};

struct ut_link {
    uint32_t prev, next;
};

_Static_assert(sizeof(struct ut_list) == 12 && sizeof(struct ut_link) == 8, "nw4r list layout");

static struct ut_link *ut_link_of(const struct ut_list *list, uint32_t word)
{
    return (struct ut_link *)((unsigned char *)fe10_native_archive_decode(word) + list->offset);
}

void nw4r_ut_list_init(void *storage, uint16_t offset)
{
    struct ut_list *list = storage;
    list->head = list->tail = 0;
    list->count = 0;
    list->offset = offset;
}

void nw4r_ut_list_append(void *storage, void *object)
{
    struct ut_list *list = storage;
    const uint32_t word = fe10_native_archive_encode(object);
    struct ut_link *link = ut_link_of(list, word);
    if (list->head == 0) {
        link->prev = link->next = 0;
        list->head = list->tail = word;
    } else {
        link->prev = list->tail;
        link->next = 0;
        ut_link_of(list, list->tail)->next = word;
        list->tail = word;
    }
    ++list->count;
}

void nw4r_ut_list_remove(void *storage, void *object)
{
    struct ut_list *list = storage;
    struct ut_link *link = ut_link_of(list, fe10_native_archive_encode(object));
    if (link->prev == 0) list->head = link->next; else ut_link_of(list, link->prev)->next = link->next;
    if (link->next == 0) list->tail = link->prev; else ut_link_of(list, link->next)->prev = link->prev;
    link->prev = link->next = 0;
    --list->count;
}

void *nw4r_ut_list_next(void *storage, void *object)
{
    struct ut_list *list = storage;
    if (!object)
        return fe10_native_archive_decode(list->head);
    return fe10_native_archive_decode(ut_link_of(list, fe10_native_archive_encode(object))->next);
}

void fn_802BC1B0(void *list, int offset) { nw4r_ut_list_init(list, (uint16_t)offset); }
void fn_802BC1C8(void *list, void *object) { nw4r_ut_list_append(list, object); }
void fn_802BC238(void *list, void *object) { nw4r_ut_list_remove(list, object); }
void *fn_802BC2A4(void *list, void *object) { return nw4r_ut_list_next(list, object); }

/* Two units declare these without extern "C" and refer to the C++ mangled names. */
void fn_802BC238_cpp(void *list, void *object) __asm__("_Z11fn_802BC238PvS_");
void fn_802BC238_cpp(void *list, void *object) { nw4r_ut_list_remove(list, object); }
void *fn_802BC2A4_cpp(void *list, void *object) __asm__("_Z11fn_802BC2A4PvS_");
void *fn_802BC2A4_cpp(void *list, void *object) { return nw4r_ut_list_next(list, object); }
