/* The Wii's audio hardware for the original audio SDK compiled natively.
 *
 * The SDK's AX, AXFX and DSP libraries (lib/, tools/native/overlays/native_audio_sdk_overlay.py) run as they are. Underneath
 * them this file provides what the console's hardware and OS do for them:
 *
 * - interrupts: OSDisableInterrupts/OSEnableInterrupts/OSRestoreInterrupts, the handler table and mask
 *   (__OSSetInterruptHandler, __OSUnmaskInterrupts, __OSMaskInterrupts) and a dispatcher. A pending interrupt
 *   runs on the game thread that holds the scheduler's baton, at a safe point: when that thread enables its
 *   interrupts, at the idle thread's turn and after a retrace wait (fe10_audio_service). While a handler
 *   runs, the scheduler holds its switches (fe10_os_interrupt_begin/end), as the console does not switch
 *   threads inside an interrupt.
 * - AI: the audio interface's DMA from the host clock. AIStartDMA starts a block; each block of `length`
 *   bytes of 16-bit stereo at 32 kHz lasts length / 4 / 32000 s (384 bytes, the AX frame: 3 ms). When a block
 *   ends, the AI interrupt calls the DMA callback, which on the console is raised as the next block starts.
 *   Each ended block goes to the sound output (windows_audio_out.c) as the mixer below wrote it.
 * - DSP: the mailbox, the DSP interrupt and the AX microcode's observable protocol. After a reset the DSP
 *   offers its loader mail (0x8071FEED); the ten boot words of __DSP_boot_task are checked; the task then
 *   reports INIT (0xDCD10000) with an interrupt, which runs __AXDSPInitCallback and ends AXOut.c's wait on
 *   __AXDSPInitFlag. Each frame, the list-size mail (0xBABE0080) and the command list address are taken, the
 *   list is mixed (below), then SYNC (0xDCD10004) and YIELD (0xDCD10002) are reported, each with an
 *   interrupt; the SDK's YIELD handler answers CONTINUE (0xCDD10003) and calls __AXDSPResumeCallback.
 *   The protocol follows previouslevelgames/recharged (src/platform/ax_bootstrap_device.cpp, CC0), read as
 *   documentation; no code is taken from it, and nothing from Dolphin.
 * - Mixing: the command list's address is physical (lib/ogws AX under TARGET_PC, windows_native_memory.c). It
 *   goes through Recharged's native AX mixer (native-port/ax_mixer, CC0): voices decoded from DSP-ADPCM,
 *   resampled with a windowed-sinc filter (not the console's ROM coefficients), enveloped, filtered and mixed;
 *   auxiliary buses, compressor, remote and main outputs written where the DSP writes them. A frame the mixer
 *   refuses stops the program under FE10_AUDIO_STRICT; otherwise its outputs are zeroed and its voices advance
 *   without being read, as the silent stage did: each running parameter block's current address advances by
 *   96 samples times the resampling ratio, in nibbles for DSP-ADPCM, in samples for PCM, and loops or stops at
 *   its end. A frame runs on whichever game thread takes the interrupt; FE10_TRACE_AUDIO lists them every 1000
 *   frames.
 *
 * - OS alarms (OSCreateAlarm, OSSetAlarm, OSSetPeriodicAlarm, ...) for nw4r: due alarms run at the same safe
 *   points, after the interrupts.
 */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>

#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "ax_mixer/fe10_ax_mixer.h"
#include "windows_native_memory.h"

_Noreturn void OSPanic(const char *file, int line, const char *format, ...);
#define PANIC(...) OSPanic(__FILE__, __LINE__, __VA_ARGS__)

void fe10_os_interrupt_begin(void);
void fe10_os_interrupt_end(void);
int fe10_os_is_running_game_thread(void);
void fe10_os_set_safe_point(void (*hook)(void));
void fe10_audio_service(void);

static int trace_audio(void)
{
    static int enabled = -1;
    if (enabled < 0) enabled = getenv("FE10_TRACE_AUDIO") != NULL;
    return enabled;
}
#define TRACE(...) do { if (trace_audio()) { fprintf(stderr, "AUDIO " __VA_ARGS__); fflush(stderr); } } while (0)

/* ---- interrupts ---- */

typedef void (*interrupt_handler)(int16_t interrupt, void *context);

enum { INTERRUPT_DSP_AI = 5, INTERRUPT_DSP_DSP = 7, INTERRUPTS = 32 };
#define INTERRUPT_MASK(n) (1u << (31 - (n)))

static interrupt_handler handlers[INTERRUPTS];
static volatile uint32_t unmasked;
static volatile LONG pending_ai_blocks;
static volatile LONG pending_dsp_causes;
/* The machine state register's EE bit is part of each Wii thread's context: one flag per host thread. */
static _Thread_local int interrupts_off;
static _Thread_local int in_interrupt;
static unsigned char interrupt_context[0x2C8];
static void *current_context = interrupt_context;

