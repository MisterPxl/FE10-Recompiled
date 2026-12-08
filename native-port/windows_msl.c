/* The Metrowerks C library the game links (MSL, in the RFEE01 DOL) on the host C runtime: the math
 * functions and the string functions the game calls by address.
 *
 * Math. Every function takes and returns double, as the originals do. The PowerPC keeps a float in a
 * floating-point register already widened to a double, so declarations that say f32 are corrected in
 * tools/native/overlays/native_math_overlay.py instead of being supported here. The host results are not bit-identical
 * to fdlibm's: an argument can give a result one unit in the last place away. The game stores most of
 * them as f32 or s16 (the 16384-entry sine table), where that rarely changes anything.
 *
 * Strings. Each body was read from the DOL's instructions (the word-at-a-time versions behave as the
 * byte loops do) and the functions are named after the C library calls they implement.
 *
 * Nothing here has been compared to the console.
 *
 * Addresses come from the splits of the decompilation (lib/ogws/src/MSL) and the DOL:
 *   802952C8 atan   80295534 cos    80295940 sin    80295A18 tan    80295A90 acos
 *   80295A94 asin   80295A9C fmod   80295AA4 pow    80295CF0 sqrt
 *   802910CC strncpy   80291110 strcat   8029113C strncat   80291188 strcmp   802912A4 strncmp
 *   80291314 strrchr   8029135C strcpy   80291480 strstr   8029191C strlen
 *   80291C44 case-insensitive compare   80291BD0 abort   80291CEC itoa
 *   80290EAC rand   80290B48 fprintf   80290C84 vsprintf   80290D04 snprintf   80290DDC sprintf
 *   8028C418 signed 64-bit divide   8028C634 signed 64-bit remainder   8028C764 64-bit integer to float
 *   8028C1A0 double to unsigned   8028DB44 and 8028DB54 abs   8028E6E0 memcmp
 */
#include <math.h>
#include <stdarg.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

double fn_80295940(double x) { return sin(x); }
double fn_80295534(double x) { return cos(x); }
double fn_80295A18(double x) { return tan(x); }
double fn_802952C8(double x) { return atan(x); }
double fn_80295A90(double x) { return acos(x); }
double fn_80295A94(double x) { return asin(x); }
double fn_80295A9C(double x, double y) { return fmod(x, y); }
double fn_80295AA4(double x, double y) { return pow(x, y); }
double fn_80295CF0(double x) { return sqrt(x); }

/* Two units are compiled as C++ without extern "C" and refer to the C++ mangled names. */
double fn_80295A18_cpp(double x) __asm__("_Z11fn_80295A18d");
double fn_80295A18_cpp(double x) { return tan(x); }
double fn_80295CF0_cpp(double x) __asm__("_Z11fn_80295CF0d");
double fn_80295CF0_cpp(double x) { return sqrt(x); }

/* ---- strings ---- */

char *fn_802910CC(char *destination, const char *source, int count)
{
    int i = 0;
    for (; i < count && source[i]; ++i)
        destination[i] = source[i];
    for (; i < count; ++i)
        destination[i] = 0;
    return destination;
}

char *fn_80291110(char *destination, const char *source)
{
    strcpy(destination + strlen(destination), source);
    return destination;
}

char *fn_8029113C(char *destination, const char *source, unsigned int count)
{
    char *end = destination + strlen(destination);
    for (; count && *source; --count)
        *end++ = *source++;
    *end = 0;
    return destination;
}

int fn_80291188(const char *a, const char *b)
{
    const unsigned char *x = (const unsigned char *)a, *y = (const unsigned char *)b;
    while (*x == *y && *x) {
        ++x;
        ++y;
    }
    return *x - *y;
}

int fn_802912A4(const char *a, const char *b, unsigned int count)
{
    const unsigned char *x = (const unsigned char *)a, *y = (const unsigned char *)b;
    for (; count; --count, ++x, ++y) {
        if (*x != *y)
            return *x - *y;
        if (!*x)
            return 0;
    }
    return 0;
}

char *fn_80291314(const char *text, int character)
{
    return strrchr(text, character);
}

char *fn_8029135C(char *destination, const char *source)
{
    return strcpy(destination, source);
}

char *fn_80291480(const char *text, const char *needle)
{
    return needle ? strstr(text, needle) : (char *)text;
}

