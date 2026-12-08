/* Probe of the scripted input of native-port/aurora/input.c over a stand-in for Aurora.
 * Without arguments, runs the checks. "parse <script>" only parses a script: a bad one must stop the program. */
#include <aurora/aurora.h>
#include <dolphin/pad.h>
#include <revolution/kpad.h>
#include <revolution/wpad.h>

#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

struct fe10_pad_status {
    u16 button;
    s8 stickX;
    s8 stickY;
    s8 substickX;
    s8 substickY;
    u8 triggerLeft;
    u8 triggerRight;
    u8 analogA;
    u8 analogB;
    s8 err;
    u8 pad;
};

void fe10_input_reset(void);
void fe10_input_parse(const char *text, const char *origin);
void fe10_input_set_clock(uint64_t (*clock)(void));
void fe10_input_set_logging(bool enabled);
uint64_t fe10_input_frame_number(void);
s32 fn_80336D18(s32 chan, u32 *type);
s32 fn_8030CBF8(s32 chan, KPADStatus *samples, s32 count);
u32 fn_803231C0(struct fe10_pad_status *game);

/* Stand-in for Aurora */
static s32 host_probe_result = WPAD_ERR_NO_CONTROLLER;
static u32 host_probe_type = WPAD_DEV_NOT_FOUND;
static s32 host_samples;
static u32 host_hold;
static u8 host_dev = WPAD_DEV_FREESTYLE;
static s8 host_pad_err = PAD_ERR_NO_CONTROLLER;
static u16 host_pad_button;
static int updates;
static uint64_t fake_now;

s32 WPADProbe(s32 chan, u32 *type)
{
    (void)chan;
    if (type)
        *type = host_probe_type;
    return host_probe_result;
}

s32 KPADRead(s32 chan, KPADStatus *samples, s32 count)
{
    (void)chan;
    const s32 n = host_samples < count ? host_samples : count;
    for (s32 i = 0; i < n; ++i) {
        memset(&samples[i], 0, sizeof samples[i]);
        samples[i].hold = host_hold;
        samples[i].trig = 0x5555;
        samples[i].dev_type = host_dev;
        samples[i].acc.x = 0.25f;
    }
    return n;
}

u32 PADRead(PADStatus *status)
{
    for (int i = 0; i < PAD_MAX_CONTROLLERS; ++i) {
        memset(&status[i], 0, sizeof status[i]);
        status[i].err = host_pad_err;
        status[i].button = host_pad_button;
        status[i].stickY = 9;
    }
    return 0x80000000u;
}

const AuroraEvent *aurora_update(void)
{
    ++updates;
    return NULL;
}

uint64_t SDL_GetTicksNS(void) { return fake_now; }

static uint64_t fake_clock(void) { return fake_now; }

static int failures;
static int checks;

static void check(bool ok, const char *what, long long frame)
{
    ++checks;
    if (!ok) {
        ++failures;
        printf("FAIL: %s (frame %lld)\n", what, frame);
    }
}

struct frame_result {
    s32 probe;
    u32 type;
    s32 read;
    KPADStatus samples[16];
};

static struct frame_result run_frame(s32 chan)
{
    struct frame_result result;
    memset(&result, 0xCD, sizeof result);
    if (chan != 0) {
        u32 type0;
        fn_80336D18(0, &type0);
    }
    result.probe = fn_80336D18(chan, &result.type);
    result.read = fn_8030CBF8(chan, result.samples, 16);
    return result;
}

static void fresh(const char *script)
{
    fe10_input_reset();
    fe10_input_set_clock(fake_clock);
    fe10_input_set_logging(getenv("FE10_INPUT_LOG") != NULL);
    host_probe_result = WPAD_ERR_NO_CONTROLLER;
    host_probe_type = WPAD_DEV_NOT_FOUND;
    host_samples = 0;
    host_hold = 0;
    host_dev = WPAD_DEV_FREESTYLE;
    host_pad_err = PAD_ERR_NO_CONTROLLER;
    host_pad_button = 0;
    updates = 0;
    fake_now = 1000;
    if (script)
        fe10_input_parse(script, "probe");
}