static void ai_interrupt(void);
static void ensure_dol_tables(void);
static int alarm_due(void);
static void alarm_fire(void);

static uint32_t raised(void)
{
    uint32_t lines = 0;
    if (pending_ai_blocks > 0) lines |= INTERRUPT_MASK(INTERRUPT_DSP_AI);
    if (pending_dsp_causes > 0) lines |= INTERRUPT_MASK(INTERRUPT_DSP_DSP);
    return lines & unmasked;
}

/* Runs the pending interrupts, the DSP before the AI (as their line numbers rank them), on the running game
 * thread with its interrupts enabled. A handler runs with interrupts disabled and cannot nest. */
static void dispatch(void)
{
    if (interrupts_off || in_interrupt || (!raised() && !alarm_due()) || !fe10_os_is_running_game_thread())
        return;
    in_interrupt = 1;
    interrupts_off = 1;
    fe10_os_interrupt_begin();
    for (int guard = 0; guard < 1024; ++guard) {
        uint32_t lines = raised();
        if (lines & INTERRUPT_MASK(INTERRUPT_DSP_DSP)) {
            if (!handlers[INTERRUPT_DSP_DSP]) PANIC("DSP interrupt without a handler");
            handlers[INTERRUPT_DSP_DSP](INTERRUPT_DSP_DSP, current_context);
        } else if (lines) {
            ai_interrupt();
        } else if (alarm_due()) {
            alarm_fire(); /* the decrementer's exception, after the external interrupts */
        } else {
            break;
        }
    }
    interrupts_off = 0;
    in_interrupt = 0;
    fe10_os_interrupt_end();
}

int OSDisableInterrupts(void)
{
    int previous = !interrupts_off;
    interrupts_off = 1;
    return previous;
}

int OSEnableInterrupts(void)
{
    int previous = !interrupts_off;
    interrupts_off = 0;
    dispatch();
    return previous;
}

int OSRestoreInterrupts(int enable)
{
    int previous = !interrupts_off;
    interrupts_off = !enable;
    if (enable) dispatch();
    return previous;
}

interrupt_handler __OSSetInterruptHandler(int interrupt, interrupt_handler handler)
{
    if (interrupt < 0 || interrupt >= INTERRUPTS) PANIC("interrupt %d out of range", interrupt);
    interrupt_handler previous = handlers[interrupt];
    handlers[interrupt] = handler;
    return previous;
}

interrupt_handler __OSGetInterruptHandler(int interrupt)
{
    return interrupt >= 0 && interrupt < INTERRUPTS ? handlers[interrupt] : NULL;
}

uint32_t __OSUnmaskInterrupts(uint32_t mask)
{
    uint32_t previous = unmasked;
    unmasked |= mask;
    return previous;
}

uint32_t __OSMaskInterrupts(uint32_t mask)
{
    uint32_t previous = unmasked;
    unmasked &= ~mask;
    return previous;
}

/* An interrupt handler switches to a scratch context for the floating-point registers; the host keeps them. */
void OSClearContext(void *context) { (void)context; }
void OSSetCurrentContext(void *context) { current_context = context ? context : interrupt_context; }
void *OSGetCurrentContext(void) { return current_context; }

/* ---- AI ---- */

typedef void (*ai_callback)(void);

static ai_callback dma_callback;
static uintptr_t dma_next_start, dma_start;
static uint32_t dma_next_length, dma_length;
static int dma_playing, ai_initialised;
static int64_t block_started, block_ticks;
static LARGE_INTEGER frequency;
static const uint32_t ai_sample_rate = 32000;

static int64_t now_ticks(void)
{
    LARGE_INTEGER counter;
    if (!frequency.QuadPart) QueryPerformanceFrequency(&frequency);
    QueryPerformanceCounter(&counter);
    return counter.QuadPart;
}

/* 16-bit stereo: four bytes a sample. */
static int64_t ticks_for(uint32_t length)
{
    if (!frequency.QuadPart) QueryPerformanceFrequency(&frequency);
    return (int64_t)length / 4 * frequency.QuadPart / ai_sample_rate;
}

static void latch_block(void)
{
    dma_start = dma_next_start;
    dma_length = dma_next_length;
    block_ticks = ticks_for(dma_length);
}

ai_callback AIRegisterDMACallback(ai_callback callback)
{
    ai_callback previous = dma_callback;
    int enabled = OSDisableInterrupts();
    dma_callback = callback;
    OSRestoreInterrupts(enabled);
    return previous;
}

/* The console keeps the address in 32-byte units and the length in 32-byte blocks. */
void AIInitDMA(void *buffer, uint32_t length)
{
    int enabled = OSDisableInterrupts();
    dma_next_start = (uintptr_t)buffer & ~(uintptr_t)31;
    dma_next_length = length & ~31u;
    OSRestoreInterrupts(enabled);
}

void AIStartDMA(void)
{
    int enabled = OSDisableInterrupts();
    if (!dma_playing) {
        latch_block();
        block_started = now_ticks();
        dma_playing = 1;
        TRACE("AIStartDMA block %u bytes\n", dma_length);
    }
    OSRestoreInterrupts(enabled);
}

