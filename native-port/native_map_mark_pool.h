#ifndef FE10_NATIVE_MAP_MARK_POOL_H
#define FE10_NATIVE_MAP_MARK_POOL_H

typedef struct PoolNode {
    struct PoolNode *a, *b;
    unsigned char timer, pad9;
    short id, x, y;
} PoolNode;

typedef struct ObjPair {
    PoolNode *a;
    PoolNode **b, **cur;
    PoolNode *head, *tail;
    int used, count;
} ObjPair;

#endif
