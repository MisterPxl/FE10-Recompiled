/* Probe of the audio stage: the original SDK's AX (compiled for x64 with the port overlay) on the port's AI, DSP,
 * mixer and interrupts (native-port/windows_audio.c, native-port/ax_mixer, windows_native_memory.c), driven from
 * the main thread's safe points. Built and run by check_native_audio.py with the SDK headers and the overlay of a
 * native compile. */
#include <revolution/AX.h>
#include <revolution/OS.h>
#include <stddef.h>

int printf(const char *, ...);
int fflush(void *);
int strcmp(const char *, const char *);
unsigned long __stdcall GetTickCount(void);
void __stdcall Sleep(unsigned long);

void fe10_os_safe_point(void);
unsigned long long fe10_audio_dsp_frames(void);
extern unsigned long long fe10_audio_voices_stopped, fe10_audio_voices_looped;
extern const unsigned fe10_axpb_layout[5];
void AIInit(void *stack);
int fe10_audio_dol_tables_loaded(void);
s32 *__AXFXGetLfoSinTable(void);
extern u16 __AXCompressorTable[];
char *getenv(const char *);
extern unsigned long long fe10_audio_frames_mixed, fe10_audio_frames_unmixed, fe10_audio_frames_owner_rule;
const char *fe10_ax_mixer_error(void);
int fe10_dsp_static_count(void); /* fe10_dsp_register_static: OSAddress.h under TARGET_PC */
/* OSCreateThread, OSResumeThread and OSJoinThread of windows_threads.c, under their names in the DOL. */
int fn_8031FC48(void *thread, void *(*entry)(void *), void *argument, void *stack_top, unsigned int stack_size,
                int priority, unsigned short attributes);
int fn_803202B0(void *thread);
int fn_80320170(void *thread, void **value);
/* windows_arenas.c answers the archive word (0x90000000 + offset), where the SDK header says void*. */
unsigned int mem2_arena_lo(void) __asm__("OSGetMEM2ArenaLo");
void *fe10_native_archive_decode(unsigned int address);

static int failures;
#define CHECK(c, ...) do { if (!(c)) { ++failures; printf("FAIL %s:%d: ", __FILE__, __LINE__); printf(__VA_ARGS__); printf("\n"); } } while (0)

/* The AX user callback runs once per frame. It also notes the frame in which a watched voice stopped,
 * since the probe's own polling (GetTickCount, about 15 ms a tick) sees it several frames late. */
static volatile int user_frames;
static AXVPB *watched;
static unsigned long long stop_frame;
/* The game threads of the threads case, and the frames each ran (the last slot: any other thread). */
enum { PROBE_THREADS = 2 };
static void *probe_threads[PROBE_THREADS];
static unsigned long long frames_by_thread[PROBE_THREADS + 1];
static volatile int counting_threads;
static void user_frame(void)
{
    ++user_frames;
    if (watched && !stop_frame && watched->pb.state != AX_VOICE_RUN) stop_frame = fe10_audio_dsp_frames();
    if (counting_threads) {
        void *thread = OSGetCurrentThread();
        int slot = 0;
        while (slot < PROBE_THREADS && probe_threads[slot] != thread) ++slot;
        ++frames_by_thread[slot];
    }
}

static void run_for(unsigned long ms)
{
    unsigned long start = GetTickCount();
    while (GetTickCount() - start < ms) {
        fe10_os_safe_point();
        Sleep(0);
    }
}

/* Safe points until `count` more DSP frames ran, or a second passed. */
static void run_frames(unsigned long long count)
{
    unsigned long long target = fe10_audio_dsp_frames() + count;
    unsigned long start = GetTickCount();
    while (fe10_audio_dsp_frames() < target && GetTickCount() - start < 1000) {
        fe10_os_safe_point();
        Sleep(0);
    }
}

static unsigned address(const AXPB *pb)
{
    return (unsigned)pb->addr.currentAddressHi << 16 | pb->addr.currentAddressLo;
}

static int marker;
static void voice_dropped(void *vpb) { (void)vpb; }