void AIStopDMA(void)
{
    dma_playing = 0;
    pending_ai_blocks = 0;
}

uint32_t AIGetDMABytesLeft(void)
{
    if (!dma_playing || !block_ticks) return 0;
    int64_t elapsed = now_ticks() - block_started;
    if (elapsed >= block_ticks) return 0;
    uint32_t left = (uint32_t)((int64_t)dma_length * (block_ticks - elapsed) / block_ticks);
    return left & ~31u;
}

/* The SDK reads back the DMA address register, which holds the block of the last AIInitDMA: in the callback of a
 * block's interrupt, the block queued next rather than the one now playing. A host address does not fit in 32
 * bits; its low 32 bits are what a caller can compare with its own buffers truncated the same way. */
uint32_t AIGetDMAStartAddr(void)
{
    return (uint32_t)dma_next_start;
}

/* The full-width form of AIGetDMAStartAddr, for the THP player (windows_thp_player.h). */
void *fe10_ai_dma_start_buffer(void)
{
    return (void *)dma_next_start;
}

int AICheckInit(void) { return ai_initialised; }

/* AIInit sets 32 kHz for the DSP (AI_DSP_32KHZ is 0). */
uint32_t AIGetDSPSampleRate(void) { return 0; }

void AISetDSPSampleRate(uint32_t rate)
{
    if (rate != 0) PANIC("AISetDSPSampleRate(%u): only 32 kHz is provided", rate);
}

void OSRegisterVersion(const char *version);

void AIInit(void *stack)
{
    (void)stack; /* __AICallbackStackSwitch is not used: callbacks run on the interrupted thread's stack. */
    if (ai_initialised) return;
    OSRegisterVersion("<< RVL_SDK - AI \trelease build: Nov 30 2006 03:26:11 (0x4199_60831) >> (native)");
    dma_callback = NULL;
    dma_playing = 0;
    __OSUnmaskInterrupts(INTERRUPT_MASK(INTERRUPT_DSP_AI));
    fe10_os_set_safe_point(fe10_audio_service);
    ai_initialised = 1;
}

/* The sound output of windows_audio_out.c; links without it (tools/native/checks/check_native_audio.py) get this silent one. */
__attribute__((weak)) void fe10_audio_out_block(const void *block, uint32_t length) { (void)block, (void)length; }

/* The AI interrupt of one finished block: the next block (the last AIInitDMA) starts and the callback runs.
 * The finished block goes out now, after the callback that followed its start could still write into it. */
static void ai_interrupt(void)
{
    InterlockedDecrement(&pending_ai_blocks);
    fe10_audio_out_block((const void *)dma_start, dma_length);
    latch_block();
    if (dma_callback) dma_callback();
}

/* At most this many ended blocks wait for their interrupt; a longer stall (a load, a debugger, interrupts
 * left disabled) drops the rest, as a console under load would underrun rather than catch up.
 * block_started is the start of the first block whose end is not raised yet. */
enum { AI_CATCH_UP_BLOCKS = 8 };

static void ai_poll(void)
{
    if (!dma_playing || !block_ticks) return;
    int64_t elapsed = now_ticks() - block_started;
    if (elapsed < block_ticks) return;
    int64_t blocks = elapsed / block_ticks;
    int64_t room = AI_CATCH_UP_BLOCKS - pending_ai_blocks;
    if (room < 0) room = 0;
    if (blocks > room) {
        block_started += (blocks - room) * block_ticks;
        blocks = room;
    }
    block_started += blocks * block_ticks;
    InterlockedExchangeAdd(&pending_ai_blocks, (LONG)blocks);
}

/* ---- DSP ---- */

enum dsp_phase {
    DSP_HALTED,
    DSP_LOADER_READY,
    DSP_RUNNING,
    DSP_WAITING_CONTINUE,
    DSP_RESET_REQUESTED,
};

enum {
    MAIL_TO_CPU = 0xDCD10000u,
    CAUSE_INIT = 0x0000,
    CAUSE_YIELD = 0x0002,
    CAUSE_SYNC = 0x0004,
    MAIL_LOADER_READY = 0x8071FEEDu,
    MAIL_LIST_SIZE = 0xBABE0080u,
    MAIL_RESUME = 0xCDD10000u,
    MAIL_NEW_UCODE = 0xCDD10001u,
    MAIL_RESET = 0xCDD10002u,
    MAIL_CONTINUE = 0xCDD10003u,
    AX_SAMPLES_PER_FRAME = 96,
    AX_LIST_BYTES = MAIL_LIST_SIZE & 0xFFFF,
};

static const uint32_t boot_commands[5] = {0x80F3A001u, 0x80F3C002u, 0x80F3A002u, 0x80F3B002u, 0x80F3D001u};

static enum dsp_phase dsp_phase = DSP_HALTED;
static uint32_t boot_words[10];
static int boot_count, expecting_list_address;
static uint32_t outbox[8];
static int outbox_first, outbox_used;
static uint64_t dsp_frames;

