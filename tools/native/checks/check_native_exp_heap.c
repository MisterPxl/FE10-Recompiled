/* Windows probe for the expanded heap of the native port: alignment, both allocation ends,
 * coalescing on free, the clear option, both pointer spellings and a randomized run that
 * checks that live blocks never overlap or lose their contents. */
#include "memory_ranges.h"
#include "windows_arenas.h"

#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static void require(int condition, const char *description)
{
    if (!condition) {
        fprintf(stderr, "FAIL: %s\n", description);
        exit(1);
    }
}

static uint32_t wii(const void *pointer) { return fe10_native_archive_encode(pointer); }

static uint64_t random_state = 0x9E3779B97F4A7C15ULL;

static uint32_t random_below(uint32_t limit)
{
    random_state ^= random_state << 13;
    random_state ^= random_state >> 7;
    random_state ^= random_state << 17;
    return (uint32_t)(random_state % limit);
}

enum { SLOTS = 96, REGION = 1 << 20 };

struct live {
    unsigned char *data;
    uint32_t size;
    unsigned char pattern;
};

static void check_live(const struct live *blocks, uint32_t heap_start, uint32_t heap_end)
{
    for (int i = 0; i < SLOTS; ++i) {
        if (!blocks[i].data)
            continue;
        const uint32_t address = wii(blocks[i].data);
        require(address >= heap_start && address + blocks[i].size <= heap_end, "block lies inside the heap");
        for (uint32_t byte = 0; byte < blocks[i].size; ++byte)
            require(blocks[i].data[byte] == blocks[i].pattern, "block contents survived other operations");
        for (int j = i + 1; j < SLOTS; ++j) {
            if (!blocks[j].data)
                continue;
            const uint32_t other = wii(blocks[j].data);
            require(address + blocks[i].size <= other || other + blocks[j].size <= address,
                    "live blocks do not overlap");
        }
    }
}

