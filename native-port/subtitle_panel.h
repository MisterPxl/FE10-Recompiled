#ifndef FE10_NATIVE_SUBTITLE_PANEL_H
#define FE10_NATIVE_SUBTITLE_PANEL_H

#include "pointer_slots.h"

typedef union SubtitleString {
    struct {
        unsigned char length;
        char text[11];
    } small;
    struct {
        unsigned char tag;
        unsigned char reserved[3];
        unsigned int length;
        unsigned int offset;
    } heap;
} SubtitleString;

typedef struct SubtitleColor {
    unsigned char r, g, b, a;
} SubtitleColor;

typedef struct SubtitlePanel {
    unsigned char kind, x1, x2, x3;
    short h;
    unsigned char pad[2];
    float r, g, b;
    SubtitleColor col;
    SubtitleString s0, s1;
} SubtitlePanel;

typedef char SubtitlePanelSize[sizeof(SubtitlePanel) == 0x30 ? 1 : -1];

static inline void *fe10_subtitle_heap(const SubtitleString *string)
{
    if (string->heap.tag & 0x80)
        return fe10_native_ptr32_load(&string->heap.offset);
    return 0;
}

static inline const char *fe10_subtitle_text(const SubtitleString *string)
{
    if (string->heap.tag & 0x80)
        return string->heap.length ? (const char *)fe10_subtitle_heap(string) : 0;
    return string->small.length ? string->small.text : 0;
}

#endif
