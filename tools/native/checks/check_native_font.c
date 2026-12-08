/* Windows probe for the system font stand-in of native-port/windows_font.c. */
#include <stdio.h>
#include <string.h>

unsigned short fn_8031C044(void);
unsigned int fn_8031C418(void *header, void *buffer);
void fe10_font_to_native(void *header);
const char *fn_8031C7F8(const char *string, void *image, int position, int stride, int *width);

enum { CELL = 24, TILE_ROW = 3 * 32, BYTES = 3 * TILE_ROW };
typedef struct { unsigned char pixels[BYTES]; unsigned char guard[64]; } Glyph;

static int failures;

static int texel(const unsigned char *image, int x, int y)
{
    const unsigned char byte = image[(y / 8) * TILE_ROW + (x / 8) * 32 + (y % 8) * 4 + (x % 8) / 2];
    return x % 2 ? byte & 15 : byte >> 4;
}

static void check(const char *name, int ok)
{
    printf("%s %s\n", ok ? "PASS" : "FAIL", name);
    failures += !ok;
}

static int rows_with_ink(const unsigned char *image, int from, int to)
{
    int n = 0;
    for (int y = from; y < to; ++y)
        for (int x = 0; x < CELL; ++x)
            if (texel(image, x, y)) { ++n; break; }
    return n;
}

static void draw(Glyph *glyph, const char *text, int *width)
{
    memset(glyph, 0, sizeof *glyph);
    memset(glyph->guard, 0xA5, sizeof glyph->guard);
    const char *rest = fn_8031C7F8(text, glyph->pixels, 0, 6, width);
    if (rest != text + 1) { puts("FAIL: the rest of the string"); ++failures; }
}

static int ink(const Glyph *glyph)
{
    int sum = 0;
    for (int y = 0; y < CELL; ++y)
        for (int x = 0; x < CELL; ++x) sum += texel(glyph->pixels, x, y);
    return sum;
}

static int guard_intact(const Glyph *glyph)
{
    for (int i = 0; i < 64; ++i)
        if (glyph->guard[i] != 0xA5) return 0;
    return 1;
}

static void show(const char *name, const Glyph *glyph, int width)
{
    printf("-- %s (width %d)\n", name, width);
    for (int y = 0; y < CELL; ++y) {
        char row[CELL + 1];
        for (int x = 0; x < CELL; ++x) row[x] = " .:-=+*#%@@@@@@@"[texel(glyph->pixels, x, y)];
        row[CELL] = 0;
        printf("   |%s|\n", row);
    }
}

