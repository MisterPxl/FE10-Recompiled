/* Windows probe for native-port/windows_msl.c: the string functions the game calls by address behave
 * as the C library, including the corner cases read from the DOL (strncpy padding, strncat's
 * terminator, strrchr of NUL, strstr of an empty needle, the case-insensitive compare, itoa), the LCG
 * rand matches MSL's sequence, formatted output covers vsprintf and fprintf (host FILE* and console
 * __files slots), and the math functions agree with the host on the values the game builds tables from. */
#include <fcntl.h>
#include <io.h>
#include <limits.h>
#include <math.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

extern unsigned char __files[0x140];

char *fn_802910CC(char *, const char *, int);
char *fn_80291110(char *, const char *);
char *fn_8029113C(char *, const char *, unsigned int);
int fn_80291188(const char *, const char *);
int fn_802912A4(const char *, const char *, unsigned int);
char *fn_80291314(const char *, int);
char *fn_8029135C(char *, const char *);
char *fn_80291480(const char *, const char *);
unsigned int fn_8029191C(const char *);
int fn_80291C44(const char *, const char *);
char *fn_80291CEC(int, char *, int);
int fn_80290EAC(void);
int fn_80290C84(char *, const char *, va_list *);
int fn_80290B48(void *, const char *, ...);
int fn_80290B48_cpp(void *, const char *, ...) __asm__("_Z11fn_80290B48PvPKcz");
double fn_80295940(double);
double fn_80295534(double);
double fn_80295CF0(double);
double fn_80295AA4(double, double);
long long fn_8028C418(long long, long long);
long long fn_8028C634(long long, long long);
double fn_8028C764(long long);
unsigned int fn_8028C1A0(double);
int fn_8028DB44(int);
int fn_8028E6E0(const char *, const char *, int);

static void require(int condition, const char *description)
{
    if (!condition) {
        fprintf(stderr, "FAIL: %s\n", description);
        exit(1);
    }
}

static int call_vsprintf(char *buffer, const char *format, ...)
{
    va_list arguments;
    va_start(arguments, format);
    int written = fn_80290C84(buffer, format, &arguments);
    va_end(arguments);
    return written;
}

static void check_console_fprintf(FILE *host_stream, void *console_file, int use_cpp_alias,
                                  const char *expected, const char *description)
{
    int fds[2];
    require(_pipe(fds, 512, _O_BINARY) == 0, description);
    fflush(host_stream);
    const int host_fd = _fileno(host_stream);
    const int saved_fd = _dup(host_fd);
    require(saved_fd >= 0, description);
    require(_dup2(fds[1], host_fd) == 0, description);
    _close(fds[1]);

    const int written = use_cpp_alias
        ? fn_80290B48_cpp(console_file, "%s", expected)
        : fn_80290B48(console_file, "%s", expected);
    fflush(host_stream);

    require(_dup2(saved_fd, host_fd) == 0, description);
    _close(saved_fd);

    char captured[64];
    const int got = _read(fds[0], captured, (unsigned int)(sizeof captured - 1));
    _close(fds[0]);
    require(written == (int)strlen(expected), description);
    require(got == written, description);
    captured[got] = '\0';
    require(!strcmp(captured, expected), description);
}

