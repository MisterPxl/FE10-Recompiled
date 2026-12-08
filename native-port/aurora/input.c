#include <dolphin/pad.h>
#include <revolution/kpad.h>
#include <revolution/wpad.h>
#include <SDL3/SDL_timer.h>

#include <ctype.h>
#include <math.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* The console's PADStatus, as the game stores four of them. Aurora's adds extButton on the PC (16 bytes). */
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

_Static_assert(sizeof(struct fe10_pad_status) == 12, "console PADStatus size");
/* fn_8007A868 reads dev_type and wpad_err of the first sample at 0x5C and 0x5D, and the classic hold at 0x60. */
_Static_assert(sizeof(KPADStatus) == 0x84, "console KPADStatus size");
_Static_assert(offsetof(KPADStatus, dev_type) == 0x5C, "KPADStatus dev_type");
_Static_assert(offsetof(KPADStatus, ex_status) == 0x60, "KPADStatus ex_status");

/* Scripted input (FE10_INPUT_SCRIPT), for the bench. The game reads its controllers once per frame in
 * fn_8007A868: WPADProbe then KPADRead for each channel, then PADRead. The scripted buttons are merged
 * into what Aurora returns there, so they reach the game's controller objects by the same calls as a
 * player's. One input frame is counted at each probe of channel 0. Aurora samples the host devices only
 * when aurora_update runs, which display.c does once per frame with a window: this file must not call it
 * as well, or the window's exit event would be taken here. */

enum fe10_input_kind { FE10_INPUT_WPAD, FE10_INPUT_CLASSIC, FE10_INPUT_GC };

struct fe10_input_event {
    enum fe10_input_kind kind;
    int chan;
    bool seconds;
    bool every;
    double start;
    double period;
    double until;
    double duration;
    u32 buttons;
    bool has_stick;
    float stick_x;
    float stick_y;
    int line;
};

struct fe10_input_channel {
    bool scripted;
    u32 device;
    u32 last_hold;
    u32 last_classic;
    u32 logged_hold;
    float logged_x;
    float logged_y;
};

struct fe10_input_state {
    u32 buttons;
    bool has_stick;
    float stick_x;
    float stick_y;
};

struct fe10_input_name {
    const char *name;
    u32 bit;
};

static const struct fe10_input_name wpad_names[] = {
    {"A", WPAD_BUTTON_A},       {"B", WPAD_BUTTON_B},         {"1", WPAD_BUTTON_1},       {"2", WPAD_BUTTON_2},
    {"PLUS", WPAD_BUTTON_PLUS}, {"MINUS", WPAD_BUTTON_MINUS}, {"HOME", WPAD_BUTTON_HOME}, {"UP", WPAD_BUTTON_UP},
    {"DOWN", WPAD_BUTTON_DOWN}, {"LEFT", WPAD_BUTTON_LEFT},   {"RIGHT", WPAD_BUTTON_RIGHT}, {"Z", WPAD_BUTTON_Z},
    {"C", WPAD_BUTTON_C},       {NULL, 0},
};

static const struct fe10_input_name classic_names[] = {
    {"A", WPAD_CL_BUTTON_A},       {"B", WPAD_CL_BUTTON_B},         {"X", WPAD_CL_BUTTON_X},
    {"Y", WPAD_CL_BUTTON_Y},       {"L", WPAD_CL_TRIGGER_L},        {"R", WPAD_CL_TRIGGER_R},
    {"ZL", WPAD_CL_TRIGGER_ZL},    {"ZR", WPAD_CL_TRIGGER_ZR},      {"PLUS", WPAD_CL_BUTTON_PLUS},
    {"MINUS", WPAD_CL_BUTTON_MINUS}, {"HOME", WPAD_CL_BUTTON_HOME}, {"UP", WPAD_CL_BUTTON_UP},
    {"DOWN", WPAD_CL_BUTTON_DOWN}, {"LEFT", WPAD_CL_BUTTON_LEFT},   {"RIGHT", WPAD_CL_BUTTON_RIGHT},
    {NULL, 0},
};

static const struct fe10_input_name gc_names[] = {
    {"A", PAD_BUTTON_A},     {"B", PAD_BUTTON_B},       {"X", PAD_BUTTON_X},         {"Y", PAD_BUTTON_Y},
    {"Z", PAD_TRIGGER_Z},    {"L", PAD_TRIGGER_L},      {"R", PAD_TRIGGER_R},        {"START", PAD_BUTTON_START},
    {"UP", PAD_BUTTON_UP},   {"DOWN", PAD_BUTTON_DOWN}, {"LEFT", PAD_BUTTON_LEFT},   {"RIGHT", PAD_BUTTON_RIGHT},
    {NULL, 0},
};