static void test_no_script(void)
{
    fresh("");
    host_probe_result = WPAD_ERR_NONE;
    host_probe_type = WPAD_DEV_FREESTYLE;
    struct frame_result r = run_frame(0);
    check(r.probe == WPAD_ERR_NONE && r.type == WPAD_DEV_FREESTYLE, "no script: probe forwarded", 0);
    check(r.read == 0, "no script: an empty Aurora read stays empty", 0);
    host_samples = 1;
    host_hold = WPAD_BUTTON_B;
    r = run_frame(0);
    check(r.read == 1 && r.samples[0].hold == WPAD_BUTTON_B && r.samples[0].trig == 0x5555,
          "no script: Aurora's sample untouched", 1);
    check(updates == 0 && fe10_input_frame_number() == 1, "no script: frames counted, Aurora never updated here", 1);
}

static void test_press(void)
{
    fresh("at 2 wpad0 A 3");
    const u32 hold[] = {0, 0, WPAD_BUTTON_A, WPAD_BUTTON_A, WPAD_BUTTON_A, 0, 0};
    const u32 trig[] = {0, 0, WPAD_BUTTON_A, 0, 0, 0, 0};
    const u32 release[] = {0, 0, 0, 0, 0, WPAD_BUTTON_A, 0};
    for (int f = 0; f < 7; ++f) {
        const struct frame_result r = run_frame(0);
        check(r.probe == WPAD_ERR_NONE && r.type == WPAD_DEV_FREESTYLE, "press: scripted channel probed connected", f);
        check(r.read == 1, "press: one sample when Aurora has none", f);
        check(r.samples[0].wpad_err == WPAD_ERR_NONE && r.samples[0].dev_type == WPAD_DEV_FREESTYLE,
              "press: sample error and device", f);
        check(r.samples[0].hold == hold[f], "press: hold", f);
        check(r.samples[0].trig == trig[f], "press: trig", f);
        check(r.samples[0].release == release[f], "press: release", f);
        check(r.samples[0].acc.y == -1.0f && r.samples[0].acc_value == 1.0f, "press: neutral acceleration", f);
        check(fe10_input_frame_number() == (uint64_t)f, "press: frame number", f);
    }
    struct frame_result r = run_frame(1);
    check(r.probe == WPAD_ERR_NO_CONTROLLER && r.read == 0, "press: other channels left to Aurora", 7);
    check(fe10_input_frame_number() == 7 && updates == 0, "press: only the probe of channel 0 starts a frame", 7);
}

static void test_merge(void)
{
    fresh("at 1 wpad0 A 2");
    host_probe_result = WPAD_ERR_NONE;
    host_probe_type = WPAD_DEV_FREESTYLE;
    host_samples = 3;
    host_hold = WPAD_BUTTON_B;
    struct frame_result r = run_frame(0);
    check(r.read == 3, "merge: Aurora's sample count kept", 0);
    check(r.samples[0].hold == WPAD_BUTTON_B && r.samples[0].trig == WPAD_BUTTON_B, "merge: host button triggers", 0);
    check(r.samples[2].acc.x == 0.25f, "merge: Aurora's motion kept", 0);
    r = run_frame(0);
    check(r.samples[0].hold == (WPAD_BUTTON_A | WPAD_BUTTON_B) && r.samples[0].trig == WPAD_BUTTON_A,
          "merge: scripted button added", 1);
    check(r.samples[2].hold == r.samples[0].hold && r.samples[2].trig == WPAD_BUTTON_A,
          "merge: every sample gets the merged buttons", 1);
    host_hold = WPAD_BUTTON_B | KPAD_BUTTON_RPT;
    run_frame(0);
    r = run_frame(0);
    check(r.samples[0].hold == (WPAD_BUTTON_B | KPAD_BUTTON_RPT) && r.samples[0].release == WPAD_BUTTON_A,
          "merge: release and Aurora's repeat flag", 3);
}

static void test_classic(void)
{
    fresh("at 0 cl0 A+stick=0.5,-1 2;at 1 wpad0 HOME 1");
    struct frame_result r = run_frame(0);
    check(r.type == WPAD_DEV_CLASSIC && r.samples[0].dev_type == WPAD_DEV_CLASSIC, "classic: device", 0);
    check(r.samples[0].ex_status.cl.hold == WPAD_CL_BUTTON_A && r.samples[0].ex_status.cl.trig == WPAD_CL_BUTTON_A,
          "classic: buttons in ex_status", 0);
    check(r.samples[0].ex_status.cl.lstick.x == 0.5f && r.samples[0].ex_status.cl.lstick.y == -1.0f,
          "classic: left stick", 0);
    check(r.samples[0].hold == 0, "classic: no core button", 0);
    r = run_frame(0);
    check(r.samples[0].hold == WPAD_BUTTON_HOME && r.samples[0].ex_status.cl.hold == WPAD_CL_BUTTON_A,
          "classic: core and classic buttons together", 1);
    r = run_frame(0);
    check(r.samples[0].ex_status.cl.release == WPAD_CL_BUTTON_A && r.samples[0].release == WPAD_BUTTON_HOME,
          "classic: releases", 2);
}