static void publish(uint32_t mail, int interrupt)
{
    if (outbox_used == (int)(sizeof outbox / sizeof outbox[0])) PANIC("DSP mailbox overflow");
    outbox[(outbox_first + outbox_used++) % 8] = mail;
    if (interrupt) InterlockedIncrement(&pending_dsp_causes);
}

int fe10_dsp_mail_to_dsp_full(void) { return 0; } /* every mail is taken as it is written */
int fe10_dsp_mail_from_dsp_full(void) { return outbox_used > 0; }

uint32_t fe10_dsp_read_mail_from_dsp(void)
{
    if (!outbox_used) PANIC("DSP mailbox read while empty");
    uint32_t mail = outbox[outbox_first];
    outbox_first = (outbox_first + 1) % 8;
    --outbox_used;
    return mail;
}

/* __DSPHandler acknowledges the DSP interrupt before reading the mail. */
void fe10_dsp_acknowledge_interrupt(void)
{
    if (pending_dsp_causes > 0) InterlockedDecrement(&pending_dsp_causes);
}

/* DSPAssertInt asks the running task to yield. This DSP is never busy: each frame is mixed before the next mail,
 * and its YIELD is already reported. */
void fe10_dsp_assert_cpu_interrupt(void) {}

extern uint16_t __AXCompressorTable[0xFC0 / 2];

void fe10_dsp_reset(void)
{
    ensure_dol_tables();
    fe10_dsp_register_static("AXCompressorTable", __AXCompressorTable, sizeof __AXCompressorTable, 0,
                             FE10_DSP_NATIVE_U16);
    outbox_first = outbox_used = 0;
    pending_dsp_causes = 0;
    boot_count = 0;
    expecting_list_address = 0;
    dsp_phase = DSP_LOADER_READY;
    publish(MAIL_LOADER_READY, 0);
    TRACE("DSP reset, loader ready\n");
}

/* Mirrors of the SDK's AXPB fields (lib/ogws/include/revolution/AX/AXPB.h; offsets checked by
 * tools/native/checks/check_native_audio.c against the header). */
enum {
    PB_SIZE = 0x140,
    PB_STATE = 0x10,
    PB_TYPE = 0x12,
    PB_ADDR = 0x6E,
    PB_SRC = 0xA6,
};
const unsigned fe10_axpb_layout[5] = {PB_SIZE, PB_STATE, PB_TYPE, PB_ADDR, PB_SRC};

typedef struct {
    uint16_t loop_flag, format, loop_hi, loop_lo, end_hi, end_lo, current_hi, current_lo;
} pb_addr;
typedef struct {
    uint16_t ratio_hi, ratio_lo, fraction;
} pb_src;

enum { FORMAT_ADPCM = 0, VOICE_RUN = 1, VOICE_STOP = 0 };

void *__AXGetPBs(void);
extern int32_t __AXMaxVoices;

/* Position in samples of a DSP address: ADPCM addresses count nibbles, two of each 16 being the frame header. */
static int64_t sample_of(uint32_t address, int adpcm)
{
    if (!adpcm) return address;
    int64_t nibble = address & 15;
    return (int64_t)(address >> 4) * 14 + (nibble < 2 ? 0 : nibble - 2);
}

static uint32_t address_of(int64_t sample, int adpcm)
{
    if (!adpcm) return (uint32_t)sample;
    return (uint32_t)((sample / 14) * 16 + 2 + sample % 14);
}

uint64_t fe10_audio_voices_stopped, fe10_audio_voices_looped;
uint64_t fe10_audio_frames_mixed, fe10_audio_frames_unmixed, fe10_audio_frames_with_voices;
/* Frames that Recharged's own rule, the DSP memory owned by the thread that started the AX task, would have
 * refused: a frame on another thread while zones registered since that thread's last frame wait to be pinned.
 * The port's rule is the scheduler's baton instead (ax_mixer/platform/dsp_memory.cpp, TARGET_PC). */
uint64_t fe10_audio_frames_owner_rule;

void *OSGetCurrentThread(void);

/* The game threads that ran DSP frames; FE10_TRACE_AUDIO lists them every DSP_TRACE_FRAMES frames. */
enum { DSP_THREADS = 8, DSP_TRACE_FRAMES = 1000 };
typedef struct dsp_thread {
    int used;
    void *thread;
    uint64_t frames, unmixed, owner_rule;
} dsp_thread;
static dsp_thread dsp_threads[DSP_THREADS + 1]; /* the last one gathers the threads beyond DSP_THREADS */
static void *task_thread;
static int task_thread_zones, zones_seen;

static int audio_strict(void)
{
    static int enabled = -1;
    if (enabled < 0) enabled = getenv("FE10_AUDIO_STRICT") != NULL;
    return enabled;
}