static struct fe10_input_event *events;
static size_t event_count;
static struct fe10_input_channel wpad_channels[WPAD_MAX_CONTROLLERS];
static struct fe10_input_channel gc_channels[PAD_MAX_CONTROLLERS];
static bool loaded;
static bool logging;
static bool clock_started;
static uint64_t clock_start;
static uint64_t frame;
static double seconds;
static uint64_t (*clock_ns)(void) = SDL_GetTicksNS;

static _Noreturn void script_error(const char *origin, int line, const char *message, const char *token)
{
    fprintf(stderr, "fe10 input: %s:%d: %s%s%s\n", origin, line, message, token ? ": " : "", token ? token : "");
    fflush(stderr);
    abort();
}

static bool same_word(const char *a, const char *b)
{
    for (; *a && *b; ++a, ++b) {
        if (toupper((unsigned char)*a) != toupper((unsigned char)*b))
            return false;
    }
    return *a == *b;
}

/* "120" is a frame number, "2.5s" a time in seconds since the first input frame. */
static double parse_time(const char *token, bool *in_seconds, const char *origin, int line)
{
    char *end = NULL;
    const double value = strtod(token, &end);
    if (end == token || !isfinite(value) || value < 0)
        script_error(origin, line, "bad time", token);
    bool is_seconds = false;
    if (*end == 's' || *end == 'S') {
        is_seconds = true;
        ++end;
    }
    if (*end)
        script_error(origin, line, "bad time", token);
    if (!is_seconds && value != floor(value))
        script_error(origin, line, "a frame number must be whole (add s for seconds)", token);
    *in_seconds = is_seconds;
    return value;
}

static double parse_time_as(const char *token, bool seconds_unit, const char *origin, int line)
{
    bool in_seconds = false;
    const double value = parse_time(token, &in_seconds, origin, line);
    if (in_seconds != seconds_unit)
        script_error(origin, line, "all times of a line must use the same unit", token);
    return value;
}

static bool parse_channel(const char *token, enum fe10_input_kind *kind, int *chan)
{
    static const struct {
        const char *prefix;
        enum fe10_input_kind kind;
        int count;
    } prefixes[] = {
        {"wpad", FE10_INPUT_WPAD, WPAD_MAX_CONTROLLERS},
        {"cl", FE10_INPUT_CLASSIC, WPAD_MAX_CONTROLLERS},
        {"pad", FE10_INPUT_GC, PAD_MAX_CONTROLLERS},
    };
    for (size_t i = 0; i < sizeof prefixes / sizeof prefixes[0]; ++i) {
        const size_t length = strlen(prefixes[i].prefix);
        if (strncmp(token, prefixes[i].prefix, length) == 0 && isdigit((unsigned char)token[length])
            && token[length + 1] == 0 && token[length] - '0' < prefixes[i].count) {
            *kind = prefixes[i].kind;
            *chan = token[length] - '0';
            return true;
        }
    }
    return false;
}

static void parse_stick(const char *value, struct fe10_input_event *event, const char *origin, int line)
{
    char *end = NULL;
    const float x = strtof(value, &end);
    if (end == value || *end != ',')
        script_error(origin, line, "bad stick (stick=x,y with x and y from -1 to 1)", value);
    const char *second = end + 1;
    const float y = strtof(second, &end);
    if (end == second || *end || x < -1 || x > 1 || y < -1 || y > 1)
        script_error(origin, line, "bad stick (stick=x,y with x and y from -1 to 1)", value);
    event->has_stick = true;
    event->stick_x = x;
    event->stick_y = y;
}

/* "A+RIGHT", "none", "0x0800", or "stick=x,y" alone or joined with + to buttons. */
static void parse_buttons(char *token, struct fe10_input_event *event, const char *origin, int line)
{
    const struct fe10_input_name *names =
        event->kind == FE10_INPUT_WPAD ? wpad_names : event->kind == FE10_INPUT_CLASSIC ? classic_names : gc_names;
    for (char *part = strtok(token, "+"); part; part = strtok(NULL, "+")) {
        if (same_word(part, "none"))
            continue;
        if (strncmp(part, "stick=", 6) == 0) {
            parse_stick(part + 6, event, origin, line);
            continue;
        }
        if (part[0] == '0' && (part[1] == 'x' || part[1] == 'X')) {
            char *end = NULL;
            const unsigned long bits = strtoul(part, &end, 16);
            if (*end || bits > 0xFFFF)
                script_error(origin, line, "bad button mask", part);
            event->buttons |= (u32)bits;
            continue;
        }
        const struct fe10_input_name *name = names;
        while (name->name && !same_word(name->name, part))
            ++name;
        if (!name->name)
            script_error(origin, line, "unknown button for this controller", part);
        event->buttons |= name->bit;
    }
}