int main(void)
{
    char buffer[32];

    memset(buffer, 'x', sizeof buffer);
    require(fn_802910CC(buffer, "ab", 5) == buffer && !memcmp(buffer, "ab\0\0\0x", 6), "strncpy pads with NULs");
    memset(buffer, 'x', sizeof buffer);
    fn_802910CC(buffer, "abcdef", 3);
    require(!memcmp(buffer, "abcx", 4), "strncpy of a longer source has no terminator");

    strcpy(buffer, "foo");
    require(fn_80291110(buffer, "bar") == buffer && !strcmp(buffer, "foobar"), "strcat");
    strcpy(buffer, "foo");
    fn_8029113C(buffer, "barbaz", 3);
    require(!strcmp(buffer, "foobar"), "strncat copies at most n and terminates");
    fn_8029113C(buffer, "!", 10);
    require(!strcmp(buffer, "foobar!"), "strncat stops at the source's end");

    require(fn_80291188("abc", "abc") == 0 && fn_80291188("abc", "abd") < 0 && fn_80291188("abd", "abc") > 0
            && fn_80291188("ab", "abc") < 0 && fn_80291188("\xff", "a") > 0, "strcmp orders unsigned bytes");
    require(fn_802912A4("abcX", "abcY", 3) == 0 && fn_802912A4("abcX", "abcY", 4) < 0
            && fn_802912A4("ab", "ab", 9) == 0 && fn_802912A4("a", "b", 0) == 0, "strncmp");

    const char *path = "dir/sub/file.bin";
    require(fn_80291314(path, '/') == path + 7 && fn_80291314(path, '.') == path + 12
            && fn_80291314(path, 'z') == NULL && fn_80291314(path, 0) == path + strlen(path), "strrchr");
    require(fn_8029135C(buffer, "copy") == buffer && !strcmp(buffer, "copy"), "strcpy");
    require(fn_80291480("hello world", "o w") == strstr("hello world", "o w") && fn_80291480("abc", "") != NULL
            && fn_80291480("abc", "d") == NULL, "strstr");
    require(fn_8029191C("") == 0 && fn_8029191C("seven!!") == 7, "strlen");

    require(fn_80291C44("Hello", "hELLO") == 0 && fn_80291C44("abc", "ABD") == -1 && fn_80291C44("b", "A") == 1
            && fn_80291C44("", "") == 0 && fn_80291C44("a", "") == 1, "case-insensitive compare");

    /* The game's 16384-entry sine table (fn_8001E44C) is the same on every host to the unit stored. */
    for (int i = 0; i < 0x4000; ++i) {
        const float angle = 6.2831855f * i / 16384.0f;
        const short entry = (short)(float)(fn_80295940(angle) * 16384.0f);
        require(entry == (short)(float)(sin((double)angle) * 16384.0f), "sine table entry");
        require(fabs(fn_80295534(angle) - cos((double)angle)) < 1e-12, "cosine");
    }
    require(fn_80295CF0(2.0) == sqrt(2.0) && fn_80295AA4(2.0, 10.0) == 1024.0, "sqrt and pow");

    /* Runtime: signed 64-bit divide and remainder truncate toward zero, conversions saturate. */
    require(fn_8028C418(7, 2) == 3 && fn_8028C418(-7, 2) == -3 && fn_8028C634(-7, 2) == -1
            && fn_8028C418(5, 0) == 0 && fn_8028C634(5, 0) == 0
            && fn_8028C418(-9223372036854775807LL - 1, -1) == -9223372036854775807LL - 1, "64-bit divide and remainder");
    require(fn_8028C764(16777217) == 16777216.0 && fn_8028C764(-3) == -3.0, "integer to float rounds to single");
    require(fn_8028C1A0(-5.0) == 0 && fn_8028C1A0(1e12) == 0xFFFFFFFFu && fn_8028C1A0(3000000000.0) == 3000000000u
            && fn_8028C1A0(2147483648.0) == 2147483648u && fn_8028C1A0(7.9) == 7, "double to unsigned saturates");
    require(fn_8028DB44(-5) == 5 && fn_8028DB44(5) == 5 && fn_8028DB44(0) == 0, "abs");
    require(fn_8028E6E0("abc", "abd", 3) == -1 && fn_8028E6E0("abd", "abc", 3) == 1
            && fn_8028E6E0("abc", "abd", 2) == 0 && fn_8028E6E0("ÿ", "a", 1) == 1, "memcmp");

    /* itoa (80291CEC -> __msl_itoa 8028E13C): signed decimal/non-decimal with uppercase A-Z digits. */
    require(fn_80291CEC(0, buffer, 10) == buffer && !strcmp(buffer, "0"), "itoa 0 base 10");
    require(fn_80291CEC(0, buffer, 16) == buffer && !strcmp(buffer, "0"), "itoa 0 base 16");
    require(fn_80291CEC(42, buffer, 10) == buffer && !strcmp(buffer, "42"), "itoa positive decimal");
    require(fn_80291CEC(-123, buffer, 10) == buffer && !strcmp(buffer, "-123"), "itoa negative decimal");
    require(fn_80291CEC(INT_MAX, buffer, 10) == buffer && !strcmp(buffer, "2147483647"), "itoa INT_MAX");
    require(fn_80291CEC(INT_MIN, buffer, 10) == buffer && !strcmp(buffer, "-2147483648"), "itoa INT_MIN");
    require(fn_80291CEC(0xCAFE, buffer, 16) == buffer && !strcmp(buffer, "CAFE"), "itoa uppercase hex");
    require(fn_80291CEC(-255, buffer, 16) == buffer && !strcmp(buffer, "-FF"), "itoa negative hex keeps sign");
    require(fn_80291CEC(42, buffer, 2) == buffer && !strcmp(buffer, "101010"), "itoa binary");
    require(fn_80291CEC(-5, buffer, 2) == buffer && !strcmp(buffer, "-101"), "itoa negative binary");
    require(fn_80291CEC(0755, buffer, 8) == buffer && !strcmp(buffer, "755"), "itoa octal");
    require(fn_80291CEC(1295, buffer, 36) == buffer && !strcmp(buffer, "ZZ"), "itoa base 36");
    require(fn_80291CEC(10, buffer, 1) == buffer && !strcmp(buffer, ""), "itoa rejects radix < 2");
    require(fn_80291CEC(10, buffer, 37) == buffer && !strcmp(buffer, ""), "itoa rejects radix > 36");
    require(fn_80291CEC(10, NULL, 10) == NULL, "itoa rejects NULL buffer");

    /* rand (80290EAC): MWCC MSL LCG sequence starting from seed 1, independent of host srand(). */
    const int expected_rand[10] = {16838, 5758, 10113, 17515, 31051, 5627, 23010, 7419, 16212, 4086};
    srand(99999u);
    uint32_t expected_state = 1u;
    for (int i = 0; i < 10; ++i) {
        const int value = fn_80290EAC();
        expected_state = expected_state * 1103515245u + 12345u;
        require(value == expected_rand[i], "rand initial MSL LCG sequence");
        require(value == (int)((expected_state >> 16) & 0x7FFFu), "rand matches LCG formula");
    }
    for (int i = 0; i < 1000; ++i) {
        const int value = fn_80290EAC();
        expected_state = expected_state * 1103515245u + 12345u;
        require(value >= 0 && value <= 0x7FFF, "rand stays within 0..32767");
        require(value == (int)((expected_state >> 16) & 0x7FFFu), "rand extended LCG sequence");
    }

    /* vsprintf (80290C84): receives address of host va_list (matching TARGET_PC callers). */
    char formatted[128];
    require(call_vsprintf(formatted, "plain") == 5 && !strcmp(formatted, "plain"), "vsprintf plain literal");
    require(call_vsprintf(formatted, "") == 0 && !strcmp(formatted, ""), "vsprintf empty format");
    require(call_vsprintf(formatted, "%s=%d (0x%04X) %c", "hp", 27, 0x2A, '!') == 16
            && !strcmp(formatted, "hp=27 (0x002A) !"), "vsprintf mixed format specifiers");
    require(call_vsprintf(NULL, "count=%d", 1234) == 10, "vsprintf NULL buffer counts characters");
    require(fn_80290C84(formatted, "bad", NULL) == -1, "vsprintf rejects NULL va_list pointer");
    require(call_vsprintf(formatted, NULL) == -1, "vsprintf rejects NULL format");

    /* fprintf (80290B48 and _Z11fn_80290B48PvPKcz): host FILE* and console __files slots. */
    {
        int fds[2];
        require(_pipe(fds, 512, _O_BINARY) == 0, "create pipe for fprintf host FILE test");
        FILE *stream = _fdopen(fds[1], "wb");
        require(stream != NULL, "fdopen pipe for fprintf host FILE test");
        const int n1 = fn_80290B48(stream, "unit=%s hp=%d/%d", "Ike", 18, 25);
        const int n2 = fn_80290B48_cpp(stream, " tag=%02X", 0xAB);
        require(n1 == 17 && n2 == 7, "fprintf return counts on host FILE*");
        fclose(stream);

        char captured[64];
        const int got = _read(fds[0], captured, (unsigned int)(sizeof captured - 1));
        _close(fds[0]);
        require(got == 24, "fprintf byte count on host FILE*");
        captured[got] = '\0';
        require(!strcmp(captured, "unit=Ike hp=18/25 tag=AB"), "fprintf content on host FILE*");
    }
    check_console_fprintf(stderr, __files + 0xA0, 0, "vector length error", "fprintf __files+0xA0 -> stderr");
    check_console_fprintf(stderr, __files + 0xA0, 1, "bad_alloc", "fprintf C++ __files+0xA0 -> stderr");
    check_console_fprintf(stdout, __files + 0x50, 0, "stdout line 42", "fprintf __files+0x50 -> stdout");
    require(fn_80290B48(__files, "stdin") == -1, "fprintf rejects console stdin slot");
    require(fn_80290B48(__files + 0xF0, "unused") == -1, "fprintf rejects unused console slot");
    require(fn_80290B48(NULL, "null") == -1, "fprintf rejects NULL stream");
    require(fn_80290B48(__files + 0xA0, NULL) == -1, "fprintf rejects NULL format");

    printf("msl probe: all checks passed\n");
    return 0;
}
