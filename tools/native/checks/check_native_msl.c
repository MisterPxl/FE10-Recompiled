/* Windows probe for native-port/windows_msl.c: the string functions the game calls by address behave
 * as the C library, including the corner cases read from the DOL (strncpy padding, strncat's
 * terminator, strrchr of NUL, strstr of an empty needle, the case-insensitive compare), and the math
 * functions agree with the host on the values the game builds tables from. */
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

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

    printf("msl probe: all checks passed\n");
    return 0;
}