static struct fe10_input_channel *channel_of(enum fe10_input_kind kind, int chan)
{
    return kind == FE10_INPUT_GC ? &gc_channels[chan] : &wpad_channels[chan];
}

static void add_event(const struct fe10_input_event *event)
{
    struct fe10_input_event *grown = realloc(events, (event_count + 1) * sizeof *events);
    if (!grown) {
        fprintf(stderr, "fe10 input: out of memory\n");
        abort();
    }
    events = grown;
    events[event_count++] = *event;
}

static void parse_line(char *text, const char *origin, int line)
{
    char *words[16];
    int count = 0;
    for (char *word = strtok(text, " \t\r"); word; word = strtok(NULL, " \t\r")) {
        if (word[0] == '#')
            break;
        if (count == (int)(sizeof words / sizeof words[0]))
            script_error(origin, line, "too many words", word);
        words[count++] = word;
    }
    if (count == 0)
        return;

    enum fe10_input_kind kind;
    int chan = 0;
    if (same_word(words[0], "device")) {
        static const char *const devices[] = {"core", "nunchuk", "classic"};
        if (count != 3 || !parse_channel(words[1], &kind, &chan) || kind != FE10_INPUT_WPAD)
            script_error(origin, line, "expected: device wpad<n> core|nunchuk|classic", NULL);
        u32 device = 0;
        while (device < 3 && !same_word(words[2], devices[device]))
            ++device;
        if (device == 3)
            script_error(origin, line, "unknown device", words[2]);
        wpad_channels[chan].scripted = true;
        wpad_channels[chan].device = device;
        return;
    }

    struct fe10_input_event event = {.line = line};
    int next = 0;
    if (same_word(words[0], "at")) {
        if (count < 4 || count > 5)
            script_error(origin, line, "expected: at <time> <controller> <buttons> [<duration>]", NULL);
        event.start = parse_time(words[1], &event.seconds, origin, line);
        next = 2;
    } else if (same_word(words[0], "every")) {
        if (count < 4)
            script_error(origin, line,
                         "expected: every <period> <controller> <buttons> [<duration>] [from <time>] [until <time>]",
                         NULL);
        event.every = true;
        event.period = parse_time(words[1], &event.seconds, origin, line);
        if (event.period <= 0)
            script_error(origin, line, "the period must be positive", words[1]);
        event.until = INFINITY;
        next = 2;
    } else {
        script_error(origin, line, "unknown command (at, every, device)", words[0]);
    }

    if (!parse_channel(words[next], &event.kind, &event.chan))
        script_error(origin, line, "unknown controller (wpad0-3, cl0-3, pad0-3)", words[next]);
    parse_buttons(words[next + 1], &event, origin, line);
    next += 2;
    event.duration = event.seconds ? 0.1 : 6;
    if (next < count && !same_word(words[next], "from") && !same_word(words[next], "until"))
        event.duration = parse_time_as(words[next++], event.seconds, origin, line);
    while (event.every && next + 1 < count) {
        if (same_word(words[next], "from"))
            event.start = parse_time_as(words[next + 1], event.seconds, origin, line);
        else if (same_word(words[next], "until"))
            event.until = parse_time_as(words[next + 1], event.seconds, origin, line);
        else
            script_error(origin, line, "expected from or until", words[next]);
        next += 2;
    }
    if (next != count)
        script_error(origin, line, "unexpected word", words[next]);
    if (event.duration <= 0)
        script_error(origin, line, "the duration must be positive", NULL);
    if (event.every && event.duration > event.period)
        script_error(origin, line, "the duration is longer than the period", NULL);

    struct fe10_input_channel *channel = channel_of(event.kind, event.chan);
    if (event.kind == FE10_INPUT_CLASSIC) {
        if (channel->scripted && channel->device != WPAD_DEV_CLASSIC)
            script_error(origin, line, "this channel was declared without the classic controller", words[next - 2]);
        channel->device = WPAD_DEV_CLASSIC;
    } else if (event.kind == FE10_INPUT_WPAD && !channel->scripted) {
        channel->device = WPAD_DEV_FREESTYLE;
    }
    channel->scripted = true;
    add_event(&event);
}

void fe10_input_reset(void)
{
    free(events);
    events = NULL;
    event_count = 0;
    memset(wpad_channels, 0, sizeof wpad_channels);
    memset(gc_channels, 0, sizeof gc_channels);
    loaded = false;
    logging = false;
    clock_started = false;
    frame = 0;
    seconds = 0;
}