unsigned int fn_8029191C(const char *text)
{
    return (unsigned int)strlen(text);
}

/* Compares with the C locale's lower-case table, which maps A to Z and leaves every other byte as it is.
 * A byte above 0x7F skips the table and compares as a signed char. */
static int fold_for_compare(unsigned char byte)
{
    if (byte >= 'A' && byte <= 'Z')
        return byte - 'A' + 'a';
    return (signed char)byte;
}

int fn_80291C44(const char *a, const char *b)
{
    for (;;) {
        const int x = fold_for_compare((unsigned char)*a++);
        const int y = fold_for_compare((unsigned char)*b++);
        if (x < y)
            return -1;
        if (x > y)
            return 1;
        if (x == 0)
            return 0;
    }
}

_Noreturn void fn_80291BD0(void)
{
    fflush(NULL);
    abort();
}

/* itoa (80291CEC branches directly to __msl_itoa at 8028E13C): signed value to base-radix string,
 * with uppercase A-Z digits and a leading '-' for any negative value regardless of radix. */
char *fn_80291CEC(int value, char *buffer, int radix)
{
    if (!buffer)
        return NULL;
    if (radix < 2 || radix > 36) {
        buffer[0] = '\0';
        return buffer;
    }

    int is_negative = 0;
    uint32_t magnitude = (uint32_t)value;
    if (value < 0) {
        magnitude = 0u - magnitude;
        is_negative = 1;
    }

    const uint32_t base = (uint32_t)radix;
    size_t length = 0;
    do {
        const uint32_t digit = magnitude % base;
        buffer[length++] = (char)(digit > 9u ? (digit + 'A' - 10u) : (digit + '0'));
        magnitude /= base;
    } while (magnitude != 0u);

    if (is_negative)
        buffer[length++] = '-';
    buffer[length] = '\0';

    for (size_t left = 0, right = length - 1; left < right; ++left, --right) {
        const char temp = buffer[left];
        buffer[left] = buffer[right];
        buffer[right] = temp;
    }
    return buffer;
}

/* MSL rand (80290EAC): 32-bit LCG with state random_next (804CAB90, initially 1); srand is dead-stripped. */
static uint32_t msl_random_next = 1u;

int fn_80290EAC(void)
{
    msl_random_next = msl_random_next * 1103515245u + 12345u;
    return (int)((msl_random_next >> 16) & 0x7FFFu);
}

/* Units compiled as C++ without extern "C" refer to the mangled names. */
int fn_80291188_cpp(const char *a, const char *b) __asm__("_Z11fn_80291188PKcS0_");
int fn_80291188_cpp(const char *a, const char *b) { return fn_80291188(a, b); }
int fn_80291188_ns(const char *a, const char *b) __asm__("_ZN14rd_fn_801BDF2011fn_80291188EPKcS1_");
int fn_80291188_ns(const char *a, const char *b) { return fn_80291188(a, b); }
char *fn_8029135C_cpp(char *destination, const char *source) __asm__("_Z11fn_8029135CPcPKc");
char *fn_8029135C_cpp(char *destination, const char *source) { return strcpy(destination, source); }
_Noreturn void fn_80291BD0_cpp(void) __asm__("_Z11fn_80291BD0v");
_Noreturn void fn_80291BD0_cpp(void) { fn_80291BD0(); }

/* ---- compiler runtime ---- */

/* __div2i and __mod2i. The console's routines do not trap on a zero divisor; the host does, so it gives 0. */
long long fn_8028C418(long long dividend, long long divisor)
{
    if (divisor == 0)
        return 0;
    if (divisor == -1)
        return (long long)(0ULL - (unsigned long long)dividend);
    return dividend / divisor;
}

long long fn_8028C634(long long dividend, long long divisor)
{
    if (divisor == 0 || divisor == -1)
        return 0;
    return dividend % divisor;
}

/* __cvt_sll_flt: the result is rounded to single precision and returned in a double register. */
double fn_8028C764(long long value)
{
    return (double)(float)value;
}

/* __cvt_fp2unsigned: saturates below 0 and above 2^32 - 1. */
unsigned int fn_8028C1A0(double value)
{
    if (value < 0.0)
        return 0;
    if (value >= 4294967296.0)
        return 0xFFFFFFFFu;
    if (value != value)
        return 0;
    return (unsigned int)value;
}

