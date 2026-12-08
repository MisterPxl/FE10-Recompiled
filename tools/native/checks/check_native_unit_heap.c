/* Windows probe for the unit heap of the native port: the SDK size formula always yields at least
 * the requested number of blocks, blocks are aligned, distinct and inside the heap, an exhausted
 * heap returns null, freed blocks come back, the clear option zeroes blocks, and a randomized run
 * checks that live blocks keep their contents. The game calls the SDK by address, so the probe also
 * checks that the address names reach the same code. */
#include "windows_arenas.h"

#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

uint32_t fn_8030EC9C(uint32_t, uint32_t, int32_t);
void *fn_8030EA0C(void *, uint32_t, uint32_t, int32_t, int32_t);
void fn_8030EB68(void *);
void *fn_8030EB98(void *);
void fn_8030EC2C(void *, void *);

static void require(int condition, const char *description)
{
    if (!condition) {
        fprintf(stderr, "FAIL: %s\n", description);
        exit(1);
    }
}

static uint64_t random_state = 0x9E3779B97F4A7C15ULL;

static uint32_t random_below(uint32_t limit)
{
    random_state ^= random_state << 13;
    random_state ^= random_state >> 7;
    random_state ^= random_state << 17;
    return (uint32_t)(random_state % limit);
}

static void geometry(void)
{
    const uint32_t block_sizes[] = {4, 7, 0x10, 0x20, 0xa8, 0x31};
    const int alignments[] = {4, 8, 16, 32};
    for (unsigned s = 0; s < sizeof block_sizes / sizeof *block_sizes; ++s)
        for (unsigned a = 0; a < 4; ++a)
            for (unsigned shift = 0; shift < 4; ++shift) {
                const uint32_t count = 37;
                const uint32_t size = MEMCalcHeapSizeForUnitHeap(block_sizes[s], count, alignments[a]);
                unsigned char *raw = malloc(size + 64);
                require(raw != NULL, "memory for a heap");
                unsigned char *start = raw + 64 - ((uintptr_t)raw & 63) + shift;
                void *heap = MEMCreateUnitHeapEx(start, size, block_sizes[s], alignments[a], 0);
                require(heap != NULL, "the SDK size holds a heap");
                void *blocks[64];
                uint32_t got = 0;
                void *block;
                while ((block = MEMAllocFromUnitHeap(heap)) != NULL) {
                    require(got < 64, "the heap is bounded");
                    require((uintptr_t)block % (uintptr_t)alignments[a] == 0, "block alignment");
                    require((unsigned char *)block >= start && (unsigned char *)block + block_sizes[s] <= start + size,
                            "block lies inside the heap");
                    for (uint32_t i = 0; i < got; ++i)
                        require(blocks[i] != block, "blocks are distinct");
                    blocks[got++] = block;
                }
                require(got >= count, "at least the requested number of blocks");
                MEMFreeToUnitHeap(heap, blocks[got / 2]);
                require(MEMAllocFromUnitHeap(heap) == blocks[got / 2], "a freed block comes back");
                require(MEMAllocFromUnitHeap(heap) == NULL, "full again");
                MEMDestroyUnitHeap(heap);
                free(raw);
            }
}

enum { SLOTS = 48, BLOCK = 0xa8, COUNT = 0x400 };

int main(void)
{
    geometry();

    /* The game's shape: block 0xa8, 0x400 blocks, alignment 4, option 4, called by address. */
    const uint32_t size = fn_8030EC9C(BLOCK, COUNT, 4);
    require(size == 4 + COUNT * BLOCK + 0x40, "size formula");
    unsigned char *memory = _aligned_malloc(size, 64);
    void *heap = fn_8030EA0C(memory, size, BLOCK, 4, 4);
    require(heap == memory, "an aligned region holds the header at its start");
    unsigned char *blocks[COUNT];
    for (int i = 0; i < COUNT; ++i) {
        blocks[i] = fn_8030EB98(heap);
        require(blocks[i] != NULL, "the first 0x400 blocks exist");
        memset(blocks[i], (unsigned char)i, BLOCK);
    }
    require(fn_8030EB98(heap) == NULL, "exhausted heap returns null");
    for (int i = 0; i < COUNT; ++i)
        for (int byte = 0; byte < BLOCK; ++byte)
            require(blocks[i][byte] == (unsigned char)i, "neighbours do not write into blocks");
    for (int i = 0; i < COUNT; i += 2)
        fn_8030EC2C(heap, blocks[i]);
    for (int i = 0; i < COUNT; i += 2) {
        unsigned char *again = fn_8030EB98(heap);
        require(again != NULL, "freed blocks are reused");
        memset(again, 0xEE, BLOCK);
    }
    require(fn_8030EB98(heap) == NULL, "full after reuse");
    fn_8030EB68(heap);

    /* Randomized: live blocks keep their pattern while others come and go. */
    void *random_heap = MEMCreateUnitHeapEx(memory, size, BLOCK, 4, 0);
    unsigned char *live[SLOTS] = {0};
    unsigned char pattern[SLOTS];
    uint32_t allocations = 0;
    for (int step = 0; step < 20000; ++step) {
        const uint32_t slot = random_below(SLOTS);
        if (live[slot]) {
            for (int byte = 0; byte < BLOCK; ++byte)
                require(live[slot][byte] == pattern[slot], "random: contents survived");
            MEMFreeToUnitHeap(random_heap, live[slot]);
            live[slot] = NULL;
        } else {
            live[slot] = MEMAllocFromUnitHeap(random_heap);
            require(live[slot] != NULL, "random: allocation");
            pattern[slot] = (unsigned char)(1 + random_below(250));
            memset(live[slot], pattern[slot], BLOCK);
            ++allocations;
            for (int other = 0; other < SLOTS; ++other)
                require(other == (int)slot || live[other] != live[slot], "random: no block handed out twice");
        }
    }
    MEMDestroyUnitHeap(random_heap);

    /* The clear option zeroes blocks that held data. */
    void *clearing = MEMCreateUnitHeapEx(memory, size, BLOCK, 4, 1);
    unsigned char *one = MEMAllocFromUnitHeap(clearing);
    memset(one, 0xAB, BLOCK);
    MEMFreeToUnitHeap(clearing, one);
    unsigned char *zeroed = MEMAllocFromUnitHeap(clearing);
    require(zeroed == one, "the freed block comes back first");
    for (int byte = 0; byte < BLOCK; ++byte)
        require(zeroed[byte] == 0, "the clear option zeroes a block");

    /* A region too small for one block gives no heap. */
    require(MEMCreateUnitHeapEx(memory, 0x40, BLOCK, 4, 0) == NULL, "a region without room has no heap");

    printf("unit heap probe: all checks passed (%u random allocations)\n", allocations);
    _aligned_free(memory);
    return 0;
}