/* Lines are separated by newlines or by ';'. */
void fe10_input_parse(const char *text, const char *origin)
{
    const size_t length = strlen(text);
    char *copy = malloc(length + 1);
    if (!copy) {
        fprintf(stderr, "fe10 input: out of memory\n");
        abort();
    }
    memcpy(copy, text, length + 1);
    int line = 1;
    char *start = copy;
    for (char *cursor = copy;; ++cursor) {
        if (*cursor == '\n' || *cursor == ';' || *cursor == 0) {
            const bool last = *cursor == 0;
            *cursor = 0;
            parse_line(start, origin, line++);
            if (last)
                break;
            start = cursor + 1;
        }
    }
    free(copy);
    loaded = true;
}

void fe10_input_set_clock(uint64_t (*clock)(void)) { clock_ns = clock ? clock : SDL_GetTicksNS; }

void fe10_input_set_logging(bool enabled) { logging = enabled; }

/* FE10_INPUT_SCRIPT names a script file, or holds the script itself after "inline:". FE10_INPUT_LOG prints
 * every change of a scripted controller on the error output. */
static void load_script(void)
{
    loaded = true;
    logging = getenv("FE10_INPUT_LOG") != NULL;
    const char *setting = getenv("FE10_INPUT_SCRIPT");
    if (!setting || !*setting)
        return;
    if (strncmp(setting, "inline:", 7) == 0) {
        fe10_input_parse(setting + 7, "FE10_INPUT_SCRIPT");
    } else {
        FILE *file = fopen(setting, "rb");
        if (!file) {
            fprintf(stderr, "fe10 input: cannot open the script %s\n", setting);
            abort();
        }
        char *text = NULL;
        size_t size = 0;
        char block[4096];
        size_t read;
        while ((read = fread(block, 1, sizeof block, file)) > 0) {
            char *grown = realloc(text, size + read + 1);
            if (!grown) {
                fprintf(stderr, "fe10 input: out of memory\n");
                abort();
            }
            text = grown;
            memcpy(text + size, block, read);
            size += read;
        }
        fclose(file);
        if (text) {
            text[size] = 0;
            fe10_input_parse(text, setting);
            free(text);
        }
    }
    fprintf(stderr, "fe10 input: %zu scripted events\n", event_count);
}

/* Starts an input frame: moves the script clock. */
void fe10_input_frame(void)
{
    if (!loaded)
        load_script();
    const uint64_t now = clock_ns();
    if (!clock_started) {
        clock_started = true;
        clock_start = now;
    } else {
        ++frame;
    }
    seconds = (double)(now - clock_start) / 1e9;
}

uint64_t fe10_input_frame_number(void) { return frame; }

static bool event_active(const struct fe10_input_event *event)
{
    const double now = event->seconds ? seconds : (double)frame;
    if (now < event->start)
        return false;
    if (!event->every)
        return now - event->start < event->duration;
    if (now >= event->until)
        return false;
    const double since = now - event->start;
    return since - floor(since / event->period) * event->period < event->duration;
}

static struct fe10_input_state scripted_state(enum fe10_input_kind kind, int chan)
{
    struct fe10_input_state state = {0};
    for (size_t i = 0; i < event_count; ++i) {
        const struct fe10_input_event *event = &events[i];
        if (event->chan != chan || event->kind != kind || !event_active(event))
            continue;
        state.buttons |= event->buttons;
        if (event->has_stick) {
            state.has_stick = true;
            state.stick_x = event->stick_x;
            state.stick_y = event->stick_y;
        }
    }
    return state;
}

static void log_change(const char *name, int chan, struct fe10_input_channel *channel, u32 hold, float x, float y)
{
    if (!logging || (hold == channel->logged_hold && x == channel->logged_x && y == channel->logged_y))
        return;
    channel->logged_hold = hold;
    channel->logged_x = x;
    channel->logged_y = y;
    fprintf(stderr, "fe10 input: frame %llu (%.2f s) %s%d hold 0x%04x stick %.2f,%.2f\n", (unsigned long long)frame,
            seconds, name, chan, (unsigned)hold, x, y);
}

static void set_buttons(u32 hold, u32 *last, u32 *out_hold, u32 *out_trig, u32 *out_release, u32 repeat)
{
    *out_hold = hold | repeat;
    *out_trig = hold & ~*last;
    *out_release = *last & ~hold;
    *last = hold;
}