/* The AI's finished blocks (the strong definition replaces windows_audio.c's weak one): 96 stereo samples of
 * 16 bits each, as the DSP wrote them in the AX output buffer. */
enum { CAPTURE_BLOCKS = 64, FRAME_SAMPLES = 96 };
static short captured[CAPTURE_BLOCKS][2 * FRAME_SAMPLES];
static volatile int capturing, captured_count;
void fe10_audio_out_block(const void *block, unsigned int length)
{
    if (!capturing || length != sizeof captured[0] || captured_count == CAPTURE_BLOCKS) return;
    __builtin_memcpy(captured[captured_count++], block, sizeof captured[0]);
}

/* The test voice: 47 DSP-ADPCM frames (658 samples, ending inside the seventh AX frame) of pseudo-random nibbles,
 * each frame with its own predictor and scale, decoded here with the DSP-ADPCM equation (Q11 coefficients,
 * rounding, 16-bit saturation). */
enum { TEST_FRAMES = 47, TEST_SAMPLES = TEST_FRAMES * 14, TEST_DELAY = 2 };
static const s16 test_coefficients[8][2] = {
    {0, 0}, {2048, 0}, {3600, -1700}, {1024, 512}, {1800, -600}, {0, 0}, {0, 0}, {0, 0},
};
static unsigned char test_data[TEST_FRAMES * 8 + 8];
static int test_samples[TEST_SAMPLES];

static void make_test_voice(void)
{
    unsigned seed = 0x1234567u;
    int history1 = 0, history2 = 0;
    for (int frame = 0; frame < TEST_FRAMES; ++frame) {
        seed = seed * 1103515245u + 12345u;
        int predictor = (int)(seed >> 16) % 5, scale = 5 + (int)(seed >> 24) % 5;
        unsigned char *bytes = test_data + frame * 8;
        bytes[0] = (unsigned char)(predictor << 4 | scale);
        for (int i = 0; i < 14; ++i) {
            seed = seed * 1103515245u + 12345u;
            int nibble = (int)(seed >> 20) & 15;
            if (i % 2 == 0) bytes[1 + i / 2] = (unsigned char)(nibble << 4);
            else bytes[1 + i / 2] |= (unsigned char)nibble;
            int residual = nibble < 8 ? nibble : nibble - 16;
            long long value = ((long long)residual * (1 << scale) * 2048 + test_coefficients[predictor][0] * history1 +
                               test_coefficients[predictor][1] * history2 + 1024) >> 11;
            int sample = value > 32767 ? 32767 : value < -32768 ? -32768 : (int)value;
            history2 = history1;
            history1 = sample;
            test_samples[frame * 14 + i] = sample;
        }
    }
}

/* The output the voice should give with a ratio of 1, the 16 kHz filter bank, an envelope of 1, a left volume
 * of 1 and a right one of 1/2: each decoded sample, TEST_DELAY samples later (the filter's interpolation centre
 * is its second history sample, platform/ax_native_filter.h). The AX frame in which the voice ends runs to its
 * end on zeros; the voice is stopped for the next frames, which leaves the rest of its filter history unplayed. */
static int expected(int j, int right)
{
    int k = j - TEST_DELAY;
    int last_frame_end = ((TEST_SAMPLES - 1) / FRAME_SAMPLES + 1) * FRAME_SAMPLES;
    int sample = k >= 0 && k < TEST_SAMPLES && j < last_frame_end ? test_samples[k] : 0;
    return right ? (sample >= 0 ? sample / 2 : -((-sample + 1) / 2)) : sample;
}

static int captured_sample(int index, int right)
{
    return captured[index / FRAME_SAMPLES][2 * (index % FRAME_SAMPLES) + (right ? 0 : 1)];
}

/* The largest difference between the captured stream from `start` and the expected one, over the voice and the
 * frame after it. */
