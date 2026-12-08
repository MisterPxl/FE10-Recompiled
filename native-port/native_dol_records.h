#ifndef FE10_NATIVE_DOL_RECORDS_H
#define FE10_NATIVE_DOL_RECORDS_H

struct Fe10ConfigEntry {
    unsigned char k, a, b;
    unsigned char flags[5];
    const char* name;
    const char* description;
};

struct Fe10SoundMenuEntry {
    const char* sound;
    const char* message;
    unsigned char tile;
};

struct Fe10MenuDefinitionData {
    void* items;
    void* vtable;
    short x8, xa, xc, xe, x10, x12, x14, x16;
    float x18;
    short x1c, x1e;
};

_Static_assert(sizeof(Fe10ConfigEntry) == 24, "configuration entry stride");
_Static_assert(__builtin_offsetof(Fe10ConfigEntry, name) == 8, "configuration name offset");
_Static_assert(__builtin_offsetof(Fe10ConfigEntry, description) == 16, "configuration description offset");
_Static_assert(sizeof(Fe10SoundMenuEntry) == 24, "sound menu entry stride");
_Static_assert(__builtin_offsetof(Fe10SoundMenuEntry, message) == 8, "sound menu message offset");
_Static_assert(__builtin_offsetof(Fe10SoundMenuEntry, tile) == 16, "sound menu tile offset");
_Static_assert(sizeof(Fe10MenuDefinitionData) == 40, "menu definition size");
_Static_assert(__builtin_offsetof(Fe10MenuDefinitionData, x8) == 16, "menu definition scalar offset");

extern "C" {
extern Fe10ConfigEntry lbl_803881E8[];
extern Fe10SoundMenuEntry lbl_80389010[];
}

#endif
