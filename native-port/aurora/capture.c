/* Observation of the frames the game draws through Aurora. Nothing here changes what the game sees: the wrapped
 * GXCopyDisp goes on to Aurora unchanged, once the open primitive is closed (pipe.c).
 *
 * FE10_GFX_TRACE=1        a "GFX frame" line for each of the first 10 copies to the XFB, then every 60th:
 *                         GXBegin calls of the game since the previous copy, and the draws of the last frame
 *                         Aurora submitted (aurora_get_stats, one or two frames behind).
 * FE10_CAPTURE_DIR=<dir>  PNG of the EFB just before GXCopyDisp, as <dir>/frame-<copy>.png, for the copies listed
 *                         in FE10_CAPTURE_FRAMES (comma-separated, from 1) and every FE10_CAPTURE_EVERY copies.
 *                         Aurora reads the EFB back a few frames later; a capture asked while another is still on
 *                         its way waits for the next copy. The PNG holds the colour channels only: the alpha of
 *                         the EFB depends on its pixel format.
 * FE10_CAPTURE_SELFTEST=1 control of the capture path itself: before each capture, four 64x64 squares (red, green,
 *                         blue, white from the left, at y 16) are cleared into the EFB with GXClearSubrect. This
 *                         alters the captured frames, and only them. */
#include <stdbool.h>

#include <aurora/gfx.h>
#include <dolphin/gx.h>
#include <dolphin/gx/GXAurora.h>

#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static bool configured;
static bool trace;
static bool selftest;
static const char *capture_dir;
static uint32_t capture_every;
static uint32_t capture_list[32];
static uint32_t capture_list_count;

void fe10_gx_close_primitive(void);
uint32_t fe10_gx_begin_count(void);

static uint32_t copies;
static uint32_t begins_at_copy;

static AuroraReadbackStream stream;
static bool pending;
static uint32_t pending_copy;
static uint32_t pending_width;
static uint32_t pending_height;
static uint32_t pending_misses;
static bool capture_owed;

static void configure(void)
{
    configured = true;
    const char *trace_value = getenv("FE10_GFX_TRACE");
    trace = trace_value && *trace_value && strcmp(trace_value, "0") != 0;
    const char *dir = getenv("FE10_CAPTURE_DIR");
    capture_dir = dir && *dir ? dir : NULL;
    const char *selftest_value = getenv("FE10_CAPTURE_SELFTEST");
    selftest = selftest_value && *selftest_value && strcmp(selftest_value, "0") != 0;
    const char *every = getenv("FE10_CAPTURE_EVERY");
    capture_every = every ? (uint32_t)strtoul(every, NULL, 10) : 0;
    const char *list = getenv("FE10_CAPTURE_FRAMES");
    while (list && *list && capture_list_count < sizeof capture_list / sizeof capture_list[0]) {
        char *end = NULL;
        const unsigned long value = strtoul(list, &end, 10);
        if (end == list)
            break;
        capture_list[capture_list_count++] = (uint32_t)value;
        list = *end == ',' ? end + 1 : end;
    }
    if (capture_dir && !capture_every && !capture_list_count)
        capture_every = 60;
}

static bool capture_wanted(uint32_t copy)
{
    if (capture_every && copy % capture_every == 0)
        return true;
    for (uint32_t i = 0; i < capture_list_count; ++i)
        if (capture_list[i] == copy)
            return true;
    return false;
}

/* PNG with stored (uncompressed) deflate blocks: no compression library is needed. */
static uint32_t crc_table[256];

static uint32_t crc_update(uint32_t crc, const uint8_t *data, size_t size)
{
    if (!crc_table[1])
        for (uint32_t n = 0; n < 256; ++n) {
            uint32_t c = n;
            for (int k = 0; k < 8; ++k)
                c = c & 1 ? 0xEDB88320u ^ (c >> 1) : c >> 1;
            crc_table[n] = c;
        }
    for (size_t i = 0; i < size; ++i)
        crc = crc_table[(crc ^ data[i]) & 0xFF] ^ (crc >> 8);
    return crc;
}

static void put_be32(uint8_t *out, uint32_t value)
{
    out[0] = (uint8_t)(value >> 24);
    out[1] = (uint8_t)(value >> 16);
    out[2] = (uint8_t)(value >> 8);
    out[3] = (uint8_t)value;
}

static bool write_chunk(FILE *file, const char type[4], const uint8_t *data, uint32_t size)
{
    uint8_t header[8];
    put_be32(header, size);
    memcpy(header + 4, type, 4);
    uint32_t crc = crc_update(0xFFFFFFFFu, header + 4, 4);
    crc = crc_update(crc, data, size);
    uint8_t trailer[4];
    put_be32(trailer, crc ^ 0xFFFFFFFFu);
    return fwrite(header, 1, 8, file) == 8 && (size == 0 || fwrite(data, 1, size, file) == size)
        && fwrite(trailer, 1, 4, file) == 4;
}

