#include "game/rL_80133EB4/map3d.h"

struct GCamera;

extern "C" {
extern char lbl_803694D4[];
extern u8 lbl_80386148[];
extern u8 lbl_803EC898[];
extern const f32 lbl_804CDEB4, lbl_804CDEC0, lbl_804CDEC4, lbl_804CDEC8, lbl_804CDECC;
long long OSGetTime(void);
char* strcpy(char*, const char*);
int fn_80290DDC(char*, const char*, ...);
char* fn_8017F37C(const char*, const char*, const char*);
u32 fn_8023F9F4(const char*);
void* fn_8023F1A4(const char*, int);
void* fn_80075D78(const char*);
void* fn_80076F54(const char*);
u8* fn_80077064(const char*);
void* fn_800791B0(u32);
void* fn_80081050(void*, void*);
void fn_8010DB48(void*);
void fn_80136164(MapModel*);
void fn_80136348(MapModel*);
void fn_8013677C(MapModel*);
void fn_801369BC(MapModel*);
int fn_8013608C(MapModel*);
void fn_801379F8(MapModel*, int);
void fn_801475F4(void);
void fn_8013A054(MapModel*);
void fn_8013AC48(MapModel*);
void fn_8013A8D8(MapModel*, void*);
void fn_8013AF10(MapModel*);
void fe10_native_set_map_camera(f32);
void fn_8000FA18(GCamera*, f32, f32);
void* fn_8001D3B4(const char*);
void* fn_801436DC(void*);
void* fn_80146A4C(void*);
void fn_8013A638(MapModel*);
}

static QTNode* build_map_quadtree(QTNode*& pool, u8 depth)
{
    QTNode* node = pool++;
    *node = {};
    node->split = depth;
    if (depth > 0) {
        for (auto& child : node->kid) {
            child = build_map_quadtree(pool, depth - 1);
        }
    }
    return node;
}

extern "C" int fn_80139A7C(MapModel* map, const char* name, int arg)
{
    const char* strings = lbl_803694D4;
    OSGetTime();
    fn_8013A054(map);
    map->x10 = fn_80081050(lbl_80386148, reinterpret_cast<void*>(4));
    strcpy(map->name, name);
    switch (map->xb1) {
    case 0:
    case 1:
    case 2:
    case 3: {
        const bool outdoor = map->xb1 == 0;
        const char* extension = strings + (outdoor ? 0x15B : 0x164);
        char path[64];
        fn_80290DDC(path, strings + 0x167, strings + (outdoor ? 0x155 : 0x15F), name);
        const char* resource = fn_8017F37C(path, extension, strings + 0x16D);
        constexpr u32 missing_archive = 0x40000;
        if (fn_8023F9F4(resource) == missing_archive) {
            resource = fn_8017F37C(path, extension, strings + 0x172);
        }
        if (fn_8023F9F4(resource) == missing_archive) return 0;
        map->archive = fn_8023F1A4(resource, arg);
        map->x04 = fn_80075D78(fn_8017F37C(path, strings + 0x177, nullptr));
        map->scale = outdoor ? lbl_804CDEC0 : lbl_804CDEC4;
        if (outdoor) fn_8010DB48(map->name);
        fn_80136164(map);
        if (outdoor) {
            *reinterpret_cast<f32*>(lbl_803EC898 + 0x1D424) = map->xc4;
            *reinterpret_cast<f32*>(lbl_803EC898 + 0x1D428) = map->xc8;
        }
        fn_80136348(map);
        if (outdoor) {
            fn_801369BC(map);
            fn_8013677C(map);
        } else {
            fn_8013677C(map);
            fn_801369BC(map);
        }
        char entry_path[64];
        fn_80290DDC(entry_path, strings + 0x99, map->name);
        if (fn_80076F54(entry_path)) {
            if (!fe10_native_load_map_groups(map, fn_80077064(entry_path), path)) return 0;
        }
        fn_8013608C(map);
        if (outdoor) {
            fn_801379F8(map, 1);
            fn_801475F4();
        }
        break;
    }
    case 4:
        map->archive = nullptr;
        map->x04 = nullptr;
        map->group = nullptr;
        map->mesh = nullptr;
        map->nGroup = 0;
        map->nMesh = 0;
        map->scale = lbl_804CDEC4;
        break;
    }
    fn_8013AC48(map);
    fn_8013A8D8(map, nullptr);
    constexpr u32 map_quadtree_nodes = 1 + 4 + 16 + 64;
    QTNode* pool = static_cast<QTNode*>(fn_800791B0(map_quadtree_nodes * sizeof(QTNode)));
    if (!pool) return 0;
    map->quad = build_map_quadtree(pool, 3);
    fn_8013AF10(map);
    fe10_native_set_map_camera(lbl_804CDEB4);
    fn_8000FA18(nullptr, lbl_804CDEC8, lbl_804CDECC);
    fn_8023F1A4(strings + 0x17F, 0);
    map->x7c = fn_8001D3B4(strings + 0x18F);
    map->x14 = fn_801436DC(map->x10);
    map->x18 = fn_80146A4C(map->x10);
    fn_8013A638(map);
    map->flags |= 0x40000000;
    OSGetTime();
    return 1;
}