int fn_8028DB44(int value) { return value < 0 ? (int)(0U - (unsigned int)value) : value; }
int fn_8028DB54(int value) { return value < 0 ? (int)(0U - (unsigned int)value) : value; }

/* The game's compare returns -1, 0 or 1 by unsigned bytes. */
int fn_8028E6E0(const char *a, const char *b, int count)
{
    const unsigned char *x = (const unsigned char *)a, *y = (const unsigned char *)b;
    for (; count > 0; --count, ++x, ++y) {
        if (*x != *y)
            return *x > *y ? 1 : -1;
    }
    return 0;
}

/* Formatted output: sprintf 80290DDC, snprintf 80290D04, vsprintf 80290C84 and fprintf 80290B48, on
 * the host's vsnprintf and vfprintf. The game's formats use %s, %d, %x, %c and width flags, which both
 * libraries read alike. The result is the number of characters written without the terminator, as the
 * original returns. C++ callers reach the same code by their mangled names (the 32-bit count is "m"
 * there). Under TARGET_PC the game's callers of vsprintf pass the address of a host va_list (matching
 * PowerPC's array-decayed va_list). Console callers of fprintf pass entries of MSL's __files table
 * (four 0x50-byte FILE records: +0x00 stdin, +0x50 stdout, +0xA0 stderr). */
unsigned char __files[0x140];

static FILE *resolve_stream(void *file)
{
    if (!file)
        return NULL;
    if (file == (void *)(__files + 0x50))
        return stdout;
    if (file == (void *)(__files + 0xA0))
        return stderr;
    if ((const unsigned char *)file >= __files && (const unsigned char *)file < __files + sizeof __files)
        return NULL;
    return (FILE *)file;
}

static int vfprintf_msl(void *file, const char *format, va_list arguments)
{
    FILE *stream = resolve_stream(file);
    if (!stream || !format)
        return -1;
    int written = vfprintf(stream, format, arguments);
    if (stream == stderr)
        fflush(stream);
    return written;
}

int fn_80290B48(void *file, const char *format, ...)
{
    va_list arguments;
    va_start(arguments, format);
    int written = vfprintf_msl(file, format, arguments);
    va_end(arguments);
    return written;
}

int fn_80290B48_cpp(void *file, const char *format, ...) __asm__("_Z11fn_80290B48PvPKcz");
int fn_80290B48_cpp(void *file, const char *format, ...)
{
    va_list arguments;
    va_start(arguments, format);
    int written = vfprintf_msl(file, format, arguments);
    va_end(arguments);
    return written;
}

int fn_80290C84(char *buffer, const char *format, va_list *arguments)
{
    if (!format || !arguments)
        return -1;
    va_list copy;
    va_copy(copy, *arguments);
    int written = vsnprintf(buffer, buffer ? (size_t)0x7FFFFFFF : 0u, format, copy);
    va_end(copy);
    return written;
}

int fn_80290DDC(char *buffer, const char *format, ...)
{
    va_list arguments;
    va_start(arguments, format);
    int written = vsnprintf(buffer, 0x7FFFFFFF, format, arguments);
    va_end(arguments);
    return written;
}

int fn_80290D04(char *buffer, unsigned int count, const char *format, ...)
{
    va_list arguments;
    va_start(arguments, format);
    int written = vsnprintf(buffer, count, format, arguments);
    va_end(arguments);
    return written;
}

int fn_80290DDC_cpp(char *buffer, const char *format, ...) __asm__("_Z11fn_80290DDCPcPKcz");
int fn_80290DDC_cpp(char *buffer, const char *format, ...)
{
    va_list arguments;
    va_start(arguments, format);
    int written = vsnprintf(buffer, 0x7FFFFFFF, format, arguments);
    va_end(arguments);
    return written;
}

int fn_80290D04_cpp(char *buffer, unsigned int count, const char *format, ...) __asm__("_Z11fn_80290D04PcmPKcz");
int fn_80290D04_cpp(char *buffer, unsigned int count, const char *format, ...)
{
    va_list arguments;
    va_start(arguments, format);
    int written = vsnprintf(buffer, count, format, arguments);
    va_end(arguments);
    return written;
}