static void test_every(void)
{
    fresh("every 10 wpad0 A 2 from 5 until 30");
    for (int f = 0; f < 40; ++f) {
        const struct frame_result r = run_frame(0);
        const bool expected = f >= 5 && f < 30 && (f - 5) % 10 < 2;
        check((r.samples[0].hold == WPAD_BUTTON_A) == expected, "every: pattern", f);
    }
}

static void test_seconds(void)
{
    fresh("at 1.0s wpad0 B 0.5s");
    const uint64_t times[] = {0, 900, 1000, 1400, 1500, 1600};
    const bool held[] = {false, false, true, true, false, false};
    const uint64_t base = fake_now;
    for (int i = 0; i < 6; ++i) {
        fake_now = base + times[i] * 1000000ull;
        const struct frame_result r = run_frame(0);
        check((r.samples[0].hold == WPAD_BUTTON_B) == held[i], "seconds: window", i);
    }
}

static void test_gc(void)
{
    fresh("at 1 pad0 START+stick=1,-0.5 1");
    struct fe10_pad_status game[4];
    memset(game, 0xCD, sizeof game);
    fn_80336D18(0, NULL);
    check(fn_803231C0(game) == 0x80000000u, "gc: motor bits forwarded", 0);
    check(game[0].err == PAD_ERR_NONE && game[0].button == 0 && game[0].stickY == 0,
          "gc: scripted pad connected, absent host pad cleared", 0);
    check(game[1].err == PAD_ERR_NO_CONTROLLER && game[1].stickY == 9, "gc: other pads forwarded", 0);
    fn_80336D18(0, NULL);
    fn_803231C0(game);
    check(game[0].button == PAD_BUTTON_START && game[0].stickX == 72 && game[0].stickY == -36, "gc: scripted state", 1);
    host_pad_err = PAD_ERR_NONE;
    host_pad_button = PAD_BUTTON_A;
    fn_80336D18(0, NULL);
    fn_803231C0(game);
    check(game[0].button == PAD_BUTTON_A && game[0].stickY == 9, "gc: host pad alone after the press", 2);
    u32 type = 0;
    check(fn_80336D18(0, &type) == WPAD_ERR_NO_CONTROLLER, "gc: a pad script leaves the Wii Remote to Aurora", 3);
}

static void test_device(void)
{
    fresh("# comment line\n\ndevice wpad1 core   # trailing comment\nat 0 wpad1 2+0x0001 1\n");
    const struct frame_result r = run_frame(1);
    check(r.probe == WPAD_ERR_NONE && r.type == WPAD_DEV_CORE && r.samples[0].dev_type == WPAD_DEV_CORE,
          "device: declared core Wii Remote", 0);
    check(r.samples[0].hold == (WPAD_BUTTON_2 | WPAD_BUTTON_LEFT), "device: name and mask", 0);
}

static void test_environment(void)
{
    fe10_input_reset();
    fe10_input_set_clock(fake_clock);
    _putenv("FE10_INPUT_SCRIPT=inline:at 0 wpad2 MINUS 1");
    u32 type = 0;
    fn_80336D18(0, &type);
    check(fn_80336D18(2, &type) == WPAD_ERR_NONE && type == WPAD_DEV_FREESTYLE, "environment: inline script loaded", 0);
    KPADStatus sample[1];
    check(fn_8030CBF8(2, sample, 1) == 1 && sample[0].hold == WPAD_BUTTON_MINUS, "environment: inline press", 0);
    _putenv("FE10_INPUT_SCRIPT=");
}

int main(int argc, char **argv)
{
    if (argc == 3 && strcmp(argv[1], "parse") == 0) {
        fresh(argv[2]);
        printf("parsed\n");
        return 0;
    }
    test_no_script();
    test_press();
    test_merge();
    test_classic();
    test_every();
    test_seconds();
    test_gc();
    test_device();
    test_environment();
    printf("%d checks, %d failures\n", checks, failures);
    return failures ? 1 : 0;
}
