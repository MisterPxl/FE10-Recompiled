#ifndef FE10_NATIVE_SHOP_PURCHASE_WINDOW_H
#define FE10_NATIVE_SHOP_PURCHASE_WINDOW_H

#include "native_widget_layout.h"

struct ShopPurchaseTint {
    u8 r, g, b, a;
};

struct ShopPurchaseEffect {
    void* vt;
    int a4, a8;
    u8 ac, ad, pe[6];
    s16 a14;
    u8 p16[2];
    f32 a18, a1c;
    ShopPurchaseTint c;
    f32 a24;
};

struct ShopPurchaseWindow {
    WF w;
    int a40;
    void* item;
    s16 a48, a4a;
    u8 a4c;
    u8 p4d[3];
    ShopPurchaseEffect m1, m2;
};

#endif