/* The first refusal of the mixer and every 1000th go to the log, with the mixer's reason. */
static void mixer_refused(const char *what)
{
    const char *error = fe10_ax_mixer_error();
    if (audio_strict()) PANIC("AX %s not mixed on thread %p: %s", what, OSGetCurrentThread(), error);
    if (fe10_audio_frames_unmixed % 1000 == 0) {
        fprintf(stderr, "AUDIO AX %s not mixed (%llu so far) on thread %p: %s\n", what,
                (unsigned long long)fe10_audio_frames_unmixed + 1, OSGetCurrentThread(), error);
        fflush(stderr);
    }
}

static dsp_thread *dsp_thread_of(void *thread)
{
    for (int i = 0; i < DSP_THREADS; ++i) {
        dsp_thread *entry = &dsp_threads[i];
        if (entry->used && entry->thread == thread) return entry;
        if (!entry->used) {
            entry->used = 1;
            entry->thread = thread;
            TRACE("DSP frame %llu: first frame on thread %p\n", (unsigned long long)dsp_frames, thread);
            return entry;
        }
    }
    return &dsp_threads[DSP_THREADS];
}

static void trace_dsp_threads(void)
{
    if (!trace_audio()) return;
    fprintf(stderr, "AUDIO DSP %llu frames: %llu mixed, %llu not mixed, %llu that Recharged's owner-thread rule "
                    "would refuse\n",
            (unsigned long long)dsp_frames, (unsigned long long)fe10_audio_frames_mixed,
            (unsigned long long)fe10_audio_frames_unmixed, (unsigned long long)fe10_audio_frames_owner_rule);
    for (int i = 0; i <= DSP_THREADS; ++i) {
        const dsp_thread *entry = &dsp_threads[i];
        if (!entry->frames) continue;
        fprintf(stderr, "AUDIO DSP   thread %p%s: %llu frames, %llu not mixed, %llu under the owner-thread rule\n",
                entry->thread, i == DSP_THREADS ? " and others" : entry->thread == task_thread ? " (AX task start)" : "",
                (unsigned long long)entry->frames, (unsigned long long)entry->unmixed,
                (unsigned long long)entry->owner_rule);
    }
    fflush(stderr);
}

/* The thread of each frame, and the zones that frame is the first to see (the mixer pins them before mixing). */
static dsp_thread *account_frame(void)
{
    void *thread = OSGetCurrentThread();
    dsp_thread *entry = dsp_thread_of(thread);
    int zones = fe10_dsp_static_count();
    if (thread == task_thread) {
        task_thread_zones = zones;
    } else if (task_thread_zones < zones) {
        ++entry->owner_rule;
        ++fe10_audio_frames_owner_rule;
    }
    for (; zones_seen < zones; ++zones_seen)
        TRACE("DSP frame %llu on thread %p: zone %s registered since the last frame\n", (unsigned long long)dsp_frames,
              thread, fe10_dsp_static_at(zones_seen).name);
    ++entry->frames;
    return entry;
}

static void advance_voice(unsigned char *pb)
{
    pb_addr addr;
    pb_src src;
    memcpy(&addr, pb + PB_ADDR, sizeof addr);
    memcpy(&src, pb + PB_SRC, sizeof src);
    int adpcm = addr.format == FORMAT_ADPCM;
    uint64_t ratio = (uint64_t)src.ratio_hi << 16 | src.ratio_lo;
    uint64_t step = src.fraction + ratio * AX_SAMPLES_PER_FRAME;
    int64_t position = sample_of((uint32_t)addr.current_hi << 16 | addr.current_lo, adpcm) + (int64_t)(step >> 16);
    int64_t end = sample_of((uint32_t)addr.end_hi << 16 | addr.end_lo, adpcm);
    src.fraction = (uint16_t)step;
    if (position > end) {
        if (addr.loop_flag) {
            int64_t loop = sample_of((uint32_t)addr.loop_hi << 16 | addr.loop_lo, adpcm);
            int64_t length = end - loop + 1;
            position = length > 0 ? loop + (position - end - 1) % length : loop;
            ++fe10_audio_voices_looped;
        } else {
            position = end;
            uint16_t stop = VOICE_STOP;
            memcpy(pb + PB_STATE, &stop, sizeof stop);
            ++fe10_audio_voices_stopped;
        }
    }
    uint32_t current = address_of(position, adpcm);
    addr.current_hi = (uint16_t)(current >> 16);
    addr.current_lo = (uint16_t)current;
    memcpy(pb + PB_ADDR, &addr, sizeof addr);
    memcpy(pb + PB_SRC, &src, sizeof src);
}

