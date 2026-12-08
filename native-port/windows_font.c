/* The console's system font on Windows.
 *
 * The game builds its glyph cache from the font that the Wii keeps in the IPL ROM (OSLoadFont reads it
 * through __OSReadROM). That font is neither on the game disc nor in this repository, so glyphs are drawn
 * from an open font instead: Roboto Medium (Apache License 2.0, native-port/fonts/), rasterized with
 * stb_truetype (public domain). The look differs from the console; the formats do not.
 *
 * OSGetFontTexel draws one character into a texture in the format of the original: GX_TF_I4, in tiles of
 * 8 by 8 texels of 4 bits (32 bytes). The game gives a 24 by 24 cell (`stride` is its width in units of four
 * texels) and the width of the character, which the game uses as the advance of its text.
 *
 * The font file is read once, from FE10_FONT_FILE or else from fonts/Roboto-Medium.ttf next to the
 * executable. A game without it cannot draw text, so a missing font ends the process with a message.
 */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>

#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define STB_TRUETYPE_IMPLEMENTATION
#define STBTT_STATIC
#pragma clang diagnostic push
#pragma clang diagnostic ignored "-Wunused-function"
#include "third_party/stb_truetype.h"
#pragma clang diagnostic pop

_Noreturn void OSPanic(const char *file, int line, const char *format, ...);

enum {
    FONT_ENCODE_ANSI = 0,
    CELL = 24,
    /* The line (ascent plus descent) fills the cell with a texel of margin above and below. */
    LINE_HEIGHT = CELL - 2,
    SIZE_ANSI = 288 + 131072,
};

static stbtt_fontinfo font;
static unsigned char *font_data;
static float font_scale;
static int baseline;

/* Windows-1252 characters from 0x80 to 0x9F; zero where the code is unassigned. */
static const unsigned short cp1252_high[32] = {
    0x20AC, 0, 0x201A, 0x0192, 0x201E, 0x2026, 0x2020, 0x2021, 0x02C6, 0x2030, 0x0160, 0x2039, 0x0152, 0, 0x017D, 0,
    0, 0x2018, 0x2019, 0x201C, 0x201D, 0x2022, 0x2013, 0x2014, 0x02DC, 0x2122, 0x0161, 0x203A, 0x0153, 0, 0x017E, 0x0178,
};

/* ANSI on the Wii is Windows-1252, and the US game uses it. */
static int to_unicode(unsigned char c)
{
    if (c >= 0x80 && c < 0xA0) return cp1252_high[c - 0x80];
    return c;
}

/* The font has the encoding the console of the game has: RFEE01 is NTSC-U, where the SDK answers ANSI. */
unsigned short fn_8031C044(void)
{
    return FONT_ENCODE_ANSI;
}

static unsigned char *read_file(const char *path, long *size)
{
    FILE *file = fopen(path, "rb");
    if (!file) return NULL;
    unsigned char *data = NULL;
    if (fseek(file, 0, SEEK_END) == 0 && (*size = ftell(file)) > 0 && fseek(file, 0, SEEK_SET) == 0) {
        data = malloc((size_t)*size);
        if (data && fread(data, 1, (size_t)*size, file) != (size_t)*size) {
            free(data);
            data = NULL;
        }
    }
    fclose(file);
    return data;
}

static void load_font(void)
{
    if (font_data) return;
    char fallback[MAX_PATH + 32];
    const char *path = getenv("FE10_FONT_FILE");
    if (!path) {
        DWORD length = GetModuleFileNameA(NULL, fallback, MAX_PATH);
        while (length && fallback[length - 1] != '\\' && fallback[length - 1] != '/') --length;
        snprintf(fallback + length, sizeof fallback - length, "fonts/Roboto-Medium.ttf");
        path = fallback;
    }
    long size = 0;
    font_data = read_file(path, &size);
    if (!font_data)
        OSPanic(__FILE__, __LINE__, "system font not found: %s (set FE10_FONT_FILE or place it next to the executable)", path);
    if (!stbtt_InitFont(&font, font_data, stbtt_GetFontOffsetForIndex(font_data, 0)))
        OSPanic(__FILE__, __LINE__, "system font is not a TrueType font: %s", path);
    int ascent, descent, gap;
    stbtt_GetFontVMetrics(&font, &ascent, &descent, &gap);
    font_scale = stbtt_ScaleForPixelHeight(&font, LINE_HEIGHT);
    baseline = 1 + (int)(ascent * font_scale + 0.5f);
}

/* OSLoadFont(font, buffer): the console reads and decompresses its ROM font into the buffers. The
 * buffers stay unused; the open font replaces their contents. The result is the size of the ANSI font. */
unsigned int fn_8031C418(void *header, void *buffer)
{
    (void)header; (void)buffer;
    load_font();
    return SIZE_ANSI;
}

/* OSGetFontTexel(string, image, position, stride, &width): draws the first character of the string into
 * the I4 image at the horizontal position, in texels, and returns the rest of the string. */
