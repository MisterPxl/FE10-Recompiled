#ifndef FE10_NATIVE_GLYPH_TREE_H
#define FE10_NATIVE_GLYPH_TREE_H

typedef struct Node {
    struct Node *left;
    struct Node *right;
    __UINTPTR_TYPE__ parentAndColor;
    unsigned short key;

#ifdef __cplusplus
    Node *parent() const { return (Node *)(parentAndColor & ~static_cast<__UINTPTR_TYPE__>(1)); }
    void setParent(Node *node) { parentAndColor = (__UINTPTR_TYPE__)node | (parentAndColor & 1); }
    bool isRed() const { return (parentAndColor & 1) != 0; }
    void setRed() { parentAndColor |= 1; }
    void setBlack() { parentAndColor &= ~static_cast<__UINTPTR_TYPE__>(1); }
#endif
} Node;

typedef struct Tree {
    unsigned int size;
    Node sentinel;
    Node *first;
} Tree;

#endif