static void process_frame(uint32_t list)
{
    dsp_thread *thread = account_frame();
    fe10_ax_mixer_frame_result mixed;
    if (fe10_ax_mixer_frame(list, AX_LIST_BYTES, &mixed) == 0) {
        fe10_audio_voices_looped += mixed.loops;
        fe10_audio_voices_stopped += mixed.stopped;
        if (!fe10_audio_frames_mixed++ || (mixed.active_voices && !fe10_audio_frames_with_voices)) {
            fprintf(stderr, "AUDIO DSP frame %llu mixed: %u voices, %u active, %u auxiliary buses, %u bytes written\n",
                    (unsigned long long)dsp_frames, mixed.voices, mixed.active_voices, mixed.aux_commands,
                    mixed.written_bytes);
            fflush(stderr);
        }
        if (mixed.active_voices) ++fe10_audio_frames_with_voices;
    } else {
        mixer_refused("frame");
        ++fe10_audio_frames_unmixed;
        ++thread->unmixed;
        fe10_ax_mixer_silence(list, AX_LIST_BYTES);
        unsigned char *pbs = __AXGetPBs();
        for (int32_t i = 0; pbs && i < __AXMaxVoices; ++i) {
            unsigned char *pb = pbs + (size_t)i * PB_SIZE;
            uint16_t state;
            memcpy(&state, pb + PB_STATE, sizeof state);
            if (state == VOICE_RUN) advance_voice(pb);
        }
    }
    if (++dsp_frames % DSP_TRACE_FRAMES == 0) trace_dsp_threads();
}

uint64_t fe10_audio_dsp_frames(void) { return dsp_frames; }

void fe10_dsp_send_mail_to_dsp(uint32_t mail)
{
    switch (dsp_phase) {
    case DSP_HALTED:
        PANIC("mail 0x%08X to a DSP that was not reset", mail);
    case DSP_LOADER_READY:
        if (boot_count % 2 == 0 && mail != boot_commands[boot_count / 2])
            PANIC("DSP boot word %d is 0x%08X, not the SDK's 0x%08X", boot_count, mail, boot_commands[boot_count / 2]);
        boot_words[boot_count++] = mail;
        if (boot_count == 10) {
            /* Length 0x2000 and start vector 0x0010: the AX task of FE10 (axDspSlaveLength, axDspInitVector). */
            if (boot_words[5] != 0x2000 || boot_words[9] != 0x0010)
                PANIC("DSP task of %u bytes at vector 0x%X is not the AX task", boot_words[5], boot_words[9]);
            dsp_phase = DSP_RUNNING;
            task_thread = OSGetCurrentThread();
            task_thread_zones = zones_seen = fe10_dsp_static_count();
            if (fe10_ax_mixer_start() != 0) mixer_refused("task start");
            TRACE("DSP booted the AX task on thread %p with %d zones, INIT\n", task_thread, task_thread_zones);
            publish(MAIL_TO_CPU | CAUSE_INIT, 1);
            dispatch();
        }
        return;
    case DSP_RUNNING:
        if (expecting_list_address) {
            expecting_list_address = 0;
            process_frame(mail);
            dsp_phase = DSP_WAITING_CONTINUE;
            publish(MAIL_TO_CPU | CAUSE_SYNC, 1);
            publish(MAIL_TO_CPU | CAUSE_YIELD, 1);
            dispatch();
            return;
        }
        if (mail == MAIL_LIST_SIZE) {
            expecting_list_address = 1;
            return;
        }
        break;
    case DSP_WAITING_CONTINUE:
        if (mail == MAIL_CONTINUE) {
            dsp_phase = DSP_RUNNING;
            return;
        }
        if (mail == MAIL_RESET) {
            dsp_phase = DSP_HALTED;
            return;
        }
        break;
    case DSP_RESET_REQUESTED:
        break;
    }
    PANIC("DSP mail 0x%08X is not provided in phase %d", mail, (int)dsp_phase);
}

/* The task's image: the console's AX microcode, data of the DOL. These are the symbols AXOut.c names, with the
 * values the DOL gives (.sdata 0x804CABF0-0x804CABF4). The image is filled from the user's DOL (below) and
 * kept as the DOL holds it, big-endian DSP words; the port's DSP does not run it. */
unsigned char axDspSlave[0x2000] __attribute__((aligned(32)));
uint16_t axDspInitVector = 0x0010;
uint16_t axDspResumeVector = 0x0037;
uint16_t axDspSlaveLength = 0x2000;

/* The compressor's gain table (AXComp, no source in lib/). AXCL.c only passes its address to the DSP in the
 * command list when the compressor is on; filled from the DOL in host order, and read by the mixer through its
 * DSP zone (registered at the DSP's reset). */
uint16_t __AXCompressorTable[0xFC0 / 2] __attribute__((aligned(32)));

/* AXFX's chorus LFO table (__AXFXGetLfoSinTable at 0x802C2954 returns lbl_80397700, no source in lib/): a
 * half sine period of 128 words, from 0 up to 1 << 24 at index 64, read by AXFXChorusExp.c on the CPU. Filled
 * from the DOL in host order. */
static int32_t lfo_sin_table[128];

/* ---- data of the user's DOL ---- */

/* The tables above are data of the user's DOL, read from it the first time they are needed: the port holds no
 * copy. The DOL is the one dol_data.c checks at startup (FE10_DOL, or main.dol); each block is checked against
 * the SHA-256 of revision 1's bytes, in case this file is used without dol_data.c (tools/native/checks/check_native_audio.py).
 * Without a readable DOL the tables stay at zero (a trace says so): the mixer's compressor then scales a loud
 * frame by zero. Wrong bytes stop the program. Words are big-endian in the DOL. */