static int worst_at;
static int stream_error(int start, int right)
{
    int worst = 0;
    for (int j = 0; j < TEST_SAMPLES + TEST_DELAY + FRAME_SAMPLES; ++j) {
        if (start + j >= captured_count * FRAME_SAMPLES) return 1 << 30;
        int difference = captured_sample(start + j, right) - expected(j, right);
        if (difference < 0) difference = -difference;
        if (difference > worst) worst = difference, worst_at = j;
    }
    return worst;
}

/* A voice of the test samples at `physical`, set up but not started: four taps, the 16 kHz bank, ratio 1, left
 * volume 1, right volume 1/2, envelope 1. */
static AXVPB *test_voice(unsigned physical)
{
    AXVPB *voice = AXAcquireVoice(15, voice_dropped, (uintptr_t)&marker);
    CHECK(voice != NULL, "AXAcquireVoice failed");
    if (!voice) return NULL;
    unsigned pb_physical = (unsigned)voice->pb.currHi << 16 | voice->pb.currLo;
    CHECK(pb_physical >= 0x14000000, "parameter block at physical 0x%08X, not after MEM2", pb_physical);
    unsigned base = physical * 2, end = base + (TEST_FRAMES - 1) * 16 + 15;
    AXPBADDR addr = {0};
    addr.loopFlag = 0;
    addr.format = AX_SAMPLE_FORMAT_DSP_ADPCM;
    addr.loopAddressHi = (u16)(base >> 16);
    addr.loopAddressLo = (u16)base;
    addr.endAddressHi = (u16)(end >> 16);
    addr.endAddressLo = (u16)end;
    addr.currentAddressHi = (u16)((base + 2) >> 16);
    addr.currentAddressLo = (u16)(base + 2);
    AXSetVoiceAddr(voice, &addr);
    for (int i = 0; i < 8; ++i) {
        voice->pb.adpcm.a[i][0] = (u16)test_coefficients[i][0];
        voice->pb.adpcm.a[i][1] = (u16)test_coefficients[i][1];
    }
    voice->pb.adpcm.gain = 0;
    voice->pb.adpcm.pred_scale = test_data[0];
    voice->pb.adpcm.yn1 = voice->pb.adpcm.yn2 = 0;
    voice->pb.srcSelect = 0;  /* four taps */
    voice->pb.coefSelect = 2; /* the 16 kHz bank */
    voice->pb.src.ratioHi = 1;
    voice->pb.src.ratioLo = 0;
    voice->pb.src.currentAddressFrac = 0;
    for (int i = 0; i < 4; ++i) voice->pb.src.last_samples[i] = 0;
    voice->pb.mixerCtrl = AX_MIXER_CTRL_L | AX_MIXER_CTRL_R;
    __builtin_memset(&voice->pb.mix, 0, sizeof voice->pb.mix);
    voice->pb.mix.vL = 0x8000;
    voice->pb.mix.vR = 0x4000;
    voice->pb.ve.currentVolume = 0x8000;
    voice->pb.ve.currentDelta = 0;
    __builtin_memset(&voice->pb.dpop, 0, sizeof voice->pb.dpop);
    voice->sync |= AX_PBSYNC_SELECT | AX_PBSYNC_MIXER_CTRL | AX_PBSYNC_MIX | AX_PBSYNC_VE | AX_PBSYNC_DPOP |
                   AX_PBSYNC_SRC | AX_PBSYNC_ADPCM;
    return voice;
}

static void main_turn(void) { run_for(1); }

