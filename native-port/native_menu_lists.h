#ifndef FE10_NATIVE_MENU_LISTS_H
#define FE10_NATIVE_MENU_LISTS_H

#include "game/rI_801DD7D4/types.h"
#include "game/rI_801DD7D4/rlist.h"
#include "native_widget_layout.h"

extern "C++" {
struct NativeMenuTitle {
    WF w;
    void* value;
};

template<unsigned Columns>
struct NativeMenuLists {
    WF w;
    RList children;
    WF* scrollbar;
    u8 active, cursorVisible, highlightVisible;
    f32 depth;
    s16 top[Columns], cursor[Columns];
    s16 previous, cursorX, cursorY, rows;
    f32 scroll;
    s16 rowX, rowY;
    RList lists[Columns];
    s16 clip[4];
    f32 value;
    NativeMenuTitle* title;
    u8 (*filter)(void*, void*);
    void* filterArg;
};

typedef NativeMenuLists<8> NativeMenu8;
typedef NativeMenuLists<3> NativeMenu3;
typedef NativeMenuLists<6> NativeMenu6;

template<unsigned WiiOffset> struct NativeMenuType;
template<> struct NativeMenuType<0x88> { typedef NativeMenu8 Type; };
template<> struct NativeMenuType<0x74> { typedef NativeMenu3 Type; };
template<> struct NativeMenuType<0x80> { typedef NativeMenu6 Type; };

template<unsigned WiiOffset>
static inline RList& fe10_menu_list(void* window, unsigned index) {
    typedef typename NativeMenuType<WiiOffset>::Type Menu;
    return static_cast<Menu*>(window)->lists[index];
}

template<>
inline RList& fe10_menu_list<0x98>(void* window, unsigned index) {
    return *reinterpret_cast<RList*>(static_cast<u8*>(window) + 0x98 + index * 12);
}

template<unsigned WiiOffset>
static inline u8* fe10_menu_fields(void* window) {
    typedef typename NativeMenuType<WiiOffset>::Type Menu;
    return static_cast<u8*>(window) + __builtin_offsetof(Menu, top) - 0x58;
}

template<>
inline u8* fe10_menu_fields<0x98>(void* window) {
    return static_cast<u8*>(window);
}

template<unsigned WiiOffset>
static inline unsigned fe10_menu_size(void* window, unsigned index) {
    return fe10_menu_list<WiiOffset>(window, index).size;
}

template<>
inline unsigned fe10_menu_size<0x98>(void* window, unsigned index) {
    return *reinterpret_cast<u32*>(static_cast<u8*>(window) + 0x98 + index * 12);
}

template<unsigned WiiOffset>
static inline LNode* fe10_menu_first(void* window, unsigned index) {
    return fe10_menu_list<WiiOffset>(window, index).next;
}

template<>
inline LNode* fe10_menu_first<0x98>(void* window, unsigned index) {
    return *reinterpret_cast<LNode**>(static_cast<u8*>(window) + 0x98 + index * 12 + 8);
}

template<unsigned WiiOffset>
static inline void* fe10_menu_scrollbar(void* window) {
    typedef typename NativeMenuType<WiiOffset>::Type Menu;
    return static_cast<Menu*>(window)->scrollbar;
}

template<>
inline void* fe10_menu_scrollbar<0x98>(void* window) {
    return *reinterpret_cast<void**>(static_cast<u8*>(window) + 0x4c);
}

template<unsigned WiiOffset>
static inline s16* fe10_menu_clip(void* window, unsigned) {
    typedef typename NativeMenuType<WiiOffset>::Type Menu;
    return static_cast<Menu*>(window)->clip;
}

template<>
inline s16* fe10_menu_clip<0x98>(void* window, unsigned clipOffset) {
    return reinterpret_cast<s16*>(static_cast<u8*>(window) + clipOffset);
}

template<unsigned Columns, void* (*Destroy)(RList*, int)>
static inline void fe10_destroy_menu_lists(NativeMenuLists<Columns>& menu) {
    for (unsigned index = Columns; index != 0; --index) {
        Destroy(&menu.lists[index - 1], -1);
    }
}
}

#endif