typedef struct dol_block {
    uint32_t address;
    void *storage;
    uint32_t size;
    uint32_t word; /* 1: bytes kept as they are; 2, 4: big-endian words turned to host order */
    const char *sha256;
} dol_block;

static const dol_block dol_blocks[] = {
    {0x80395560, axDspSlave, sizeof axDspSlave, 1,
     "329e87afe881d4b571c74ac952c599eeab8ec6782748565c8fd15551c04bea24"},
    {0x803945A0, __AXCompressorTable, sizeof __AXCompressorTable, 2,
     "bf532621d4b5a8cceed4ac2f69ab82cf6414cfc5041480ebbb3e16c4c8525bbc"},
    {0x80397700, lfo_sin_table, sizeof lfo_sin_table, 4,
     "bacebc9d9feec9876c133e46aacbd39caa64d2834b146de1dead2bd7bf8f4024"},
};

static int dol_tables_loaded;

static uint32_t be32(const unsigned char *p)
{
    return (uint32_t)p[0] << 24 | (uint32_t)p[1] << 16 | (uint32_t)p[2] << 8 | p[3];
}

/* bcrypt.dll is loaded at run time: the probe and the port's link do not all name -lbcrypt. */
static int sha256_hex(const void *data, uint32_t size, char hex[65])
{
    typedef LONG(WINAPI * open_fn)(void **, LPCWSTR, LPCWSTR, ULONG);
    typedef LONG(WINAPI * hash_fn)(void *, PUCHAR, ULONG, PUCHAR, ULONG, PUCHAR, ULONG);
    typedef LONG(WINAPI * close_fn)(void *, ULONG);
    HMODULE bcrypt = LoadLibraryW(L"bcrypt.dll");
    if (!bcrypt) return 0;
    open_fn open = (open_fn)(void *)GetProcAddress(bcrypt, "BCryptOpenAlgorithmProvider");
    hash_fn hash = (hash_fn)(void *)GetProcAddress(bcrypt, "BCryptHash");
    close_fn close = (close_fn)(void *)GetProcAddress(bcrypt, "BCryptCloseAlgorithmProvider");
    void *algorithm = NULL;
    unsigned char digest[32];
    int ok = open && hash && close && open(&algorithm, L"SHA256", NULL, 0) >= 0;
    if (ok) {
        ok = hash(algorithm, NULL, 0, (PUCHAR)data, size, digest, sizeof digest) >= 0;
        close(algorithm, 0);
    }
    FreeLibrary(bcrypt);
    for (int i = 0; ok && i < 32; ++i) sprintf(hex + 2 * i, "%02x", digest[i]);
    return ok;
}

static int read_dol_block(FILE *file, const unsigned char header[0xE4], const dol_block *block, unsigned char *bytes)
{
    for (int section = 0; section < 18; ++section) {
        uint32_t offset = be32(header + 4 * section);
        uint32_t address = be32(header + 0x48 + 4 * section);
        uint32_t size = be32(header + 0x90 + 4 * section);
        if (size && address <= block->address && block->address + block->size <= address + size) {
            return fseek(file, (long)(offset + block->address - address), SEEK_SET) == 0 &&
                   fread(bytes, 1, block->size, file) == block->size;
        }
    }
    return 0;
}

static BOOL CALLBACK load_dol_tables(PINIT_ONCE once, void *parameter, void **context)
{
    (void)once, (void)parameter, (void)context;
    const wchar_t *path = _wgetenv(L"FE10_DOL");
    if (!path || !*path) path = L"main.dol";
    FILE *file = _wfopen(path, L"rb");
    unsigned char header[0xE4];
    if (!file || fread(header, 1, sizeof header, file) != sizeof header) {
        if (file) fclose(file);
        TRACE("no readable DOL (%ls): the AX microcode and tables stay at zero\n", path);
        return TRUE;
    }
    for (size_t i = 0; i < sizeof dol_blocks / sizeof dol_blocks[0]; ++i) {
        const dol_block *block = &dol_blocks[i];
        unsigned char *bytes = malloc(block->size);
        char hex[65];
        if (!bytes || !read_dol_block(file, header, block, bytes))
            PANIC("the DOL has no %u bytes at 0x%08X", block->size, block->address);
        if (!sha256_hex(bytes, block->size, hex)) PANIC("SHA-256 not available");
        if (strcmp(hex, block->sha256) != 0)
            PANIC("DOL data at 0x%08X is not revision 1's (SHA-256 %s)", block->address, hex);
        unsigned char *out = block->storage;
        for (uint32_t at = 0; at < block->size; at += block->word) {
            for (uint32_t byte = 0; byte < block->word; ++byte) out[at + byte] = bytes[at + block->word - 1 - byte];
        }
        free(bytes);
    }
    fclose(file);
    dol_tables_loaded = 1;
    TRACE("AX microcode, compressor and chorus LFO tables read from the DOL\n");
    return TRUE;
}