/* Starts `voice`, captures 24 AI blocks with `turn` between checks, and compares them with the reference. */
static void play_and_compare(const char *what, AXVPB *voice, void (*turn)(void))
{
    unsigned long long mixed_before = fe10_audio_frames_mixed, unmixed_before = fe10_audio_frames_unmixed;
    unsigned long long stopped = fe10_audio_voices_stopped;
    captured_count = 0;
    capturing = 1;
    AXSetVoiceState(voice, AX_VOICE_RUN);
    for (int i = 0; i < 400 && captured_count < 24; ++i) turn();
    capturing = 0;
    printf("%s: %d blocks captured, %llu frames mixed, %llu not mixed, state %u\n", what, captured_count,
           fe10_audio_frames_mixed - mixed_before, fe10_audio_frames_unmixed - unmixed_before, voice->pb.state);
    CHECK(fe10_audio_frames_unmixed == unmixed_before, "%s: frames not mixed: %s", what, fe10_ax_mixer_error());
    CHECK(voice->pb.state == AX_VOICE_STOP && fe10_audio_voices_stopped == stopped + 1, "%s did not stop at its end",
          what);
    /* The voice starts at a frame boundary, within the first frames captured. */
    int best = -1, best_left = 1 << 30, best_right = 1 << 30;
    for (int start = 0; start <= 6 * FRAME_SAMPLES; start += FRAME_SAMPLES) {
        int left = stream_error(start, 0), right = stream_error(start, 1);
        if (left + right < best_left + best_right) best = start, best_left = left, best_right = right;
    }
    int silent_before = 1;
    for (int j = 0; j < best; ++j) silent_before &= captured_sample(j, 0) == 0 && captured_sample(j, 1) == 0;
    int energy = 0;
    for (int j = 0; j < TEST_SAMPLES; ++j) energy |= captured_sample(best + j, 0) != 0;
    printf("%s from sample %d: largest difference %d left, %d right (tolerance 3); "
           "first samples L %d %d %d %d, expected %d %d %d %d\n", what, best, best_left, best_right,
           captured_sample(best + 2, 0), captured_sample(best + 3, 0), captured_sample(best + 4, 0),
           captured_sample(best + 5, 0), expected(2, 0), expected(3, 0), expected(4, 0), expected(5, 0));
    if (best >= 0 && stream_error(best, 0) > 3) {
        int at = worst_at;
        printf("largest left difference at voice sample %d:", at);
        for (int j = at - 3; j <= at + 3; ++j)
            if (j >= 0) printf(" [%d] %d/%d", j, captured_sample(best + j, 0), expected(j, 0));
        printf("\n");
    }
    CHECK(energy, "%s is silent", what);
    CHECK(silent_before, "output before %s is not silent", what);
    CHECK(best_left <= 3 && best_right <= 3, "%s differs from the reference by %d (left) and %d (right)", what,
          best_left, best_right);
}

/* The threads case. In the game, the DSP's frames run on whichever game thread holds the scheduler's baton at a
 * safe point. Here two game threads of the main thread's priority take them in turn, TURN_FRAMES frames each: the
 * main thread, which started the AX task, and a worker. The worker registers a DSP zone holding the test voice's
 * samples and runs the next frames itself, so the mixer pins that zone on a thread other than the one that
 * started the task (Recharged's owner rule would refuse these frames); the voice then plays across turns of
 * both threads. */
enum { TURN_FRAMES = 2, MAIN_PRIORITY = 16 };
static _Alignas(32) unsigned char worker_samples[sizeof test_data];
static unsigned char worker_record[0x318];
static volatile int worker_done, worker_turns;
static unsigned worker_physical;

static void *worker(void *argument)
{
    (void)argument;
    worker_physical = fe10_dsp_register_static("ProbeWorkerSamples", worker_samples, sizeof worker_samples, 0,
                                               FE10_DSP_RAW_BYTES);
    while (!worker_done) {
        run_frames(TURN_FRAMES);
        ++worker_turns;
        OSYieldThread();
    }
    return NULL;
}

static void threads_turn(void)
{
    run_frames(TURN_FRAMES);
    OSYieldThread();
}