/* WPADProbe */
s32 fn_80336D18(s32 chan, u32 *type)
{
    if (chan == 0)
        fe10_input_frame();
    const s32 result = WPADProbe(chan, type);
    if (chan >= 0 && chan < WPAD_MAX_CONTROLLERS && wpad_channels[chan].scripted) {
        if (type)
            *type = wpad_channels[chan].device;
        return WPAD_ERR_NONE;
    }
    return result;
}

static void neutral_sample(KPADStatus *sample)
{
    memset(sample, 0, sizeof *sample);
    sample->acc.y = -1.0f;
    sample->acc_value = 1.0f;
    sample->horizon.x = 1.0f;
    sample->acc_vertical.x = 1.0f;
    sample->dist = 1.0f;
}

/* KPADRead */
s32 fn_8030CBF8(s32 chan, KPADStatus *samples, s32 count)
{
    s32 read = KPADRead(chan, samples, count);
    if (chan < 0 || chan >= WPAD_MAX_CONTROLLERS || !wpad_channels[chan].scripted || !samples || count <= 0)
        return read;

    struct fe10_input_channel *channel = &wpad_channels[chan];
    const bool classic = channel->device == WPAD_DEV_CLASSIC;
    const struct fe10_input_state core = scripted_state(FE10_INPUT_WPAD, chan);
    const struct fe10_input_state extension = classic ? scripted_state(FE10_INPUT_CLASSIC, chan) : core;
    if (read <= 0) {
        neutral_sample(&samples[0]);
        read = 1;
    }

    const u32 host_hold = samples[0].hold & KPAD_BUTTON_MASK;
    const u32 repeat = samples[0].hold & KPAD_BUTTON_RPT;
    const u32 host_classic = samples[0].dev_type == WPAD_DEV_CLASSIC ? samples[0].ex_status.cl.hold : 0;
    u32 hold, trig, release, cl_hold = 0, cl_trig = 0, cl_release = 0;
    set_buttons(host_hold | core.buttons, &channel->last_hold, &hold, &trig, &release, repeat);
    if (classic)
        set_buttons(host_classic | extension.buttons, &channel->last_classic, &cl_hold, &cl_trig, &cl_release, 0);

    for (s32 i = 0; i < read; ++i) {
        KPADStatus *sample = &samples[i];
        if (sample->dev_type != channel->device) {
            memset(&sample->ex_status, 0, sizeof sample->ex_status);
            sample->dev_type = (u8)channel->device;
        }
        sample->wpad_err = WPAD_ERR_NONE;
        sample->hold = hold;
        sample->trig = trig;
        sample->release = release;
        if (classic) {
            sample->ex_status.cl.hold = cl_hold;
            sample->ex_status.cl.trig = cl_trig;
            sample->ex_status.cl.release = cl_release;
            if (extension.has_stick)
                sample->ex_status.cl.lstick = (Vec2){extension.stick_x, extension.stick_y};
        } else if (channel->device == WPAD_DEV_FREESTYLE && core.has_stick) {
            sample->ex_status.fs.stick = (Vec2){core.stick_x, core.stick_y};
        }
    }
    const struct fe10_input_state *shown = classic ? &extension : &core;
    log_change(classic ? "cl" : "wpad", chan, channel, classic ? cl_hold : hold & KPAD_BUTTON_MASK,
               shown->stick_x, shown->stick_y);
    return read;
}

/* PADRead */
u32 fn_803231C0(struct fe10_pad_status *game)
{
    PADStatus host[PAD_MAX_CONTROLLERS];
    const u32 motors = PADRead(host);
    for (int chan = 0; chan < PAD_MAX_CONTROLLERS; ++chan) {
        const PADStatus *from = &host[chan];
        struct fe10_pad_status *to = &game[chan];
        to->button = from->button;
        to->stickX = from->stickX;
        to->stickY = from->stickY;
        to->substickX = from->substickX;
        to->substickY = from->substickY;
        to->triggerLeft = from->triggerLeft;
        to->triggerRight = from->triggerRight;
        to->analogA = from->analogA;
        to->analogB = from->analogB;
        to->err = from->err;

        struct fe10_input_channel *channel = &gc_channels[chan];
        if (!channel->scripted)
            continue;
        const struct fe10_input_state state = scripted_state(FE10_INPUT_GC, chan);
        if (to->err != PAD_ERR_NONE)
            memset(to, 0, sizeof *to);
        to->button |= (u16)state.buttons;
        if (state.has_stick) {
            to->stickX = (s8)lroundf(state.stick_x * 72.0f);
            to->stickY = (s8)lroundf(state.stick_y * 72.0f);
        }
        log_change("pad", chan, channel, to->button, state.stick_x, state.stick_y);
    }
    return motors;
}