static void ensure_dol_tables(void)
{
    static INIT_ONCE once = INIT_ONCE_STATIC_INIT;
    InitOnceExecuteOnce(&once, load_dol_tables, NULL, NULL);
}

int fe10_audio_dol_tables_loaded(void)
{
    ensure_dol_tables();
    return dol_tables_loaded;
}

int32_t *__AXFXGetLfoSinTable(void)
{
    ensure_dol_tables();
    return lfo_sin_table;
}

/* ---- OS alarms ---- */

/* The SDK's alarms (OSAlarm.c) for nw4r's remote speakers (RemoteSpeakerManager's periodic alarm,
 * RemoteSpeaker's continue and interval alarms). The console fires them from the decrementer exception; here
 * a due alarm runs at the same safe points as the interrupts, after them, interrupts disabled. Times are the
 * OS time base (OSGetTime). The game's own display alarm stays the Aurora bridge's (fn_80317974/fn_80317BD4).
 * The record is OSAlarm of the SDK headers at host size: handler, tag, fire time, links, period, start, user
 * data, in that order. */
typedef struct os_alarm os_alarm;
typedef void (*alarm_handler)(os_alarm *alarm, void *context);
struct os_alarm {
    alarm_handler handler;
    uint32_t tag;
    int64_t fire;
    os_alarm *prev;
    os_alarm *next;
    int64_t period;
    int64_t start;
    void *user_data;
};
_Static_assert(sizeof(os_alarm) == 0x40, "OSAlarm at host size");

int64_t OSGetTime(void);

static os_alarm *alarm_head;

static void alarm_unlink(os_alarm *alarm)
{
    if (alarm->prev) alarm->prev->next = alarm->next;
    else if (alarm_head == alarm) alarm_head = alarm->next;
    if (alarm->next) alarm->next->prev = alarm->prev;
    alarm->prev = alarm->next = NULL;
}

static void alarm_insert(os_alarm *alarm, int64_t now)
{
    if (alarm->period > 0 && alarm->start < now) /* the next period after now, as OSAlarm.c computes it */
        alarm->fire = alarm->start + ((now - alarm->start) / alarm->period + 1) * alarm->period;
    os_alarm **link = &alarm_head, *previous = NULL;
    while (*link && (*link)->fire <= alarm->fire) {
        previous = *link;
        link = &(*link)->next;
    }
    alarm->prev = previous;
    alarm->next = *link;
    if (*link) (*link)->prev = alarm;
    *link = alarm;
    fe10_os_set_safe_point(fe10_audio_service);
}

static int alarm_due(void) { return alarm_head && alarm_head->fire <= OSGetTime(); }

static void alarm_fire(void)
{
    os_alarm *alarm = alarm_head;
    alarm_handler handler = alarm->handler;
    alarm_unlink(alarm);
    if (alarm->period > 0) alarm_insert(alarm, OSGetTime());
    else alarm->handler = NULL;
    if (handler) handler(alarm, current_context);
}

static int linked(const os_alarm *alarm) { return alarm->prev || alarm_head == alarm; }

void OSCreateAlarm(os_alarm *alarm)
{
    alarm->handler = NULL;
    alarm->tag = 0;
    alarm->prev = alarm->next = NULL;
}

void OSCancelAlarm(os_alarm *alarm)
{
    if (alarm->handler && linked(alarm)) alarm_unlink(alarm);
    alarm->handler = NULL;
}

void OSSetAlarm(os_alarm *alarm, int64_t ticks, alarm_handler handler)
{
    if (linked(alarm)) alarm_unlink(alarm);
    alarm->handler = handler;
    alarm->period = 0;
    alarm->start = 0;
    alarm->fire = OSGetTime() + ticks;
    alarm_insert(alarm, alarm->fire);
}

void OSSetPeriodicAlarm(os_alarm *alarm, int64_t start, int64_t period, alarm_handler handler)
{
    if (period <= 0) PANIC("periodic alarm with a period of %lld ticks", (long long)period);
    if (linked(alarm)) alarm_unlink(alarm);
    alarm->handler = handler;
    alarm->period = period;
    alarm->start = start;
    alarm->fire = start;
    alarm_insert(alarm, OSGetTime());
}

void OSSetAlarmTag(os_alarm *alarm, uint32_t tag) { alarm->tag = tag; }
void OSSetAlarmUserData(os_alarm *alarm, void *data) { alarm->user_data = data; }
void *OSGetAlarmUserData(const os_alarm *alarm) { return alarm->user_data; }

/* ---- safe points ---- */

/* Called by the game threads where the console could take an interrupt: the idle thread's turn and the end
 * of a retrace wait. Raises the AI blocks that ended since the last call and runs what is pending. */
void fe10_audio_service(void)
{
    if (ai_initialised) ai_poll();
    dispatch();
}
