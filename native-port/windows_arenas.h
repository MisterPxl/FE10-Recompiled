#ifndef FE10_WINDOWS_ARENAS_H
#define FE10_WINDOWS_ARENAS_H

#ifdef __cplusplus
extern "C" {
#endif

__UINT32_TYPE__ OSGetMEM1ArenaLo(void);
__UINT32_TYPE__ OSGetMEM1ArenaHi(void);
__UINT32_TYPE__ OSGetMEM2ArenaLo(void);
__UINT32_TYPE__ OSGetMEM2ArenaHi(void);
void OSSetMEM1ArenaLo(__UINT32_TYPE__ address);
void OSSetMEM2ArenaLo(__UINT32_TYPE__ address);
void *OSGetArenaLo(void);
void *OSGetArenaHi(void);

void fe10_native_game_heap_lock(void);
void fe10_native_game_heap_unlock(void);

/* Expanded heaps. The heap argument is what MEMCreateExpHeapEx returned (a host pointer)
 * or the Wii address of the heap. A negative alignment allocates from the high end. */
void *MEMCreateExpHeapEx(__UINT32_TYPE__ start, __UINT32_TYPE__ size, int flags);
void *MEMAllocFromExpHeapEx(__UINTPTR_TYPE__ heap, __UINT32_TYPE__ size, __INT32_TYPE__ alignment);
void MEMFreeToExpHeap(__UINTPTR_TYPE__ heap, __UINTPTR_TYPE__ block);
__UINT32_TYPE__ MEMGetAllocatableSizeForExpHeapEx(__UINTPTR_TYPE__ heap, __INT32_TYPE__ alignment);
void MEMInitAllocatorForExpHeap(void *storage, void *heap, int alignment);
__UINT32_TYPE__ MEMAllocFromAllocator(void *storage, __UINT32_TYPE__ size);
void MEMFreeToAllocator(void *storage, __UINTPTR_TYPE__ block);

/* Unit heaps: fixed-size blocks in memory the game supplies, addressed by host pointers. */
__UINT32_TYPE__ MEMCalcHeapSizeForUnitHeap(__UINT32_TYPE__ block_size, __UINT32_TYPE__ count, __INT32_TYPE__ alignment);
void *MEMCreateUnitHeapEx(void *start, __UINT32_TYPE__ size, __UINT32_TYPE__ block_size, __INT32_TYPE__ alignment,
                          __UINT16_TYPE__ options);
void MEMDestroyUnitHeap(void *heap);
void *MEMAllocFromUnitHeap(void *heap);
void MEMFreeToUnitHeap(void *heap, void *block);

#ifdef __cplusplus
}
#endif
#endif