static void threads_case(void)
{
    make_test_voice();
    __builtin_memcpy(worker_samples, test_data, sizeof test_data);
    probe_threads[0] = OSGetCurrentThread();
    probe_threads[1] = worker_record;
    for (int i = 0; i <= PROBE_THREADS; ++i) frames_by_thread[i] = 0;
    unsigned long long unmixed = fe10_audio_frames_unmixed, owner_rule = fe10_audio_frames_owner_rule;
    counting_threads = 1;
    CHECK(fn_8031FC48(worker_record, worker, NULL, NULL, 0, MAIN_PRIORITY, 0), "OSCreateThread failed");
    fn_803202B0(worker_record); /* of the same priority: it waits for the main thread to yield */
    CHECK(frames_by_thread[1] == 0, "the worker ran before the main thread yielded");
    OSYieldThread();
    unsigned long long worker_first = frames_by_thread[1];
    printf("threads: the worker registered its zone at physical 0x%08X and ran %llu frames\n", worker_physical,
           worker_first);
    CHECK(worker_physical >= 0x14000000, "worker zone at physical 0x%08X, not after MEM2", worker_physical);
    CHECK(worker_first >= TURN_FRAMES, "the worker ran %llu frames in its first turn", worker_first);
    AXVPB *voice = test_voice(worker_physical);
    if (voice) {
        play_and_compare("voice of the worker's zone, both threads in turn", voice, threads_turn);
        AXFreeVoice(voice);
    }
    worker_done = 1;
    OSYieldThread();
    CHECK(fn_80320170(worker_record, NULL), "OSJoinThread failed");
    counting_threads = 0;
    printf("threads: %llu frames on the main thread, %llu on the worker (%d turns), %llu on other threads; "
           "%llu not mixed; %llu that Recharged's owner-thread rule would refuse\n", frames_by_thread[0], frames_by_thread[1],
           worker_turns, frames_by_thread[2], fe10_audio_frames_unmixed - unmixed,
           fe10_audio_frames_owner_rule - owner_rule);
    CHECK(frames_by_thread[0] > 0 && frames_by_thread[1] > worker_first, "frames not run by both threads in turn");
    CHECK(frames_by_thread[2] == 0, "%llu frames on another thread", frames_by_thread[2]);
    CHECK(fe10_audio_frames_unmixed == unmixed, "%llu frames not mixed: %s", fe10_audio_frames_unmixed - unmixed,
          fe10_ax_mixer_error());
    CHECK(fe10_audio_frames_owner_rule > owner_rule, "no frame met the owner-thread rule: the case does not test it");
}