int main(void)
{
    const uint32_t base = (OSGetMEM2ArenaLo() + 31) & ~31U;
    unsigned char *heap = MEMCreateExpHeapEx(base, REGION, 0);
    require(heap != NULL, "create a heap over MEM2");
    const uint32_t word = wii(heap);
    require(MEMCreateExpHeapEx(base, 16, 0) == NULL, "a region too small for a block is refused");
    require(MEMCreateExpHeapEx(0x10, REGION, 0) == NULL, "an address outside the arenas is refused");
    const uint32_t initial = MEMGetAllocatableSizeForExpHeapEx(word, 4);
    require(initial > REGION - 256 && initial < REGION, "the whole region is allocatable apart from headers");

    /* Basic allocation, alignment and the two ends. */
    unsigned char *a = MEMAllocFromExpHeapEx(word, 100, 32);
    unsigned char *b = MEMAllocFromExpHeapEx(word, 64, -64);
    unsigned char *c = MEMAllocFromExpHeapEx(word, 0, 4);
    require(a && b && c, "three allocations succeed");
    require(wii(a) % 32 == 0 && wii(b) % 64 == 0 && wii(c) % 4 == 0, "alignments are honored");
    require(wii(a) < wii(c) && wii(c) < wii(b), "positive alignment takes the low end, negative the high end");
    memset(a, 0xA1, 100);
    memset(b, 0xB2, 64);
    require(MEMAllocFromExpHeapEx(word, 8, 3) == NULL && MEMAllocFromExpHeapEx(word, 8, 0) == NULL
            && MEMAllocFromExpHeapEx(word, 8, 0x8000) == NULL, "invalid alignments are refused");
    require(MEMAllocFromExpHeapEx(word, REGION, 4) == NULL, "an oversized request fails");
    require(MEMGetAllocatableSizeForExpHeapEx(word, 4) < initial, "the allocatable size shrinks");

    MEMFreeToExpHeap(word, (uintptr_t)a);
    MEMFreeToExpHeap(word, (uintptr_t)c);
    MEMFreeToExpHeap(word, wii(b));
    require(MEMGetAllocatableSizeForExpHeapEx(word, 4) == initial,
            "freeing in any order merges the heap back into one block");
    unsigned char *whole = MEMAllocFromExpHeapEx(word, initial, 4);
    require(whole != NULL, "the merged heap serves the full allocatable size");
    MEMFreeToExpHeap(word, (uintptr_t)whole);

    /* Randomized run. */
    struct live blocks[SLOTS] = {0};
    static const int32_t alignments[] = {4, 8, 16, 32, 64, 128, 0x1000};
    const uint32_t heap_start = base, heap_end = base + REGION;
    uint32_t successes = 0, failures = 0;
    for (int step = 0; step < 6000; ++step) {
        const uint32_t slot = random_below(SLOTS);
        if (blocks[slot].data) {
            for (uint32_t byte = 0; byte < blocks[slot].size; ++byte)
                require(blocks[slot].data[byte] == blocks[slot].pattern, "block intact at free");
            if (random_below(2)) MEMFreeToExpHeap(word, (uintptr_t)blocks[slot].data);
            else MEMFreeToExpHeap(word, wii(blocks[slot].data));
            blocks[slot].data = NULL;
        } else {
            const uint32_t size = 1 + random_below(random_below(8) == 0 ? 60000 : 3000);
            int32_t alignment = alignments[random_below(7)];
            if (random_below(3) == 0) alignment = -alignment;
            unsigned char *block = MEMAllocFromExpHeapEx(word, size, alignment);
            if (!block) { ++failures; continue; }
            ++successes;
            const int32_t magnitude = alignment < 0 ? -alignment : alignment;
            require(wii(block) % magnitude == 0, "random allocation is aligned");
            blocks[slot] = (struct live){block, size, (unsigned char)(1 + random_below(250))};
            memset(block, blocks[slot].pattern, size);
        }
        if (step % 250 == 0)
            check_live(blocks, heap_start, heap_end);
    }
    check_live(blocks, heap_start, heap_end);
    for (int i = 0; i < SLOTS; ++i)
        if (blocks[i].data)
            MEMFreeToExpHeap(word, (uintptr_t)blocks[i].data);
    require(MEMGetAllocatableSizeForExpHeapEx(word, 4) == initial, "all blocks freed restores the heap");
    require(successes > 1000, "the random run made progress");
    printf("random run: %u allocations, %u refused, heap restored to %u bytes\n", successes, failures, initial);

    /* The clear option zeroes every allocation. */
    const uint32_t second_base = base + REGION;
    unsigned char *clearing = MEMCreateExpHeapEx(second_base, 4096, 1);
    require(clearing != NULL, "create a clearing heap");
    unsigned char *dirty = MEMAllocFromExpHeapEx(wii(clearing), 256, 32);
    require(dirty != NULL, "allocate from the clearing heap");
    memset(dirty, 0xFF, 256);
    MEMFreeToExpHeap(wii(clearing), (uintptr_t)dirty);
    unsigned char *clean = MEMAllocFromExpHeapEx(wii(clearing), 256, 32);
    require(clean == dirty, "the freed block is reused");
    for (int i = 0; i < 256; ++i)
        require(clean[i] == 0, "the clear option zeroes the block");

    /* DEMO's forward allocator now sits on the same heap. */
    unsigned char storage[16];
    MEMInitAllocatorForExpHeap(storage, heap, 32);
    const uint32_t first = MEMAllocFromAllocator(storage, 1000);
    const uint32_t second = MEMAllocFromAllocator(storage, 1000);
    require(first && second && first % 32 == 0 && second % 32 == 0 && second >= first + 1000,
            "the allocator returns aligned, distinct blocks");
    MEMFreeToAllocator(storage, first);
    MEMFreeToAllocator(storage, second);
    require(MEMGetAllocatableSizeForExpHeapEx(word, 4) == initial, "the allocator frees into the heap");

    puts("expanded heap: alignment, both ends, coalescing, clear option, address forms and random run verified");
    return 0;
}
