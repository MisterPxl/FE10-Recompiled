/* Windows probe for the nw4r::ut::List stand-in (native-port/windows_arenas.c): order after appends,
 * removal of the first, a middle and the last object, an emptied list, the SDK layout of the list and
 * its links in archive words, and a randomized run against a plain array model. */
#include "memory_ranges.h"
#include "windows_arenas.h"

#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

void fn_802BC1B0(void *, int);
void fn_802BC1C8(void *, void *);
void fn_802BC238(void *, void *);
void *fn_802BC2A4(void *, void *);

struct node {
    void *table;      /* eight bytes here, four on the console */
    uint32_t prev, next;
    int id;
};

static void require(int condition, const char *description)
{
    if (!condition) {
        fprintf(stderr, "FAIL: %s\n", description);
        exit(1);
    }
}

static int walk(void *list, int *ids)
{
    int count = 0;
    for (struct node *n = fn_802BC2A4(list, NULL); n; n = fn_802BC2A4(list, n))
        ids[count++] = n->id;
    return count;
}

static uint64_t random_state = 0x9E3779B97F4A7C15ULL;

static uint32_t random_below(uint32_t limit)
{
    random_state ^= random_state << 13;
    random_state ^= random_state >> 7;
    random_state ^= random_state << 17;
    return (uint32_t)(random_state % limit);
}

int main(void)
{
    static unsigned char mem1[0x100000] __attribute__((aligned(64)));
    fe10_native_memory_set_ranges(mem1, sizeof mem1, NULL, 0);
    struct node *nodes = (struct node *)(mem1 + 0x1000);
    for (int i = 0; i < 64; ++i)
        nodes[i].id = i;

    unsigned char storage[0x20] __attribute__((aligned(8)));
    const int offset = (int)offsetof(struct node, prev);
    fn_802BC1B0(storage, offset);
    int ids[64];
    require(walk(storage, ids) == 0 && fn_802BC2A4(storage, NULL) == NULL, "an empty list has no first object");

    /* The list is 12 bytes: head, tail, count, offset. */
    uint32_t head, tail;
    uint16_t count, stored_offset;
    memcpy(&head, storage, 4);
    memcpy(&tail, storage + 4, 4);
    memcpy(&count, storage + 8, 2);
    memcpy(&stored_offset, storage + 10, 2);
    require(head == 0 && tail == 0 && count == 0 && stored_offset == offset, "initial layout");

    for (int i = 0; i < 5; ++i)
        fn_802BC1C8(storage, &nodes[i]);
    require(walk(storage, ids) == 5 && ids[0] == 0 && ids[4] == 4, "appends keep their order");
    memcpy(&head, storage, 4);
    memcpy(&tail, storage + 4, 4);
    memcpy(&count, storage + 8, 2);
    require(head == fe10_native_archive_encode(&nodes[0]) && tail == fe10_native_archive_encode(&nodes[4])
            && count == 5, "head and tail are archive words");
    require(nodes[2].prev == fe10_native_archive_encode(&nodes[1])
            && nodes[2].next == fe10_native_archive_encode(&nodes[3]), "links are archive words");

    fn_802BC238(storage, &nodes[0]);
    require(walk(storage, ids) == 4 && ids[0] == 1, "removing the first object");
    fn_802BC238(storage, &nodes[4]);
    require(walk(storage, ids) == 3 && ids[2] == 3, "removing the last object");
    fn_802BC238(storage, &nodes[2]);
    require(walk(storage, ids) == 2 && ids[0] == 1 && ids[1] == 3, "removing a middle object");
    require(nodes[2].prev == 0 && nodes[2].next == 0, "a removed object's links are cleared");
    fn_802BC238(storage, &nodes[1]);
    fn_802BC238(storage, &nodes[3]);
    require(walk(storage, ids) == 0, "an emptied list");
    memcpy(&head, storage, 4);
    memcpy(&tail, storage + 4, 4);
    memcpy(&count, storage + 8, 2);
    require(head == 0 && tail == 0 && count == 0, "an emptied list has no head or tail");
    fn_802BC1C8(storage, &nodes[7]);
    require(walk(storage, ids) == 1 && ids[0] == 7, "a list is reusable");
    fn_802BC238(storage, &nodes[7]);

    /* Randomized against an array. */
    int model[64], size = 0;
    int in_list[64] = {0};
    for (int step = 0; step < 50000; ++step) {
        const int id = (int)random_below(64);
        if (in_list[id]) {
            int at = 0;
            while (model[at] != id)
                ++at;
            memmove(model + at, model + at + 1, (size_t)(size - at - 1) * sizeof(int));
            --size;
            in_list[id] = 0;
            fn_802BC238(storage, &nodes[id]);
        } else {
            model[size++] = id;
            in_list[id] = 1;
            fn_802BC1C8(storage, &nodes[id]);
        }
        if (step % 97 == 0) {
            const int found = walk(storage, ids);
            require(found == size, "random: the same number of objects");
            for (int i = 0; i < size; ++i)
                require(ids[i] == model[i], "random: the same order");
        }
    }
    printf("list probe: all checks passed\n");
    return 0;
}