int main(int argc, char **argv)
{
    CHECK(sizeof(AXPB) == fe10_axpb_layout[0], "sizeof(AXPB) %u, native mirror %u", (unsigned)sizeof(AXPB), fe10_axpb_layout[0]);
    CHECK(offsetof(AXPB, state) == fe10_axpb_layout[1], "AXPB.state at 0x%x", (unsigned)offsetof(AXPB, state));
    CHECK(offsetof(AXPB, type) == fe10_axpb_layout[2], "AXPB.type at 0x%x", (unsigned)offsetof(AXPB, type));
    CHECK(offsetof(AXPB, addr) == fe10_axpb_layout[3], "AXPB.addr at 0x%x", (unsigned)offsetof(AXPB, addr));
    CHECK(offsetof(AXPB, src) == fe10_axpb_layout[4], "AXPB.src at 0x%x", (unsigned)offsetof(AXPB, src));

    /* With a DOL (FE10_DOL), the microcode and tables come from it, each checked by SHA-256 when read. The
     * chorus LFO table in host order is half a sine period: 0, rising to 1 << 24 at index 64. */
    if (getenv("FE10_DOL")) {
        CHECK(fe10_audio_dol_tables_loaded(), "AX tables not read from the DOL");
        const s32 *lfo = __AXFXGetLfoSinTable();
        int rising = 1;
        for (int i = 0; i < 64; ++i) rising &= lfo[i] < lfo[i + 1];
        CHECK(lfo[0] == 0 && lfo[64] == 1 << 24 && rising && lfo[63] == lfo[65], "LFO table %d %d %d", (int)lfo[0], (int)lfo[64], rising);
        CHECK(__AXCompressorTable[0] != 0, "compressor table at zero");
        printf("AX microcode and tables read from the DOL\n");
    } else {
        printf("no FE10_DOL: AX microcode and tables not checked\n");
    }

    /* fn_8024CF54 calls AIInit(0) then AXInit(). AXInit returns only once the DSP reported INIT. */
    AIInit(NULL);
    AXInit();
    CHECK(AXIsInit(), "AXInit did not finish");
    CHECK(AXGetMaxVoices() == 96, "AXGetMaxVoices %d", (int)AXGetMaxVoices());
    printf("AXInit returned, DSP frames so far %llu\n", fe10_audio_dsp_frames());

    AXRegisterCallback(user_frame);
    /* check_native_audio.py also runs the threads case alone under FE10_AUDIO_STRICT, where a refused frame stops
     * the program: the PCM voice below is refused by design. */
    if (argc == 2 && !strcmp(argv[1], "threads")) {
        printf("threads case alone, FE10_AUDIO_STRICT %s\n", getenv("FE10_AUDIO_STRICT") ? "set" : "not set");
        CHECK(getenv("FE10_AUDIO_STRICT") != NULL, "the threads case alone runs under FE10_AUDIO_STRICT");
        threads_case();
        goto done;
    }

    /* Frames come every 3 ms (96 samples at 32 kHz): about 66 in 200 ms, at most 8 at one safe point. */
    unsigned long long before = fe10_audio_dsp_frames();
    unsigned long start = GetTickCount();
    run_for(200);
    unsigned long elapsed = GetTickCount() - start;
    unsigned long long frames = fe10_audio_dsp_frames() - before;
    printf("%llu DSP frames and %d user frame callbacks in %lu ms\n", frames, user_frames, elapsed);
    CHECK(frames >= elapsed / 3 * 7 / 10 && frames <= elapsed / 3 + 9, "frame cadence %llu in %lu ms", frames, elapsed);
    CHECK((unsigned long long)user_frames == frames, "user callbacks %d, frames %llu", user_frames, frames);

    /* Disabled interrupts hold the frames; enabling them delivers the stall's frames: 40 ms is 13 blocks, of
     * which at most 8 wait (the rest are dropped). */
    int enabled = OSDisableInterrupts();
    before = fe10_audio_dsp_frames();
    run_for(40);
    CHECK(fe10_audio_dsp_frames() == before, "frames while interrupts were disabled");
    OSRestoreInterrupts(enabled);
    frames = fe10_audio_dsp_frames() - before;
    printf("%llu frames delivered when interrupts were enabled again after 40 ms\n", frames);
    CHECK(frames >= 1 && frames <= 8, "frames after the stall: %llu", frames);
    fe10_os_safe_point();
    frames = fe10_audio_dsp_frames() - before;
    CHECK(frames <= 9, "frames after the stall and one safe point: %llu", frames);

    /* A PCM16 voice of 1000 samples at ratio 1 plays for about 11 frames, then stops. */
    AXVPB *voice = AXAcquireVoice(15, voice_dropped, (uintptr_t)&marker);
    CHECK(voice != NULL, "AXAcquireVoice failed");
    if (!voice) goto done;
    CHECK(voice->userContext == (uintptr_t)&marker, "user context truncated");
    AXPBADDR addr = {0};
    addr.loopFlag = 0;
    addr.format = AX_SAMPLE_FORMAT_PCM_S16;
    addr.endAddressLo = 999;
    AXSetVoiceAddr(voice, &addr);
    voice->pb.src.ratioHi = 1;
    voice->pb.src.ratioLo = 0;
    voice->sync |= AX_PBSYNC_SRC_RATIO;
    AXSetVoiceState(voice, AX_VOICE_RUN);
    unsigned long long stopped = fe10_audio_voices_stopped;
    unsigned long long unmixed = fe10_audio_frames_unmixed;
    before = fe10_audio_dsp_frames();
    stop_frame = 0;
    watched = voice;
    unsigned last = 0, advanced = 0;
    for (int i = 0; i < 400 && voice->pb.state == AX_VOICE_RUN; ++i) {
        run_for(1);
        if (address(&voice->pb) > last) { ++advanced; last = address(&voice->pb); }
    }
    watched = NULL;
    frames = stop_frame - before;
    printf("PCM voice stopped after %llu frames at sample %u (%u advances seen)\n", frames, address(&voice->pb), advanced);
    CHECK(voice->pb.state == AX_VOICE_STOP, "PCM voice still running");
    CHECK(fe10_audio_voices_stopped == stopped + 1, "stop count");
    /* 1000 samples are 10.4 frames of 96; AX hands a new state to the DSP with the next command list. */
    CHECK(stop_frame && frames >= 10 && frames <= 13, "PCM voice played %llu frames", frames);
    CHECK(address(&voice->pb) == 999, "PCM voice stopped at %u", address(&voice->pb));
    CHECK(advanced >= 2, "PCM voice position seen moving only %u times", advanced);
    /* The mixer takes DSP-ADPCM only (FE10's sound files are all DSP-ADPCM): these frames went the silent way. */
    printf("PCM voice: %llu frames not mixed (%s)\n", fe10_audio_frames_unmixed - unmixed, fe10_ax_mixer_error());
    CHECK(fe10_audio_frames_unmixed > unmixed, "a PCM voice was mixed");

    /* A looping ADPCM voice: nibble addresses, two header nibbles in each 16; 14 frames of 8 bytes = 196
     * samples, from nibble 2 to nibble 16*13+15 = 223, looping at nibble 2*16+2 = 34 (sample 28). */
    addr.loopFlag = 1;
    addr.format = AX_SAMPLE_FORMAT_DSP_ADPCM;
    addr.loopAddressHi = 0;
    addr.loopAddressLo = 34;
    addr.endAddressLo = 223;
    addr.currentAddressHi = 0;
    addr.currentAddressLo = 2;
    AXSetVoiceAddr(voice, &addr);
    AXSetVoiceState(voice, AX_VOICE_RUN);
    unsigned long long looped = fe10_audio_voices_looped;
    unmixed = fe10_audio_frames_unmixed;
    int inside = 1;
    for (int i = 0; i < 60; ++i) {
        run_for(1);
        unsigned a = address(&voice->pb);
        if (a < 2 || a > 223 || (a & 15) < 2) inside = 0;
    }
    printf("ADPCM voice: %llu loops, state %u, nibble %u, %llu frames not mixed\n", fe10_audio_voices_looped - looped,
           voice->pb.state, address(&voice->pb), fe10_audio_frames_unmixed - unmixed);
    /* Its samples are the zeros at physical 0 (the start of the MEM1 window): the mixer decodes them. */
    CHECK(fe10_audio_frames_unmixed == unmixed, "looping ADPCM voice not mixed: %s", fe10_ax_mixer_error());
    CHECK(voice->pb.state == AX_VOICE_RUN, "looping voice stopped");
    CHECK(fe10_audio_voices_looped > looped, "looping voice never looped");
    CHECK(inside, "ADPCM address left the sample or landed on a frame header");
    AXSetVoiceState(voice, AX_VOICE_STOP);
    AXFreeVoice(voice);

    /* A known ADPCM voice through the whole path: the SDK's AX builds the parameter block and the command list,
     * the port's DSP hands the list to the mixer, the AI plays the output buffer it wrote. */
    CHECK(fe10_dsp_static_count() == 11, "%d DSP zones registered, not the 11 of AX and the compressor table",
          fe10_dsp_static_count());
    make_test_voice();
    unsigned char *sample = fe10_native_archive_decode(mem2_arena_lo() + 0x1000);
    __builtin_memcpy(sample, test_data, sizeof test_data);
    unsigned physical = (unsigned)(uintptr_t)OSCachedToPhysical(sample);
    CHECK(physical == 0x10001000, "sample data in MEM2 at physical 0x%08X", physical);
    voice = test_voice(physical);
    if (!voice) goto done;
    play_and_compare("mixed voice", voice, main_turn);
    AXFreeVoice(voice);

    threads_case();

done:
    printf(failures ? "check_native_audio: %d failure(s)\n" : "check_native_audio: ok\n", failures);
    return failures ? 1 : 0;
}