static bool write_png_rgb(const char *path, const uint8_t *rgba, uint32_t width, uint32_t height)
{
    const size_t row = (size_t)width * 3 + 1;
    const size_t raw_size = row * height;
    const size_t max_block = 65535;
    const size_t blocks = raw_size ? (raw_size + max_block - 1) / max_block : 1;
    const size_t idat_size = 2 + raw_size + blocks * 5 + 4;
    if (idat_size > UINT32_MAX)
        return false;
    uint8_t *raw = malloc(raw_size);
    uint8_t *idat = malloc(idat_size);
    if (!raw || !idat) {
        free(raw);
        free(idat);
        return false;
    }
    for (uint32_t y = 0; y < height; ++y) {
        uint8_t *out = raw + row * y;
        const uint8_t *in = rgba + (size_t)width * 4 * y;
        *out++ = 0;
        for (uint32_t x = 0; x < width; ++x, in += 4, out += 3)
            memcpy(out, in, 3);
    }

    uint8_t *out = idat;
    *out++ = 0x78;
    *out++ = 0x01;
    uint32_t adler_a = 1, adler_b = 0;
    for (size_t offset = 0; offset < raw_size || offset == 0; offset += max_block) {
        const size_t size = raw_size - offset < max_block ? raw_size - offset : max_block;
        const bool last = offset + size >= raw_size;
        *out++ = last ? 1 : 0;
        *out++ = (uint8_t)size;
        *out++ = (uint8_t)(size >> 8);
        *out++ = (uint8_t)~size;
        *out++ = (uint8_t)(~size >> 8);
        memcpy(out, raw + offset, size);
        for (size_t i = 0; i < size; ++i) {
            adler_a = (adler_a + raw[offset + i]) % 65521u;
            adler_b = (adler_b + adler_a) % 65521u;
        }
        out += size;
        if (last)
            break;
    }
    put_be32(out, adler_b << 16 | adler_a);
    out += 4;

    uint8_t ihdr[13];
    put_be32(ihdr, width);
    put_be32(ihdr + 4, height);
    ihdr[8] = 8;  /* bits per channel */
    ihdr[9] = 2;  /* truecolour */
    ihdr[10] = 0; /* deflate */
    ihdr[11] = 0; /* adaptive filtering */
    ihdr[12] = 0; /* no interlace */

    static const uint8_t signature[8] = {0x89, 'P', 'N', 'G', '\r', '\n', 0x1A, '\n'};
    FILE *file = fopen(path, "wb");
    bool ok = file != NULL;
    ok = ok && fwrite(signature, 1, sizeof signature, file) == sizeof signature;
    ok = ok && write_chunk(file, "IHDR", ihdr, sizeof ihdr);
    ok = ok && write_chunk(file, "IDAT", idat, (uint32_t)(out - idat));
    ok = ok && write_chunk(file, "IEND", NULL, 0);
    if (file && fclose(file) != 0)
        ok = false;
    free(raw);
    free(idat);
    return ok;
}

static void collect_pending(void)
{
    if (!pending)
        return;
    const size_t size = (size_t)pending_width * pending_height * 4;
    uint8_t *pixels = malloc(size);
    if (!pixels)
        return;
    AuroraReadbackDest dest = {.key = pending_copy, .dest = pixels, .size = (u32)size};
    if (AuroraReadbackGet(stream, &dest, 1) && dest.found) {
        char path[1024];
        snprintf(path, sizeof path, "%s/frame-%05u.png", capture_dir, (unsigned)pending_copy);
        const bool written = write_png_rgb(path, pixels, pending_width, pending_height);
        printf("GFX capture copy %u: %ux%u, %s %s\n", (unsigned)pending_copy, (unsigned)pending_width,
               (unsigned)pending_height, written ? "written to" : "could not write", path);
        fflush(stdout);
        pending = false;
    } else if (++pending_misses == 120) {
        printf("GFX capture copy %u: no readback after 120 copies, dropped\n", (unsigned)pending_copy);
        fflush(stdout);
        pending = false;
    }
    free(pixels);
}

static void before_copy(void)
{
    if (!configured)
        configure();
    ++copies;
    const uint32_t begins = fe10_gx_begin_count();
    const uint32_t begins_since_copy = begins - begins_at_copy;
    begins_at_copy = begins;
    if (trace && (copies <= 10 || copies % 60 == 0)) {
        const AuroraStats *stats = aurora_get_stats();
        printf("GFX frame %u: %u GXBegin since the previous copy; Aurora last frame %u draws (%u merged), "
               "%u texture bytes uploaded\n",
               (unsigned)copies, (unsigned)begins_since_copy, stats ? (unsigned)stats->drawCallCount : 0u,
               stats ? (unsigned)stats->mergedDrawCallCount : 0u,
               stats ? (unsigned)stats->lastTextureUploadSize : 0u);
        fflush(stdout);
    }
    if (!capture_dir)
        return;
    collect_pending();
    if (capture_wanted(copies))
        capture_owed = true;
    if (!capture_owed || pending)
        return;
    capture_owed = false;
    if (!stream)
        stream = AuroraReadbackCreateStream();
    if (selftest) {
        static const GXColor colours[4] = {{255, 0, 0, 255}, {0, 255, 0, 255}, {0, 0, 255, 255},
                                           {255, 255, 255, 255}};
        for (u32 i = 0; i < 4; ++i)
            GXClearSubrect(GX_TRUE, GX_TRUE, GX_FALSE, colours[i], 0, 16 + i * 80, 16, 64, 64);
    }
    u32 width = 0, height = 0;
    if (AuroraReadbackCaptureColor(stream, copies, &width, &height)) {
        pending = true;
        pending_copy = copies;
        pending_width = width;
        pending_height = height;
        pending_misses = 0;
    } else {
        printf("GFX capture copy %u: Aurora refused the capture (no open frame or render pass)\n",
               (unsigned)copies);
        fflush(stdout);
    }
}

/* GXCopyDisp */
void fn_80304EE4(void *dest, GXBool clear)
{
    fe10_gx_close_primitive();
    before_copy();
    GXCopyDisp(dest, clear);
}
