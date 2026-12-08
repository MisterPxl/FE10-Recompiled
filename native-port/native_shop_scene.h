#ifndef FE10_NATIVE_SHOP_SCENE_H
#define FE10_NATIVE_SHOP_SCENE_H

#include "ui_resource_reference.h"

typedef struct NativeShopStock {
    int size;
    void *prev;
    void *next;
} NativeShopStock;

/* Keep the stock list after the three fields of the scene's existing UI list. */
typedef struct NativeShopUiPrefix {
    unsigned char state[0x34];
    NativeShopStock widgets;
} NativeShopUiPrefix;

#define FE10_SHOP_SCENE_FIELDS(Stock, Widget, Selection) \
    NativeShopUiPrefix ui; \
    Stock l; \
    Widget *x4c, *x50, *x54; \
    Selection *x58; \
    unsigned char x5c, x5d, x5e; \
    float x60; \
    const void *x64; \
    void *x68

typedef struct NativeShopScene {
    FE10_SHOP_SCENE_FIELDS(NativeShopStock, void, void);
} NativeShopScene;

#ifdef __cplusplus
extern "C++" {
template<typename Stock, typename Widget, typename Selection>
struct NativeShopSceneLayout {
    FE10_SHOP_SCENE_FIELDS(Stock, Widget, Selection);
};
}
extern "C" {
#endif

void fe10_native_ui_set_help(void *scene, const char *text);

#ifdef __cplusplus
}
#endif

#undef FE10_SHOP_SCENE_FIELDS

#endif