const char *fn_8031C7F8(const char *string, void *image, int position, int stride, int *width)
{
    load_font();
    const unsigned char c = (unsigned char)*string;
    const int glyph = stbtt_FindGlyphIndex(&font, to_unicode(c));
    int advance, bearing;
    stbtt_GetGlyphHMetrics(&font, glyph, &advance, &bearing);
    int cell_width = (int)(advance * font_scale + 0.5f);
    if (cell_width < 1) cell_width = 1;
    if (cell_width > CELL) cell_width = CELL;

    int x0, y0, x1, y1;
    stbtt_GetGlyphBitmapBox(&font, glyph, font_scale, font_scale, &x0, &y0, &x1, &y1);
    const int w = x1 - x0, h = y1 - y0;
    if (w > 0 && h > 0) {
        unsigned char *coverage = calloc((size_t)w * (size_t)h, 1);
        if (!coverage) OSPanic(__FILE__, __LINE__, "out of memory");
        stbtt_MakeGlyphBitmap(&font, coverage, w, h, w, font_scale, font_scale, glyph);
        unsigned char *texels = image;
        const int tile_row_bytes = (stride * 4 / 8) * 32;
        for (int row = 0; row < h; ++row) {
            const int i = baseline + y0 + row;
            if (i < 0 || i >= CELL) continue;
            for (int column = 0; column < w; ++column) {
                const int j = x0 + column;
                if (j < 0 || j >= CELL || position + j < 0 || position + j >= stride * 4) continue;
                const int nibble = (coverage[row * w + column] * 15 + 127) / 255;
                const int x = position + j;
                unsigned char *byte = texels + (i / 8) * tile_row_bytes + (x / 8) * 32 + (i % 8) * 4 + (x % 8) / 2;
                *byte |= (unsigned char)(x % 2 ? nibble : nibble << 4);
            }
        }
        free(coverage);
    }
    if (width) *width = cell_width;
    return string + 1;
}

/* The game's own font files (Fonts/system.cms and the others) are tables the console reads big-endian in
 * place: a header, then 16-byte glyph records, then the texture pages. The game reads their fields with
 * plain loads, so the host converts the header and the records once, as the file is loaded. The pixel
 * pages are bytes (4-bit texels) and stay as they are.
 *
 * Layout, from the reads of the game's font code and from the first bytes of Fonts/system.cms:
 *   header  0x08.. 16-bit words up to 0x13, the 32-bit cell size at 0x14, 16-bit words from 0x18 to 0x23
 *           (the glyph table offset is the word at 0x22), the 32-bit pixel offset at 0x24, 16-bit words after
 *   record  four 16-bit words (code, page, u, v), then bytes (width, height, left, top, advance).
 * Fields of the header the game does not read stay unverified; the converter swaps them as 16-bit words.
 * The bytes at 0x00 to 0x07 are not read by the game and are left alone.
 *
 * A file entry keeps its buffer while it is loaded, and the game builds a Font from it each time it asks
 * for the file, so the same buffer comes back already converted. The header bytes the game itself writes
 * (0x10 to 0x13) are left out of the comparison with the copy kept after the conversion. */
#define FONT_HEADER_BYTES 0x30
#define FONT_RECORD_BYTES 16
#define FONT_REMEMBERED 16

static struct {
    const unsigned char *buffer;
    unsigned char header[FONT_HEADER_BYTES];
} font_converted[FONT_REMEMBERED];
static int font_next;

static void swap16_at(unsigned char *p)
{
    const unsigned char t = p[0];
    p[0] = p[1];
    p[1] = t;
}

static void swap32_at(unsigned char *p)
{
    unsigned char t = p[0];
    p[0] = p[3];
    p[3] = t;
    t = p[1];
    p[1] = p[2];
    p[2] = t;
}

static int font_header_matches(const unsigned char *a, const unsigned char *b)
{
    return memcmp(a, b, 0x10) == 0 && memcmp(a + 0x14, b + 0x14, FONT_HEADER_BYTES - 0x14) == 0;
}

void fe10_font_to_native(void *header)
{
    unsigned char *file = header;
    if (!file) return;
    for (int i = 0; i < FONT_REMEMBERED; ++i)
        if (font_converted[i].buffer == file && font_header_matches(font_converted[i].header, file)) return;

    for (int offset = 0x08; offset < FONT_HEADER_BYTES; offset += 2) {
        if (offset == 0x14 || offset == 0x24) {
            swap32_at(file + offset);
            offset += 2;
        } else {
            swap16_at(file + offset);
        }
    }
    unsigned glyphs = (unsigned)file[0x22] << 0 | (unsigned)file[0x23] << 8;
    unsigned pixels = (unsigned)file[0x24] | (unsigned)file[0x25] << 8 | (unsigned)file[0x26] << 16 |
                      (unsigned)file[0x27] << 24;
    if (glyphs < FONT_HEADER_BYTES || pixels < glyphs || (pixels - glyphs) % FONT_RECORD_BYTES)
        OSPanic(__FILE__, __LINE__, "font file with an unexpected glyph table (offset 0x%x, pixels 0x%x)", glyphs,
                pixels);
    for (unsigned offset = glyphs; offset < pixels; offset += FONT_RECORD_BYTES)
        for (int word = 0; word < 8; word += 2)
            swap16_at(file + offset + word);

    font_converted[font_next].buffer = file;
    memcpy(font_converted[font_next].header, file, FONT_HEADER_BYTES);
    font_next = (font_next + 1) % FONT_REMEMBERED;
}