int main(void)
{
    check("the encoding of the US game is ANSI", fn_8031C044() == 0);
    check("OSLoadFont reports a size", fn_8031C418(0, 0) != 0);

    Glyph a, g, w, space, e_acute, euro, high;
    int wa, wg, ww, ws, we, weuro, whigh;
    draw(&a, "A", &wa);
    draw(&g, "g", &wg);
    draw(&w, "W", &ww);
    draw(&space, " ", &ws);
    draw(&e_acute, "\xE9", &we);
    draw(&euro, "\x80", &weuro);
    draw(&high, "\x81", &whigh);
    show("A", &a, wa);
    show("g", &g, wg);
    show("W", &w, ww);
    show("e acute (0xE9)", &e_acute, we);

    check("A draws ink", ink(&a) > 50);
    check("A has ink in its upper rows and none below the baseline", rows_with_ink(a.pixels, 2, 8) > 0 && rows_with_ink(a.pixels, 21, 24) == 0);
    check("g descends below the baseline", rows_with_ink(g.pixels, 19, 24) > 0);
    check("a space has no ink and some width", ink(&space) == 0 && ws > 0 && ws < wa);
    check("an accented letter draws ink", rows_with_ink(e_acute.pixels, 0, 24) > 0);
    check("the euro sign of code 0x80 is drawn", ink(&euro) > 0 && weuro > 0);
    check("an unassigned code draws something in bounds or nothing", whigh > 0 && guard_intact(&high));
    check("widths stay inside the cell", wa >= 1 && wa <= 24 && ww >= wa && ww <= 24 && wg <= 24);
    check("no write beyond the glyph", guard_intact(&a) && guard_intact(&g) && guard_intact(&w) && guard_intact(&e_acute));

    /* A second character at an offset shares the texture, as the game's two-glyph cells would. */
    Glyph pair;
    memset(&pair, 0, sizeof pair);
    int first, second;
    fn_8031C7F8("i", pair.pixels, 0, 6, &first);
    fn_8031C7F8("l", pair.pixels, 12, 6, &second);
    int left = 0, right = 0;
    for (int y = 0; y < CELL; ++y) {
        for (int x = 0; x < 12; ++x) left += texel(pair.pixels, x, y);
        for (int x = 12; x < 24; ++x) right += texel(pair.pixels, x, y);
    }
    check("a character at position 12 lands in the right half", left > 0 && right > 0);

    /* The game's own font files: a big-endian header and 16-byte records, converted once at load. */
    static unsigned char file[0x50 + 64];
    memset(file, 0, sizeof file);
    file[0x08] = 0x00; file[0x09] = 0x14;                                       /* v08 = 0x14 */
    file[0x0A] = 0x00; file[0x0B] = 0x05;                                       /* v0A = 5 */
    file[0x14] = 0x00; file[0x15] = 0x00; file[0x16] = 0x80; file[0x17] = 0x00; /* cell size 0x8000 */
    file[0x1E] = 0x01; file[0x1F] = 0x00;                                       /* texture width 256 */
    file[0x22] = 0x00; file[0x23] = 0x30;                                       /* glyph table at 0x30 */
    file[0x24] = 0x00; file[0x25] = 0x00; file[0x26] = 0x00; file[0x27] = 0x50; /* pixels at 0x50 */
    file[0x30] = 0x00; file[0x31] = 0x41; file[0x32] = 0x00; file[0x33] = 0x02; /* code 0x41, page 2 */
    file[0x34] = 0x01; file[0x35] = 0x02; file[0x36] = 0x03; file[0x37] = 0x04; /* u = 0x102, v = 0x304 */
    file[0x38] = 7; file[0x39] = 8; file[0x3A] = 0xFE; file[0x3B] = 3; file[0x3C] = 9; /* bytes stay */
    file[0x40] = 0x00; file[0x41] = 0x42;                                       /* second record: code 0x42 */
    file[0x50] = 0xAB; file[0x51] = 0xCD;                                       /* pixel bytes stay */
    fe10_font_to_native(file);
    const unsigned short *words = (const unsigned short *)file;
    const unsigned *dwords = (const unsigned *)file;
    check("the font header words are converted",
          words[4] == 0x14 && words[5] == 5 && words[0x0F] == 256 && words[0x11] == 0x30);
    check("the font cell size and pixel offset are converted", dwords[5] == 0x8000 && dwords[9] == 0x50);
    check("the font records are converted",
          words[0x18] == 0x41 && words[0x19] == 2 && words[0x1A] == 0x102 && words[0x1B] == 0x304 &&
          words[0x20] == 0x42);
    check("the bytes of a record and the pixels stay as they are",
          file[0x38] == 7 && file[0x39] == 8 && file[0x3A] == 0xFE && file[0x3B] == 3 && file[0x3C] == 9 &&
          file[0x50] == 0xAB && file[0x51] == 0xCD);
    file[0x10] = 0x77; file[0x11] = 0x66;                                       /* the game writes v10 and v12 */
    fe10_font_to_native(file);
    check("a buffer already converted is not converted twice",
          words[4] == 0x14 && words[0x11] == 0x30 && dwords[9] == 0x50 && words[0x18] == 0x41);

    printf("%s\n", failures ? "FAILED" : "ALL PASSED");
    return failures != 0;
}
