/* Probe of the whole sound path with a real sound of the disc: nw4r::snd (lib/ogws, compiled for x64 with the
 * port's overlay) loads a group of the game's sound archive through Aurora's DVD, starts one of its wave sounds,
 * and the sound goes through the SDK's AX, the port's DSP (native-port/windows_audio.c), Recharged's AX mixer
 * (native-port/ax_mixer) and the AI to native-port/windows_audio_out.c (device and FE10_AUDIO_WAV capture).
 *
 * A stream sound of the archive takes the game's stream path instead: SoundArchivePlayer opens its external
 * .brstm (DvdSoundArchive::OpenExtStream), StrmPlayer's header and data block tasks run on nw4r's task thread
 * (DVD reads), the blocks go into the stream buffer handed to SoundArchivePlayer::Setup, and the sound thread
 * moves the voice's loop addresses around that ring buffer.
 *
 * The initialization is the probe's own, in the order of the game's fn_8024CF54: AIInit(0), AXInit(),
 * SoundSystem::InitSoundSystem(4, 3), DvdSoundArchive::Open, LoadHeader, LoadLabelStringData,
 * SoundArchivePlayer::Setup, SoundHeap::Create; then the LoadGroup of the game's sound thread. The memory nw4r
 * hands the DSP is taken from the MEM2 arena, as the game's sound heap is.
 *
 * Built and run by check_native_nw4r_sound.py, which compares the capture with its own decoding of the sound. */
#include <nw4r/snd.h>
#include <revolution/AX.h>
#include <revolution/OS.h>

#include <stddef.h>

/* lib/ogws's MSL declares fflush (file_io.h) but not these. */
extern "C" {
int printf(const char *, ...);
int atoi(const char *);
char *getenv(const char *);
unsigned long __stdcall GetTickCount(void);
void __stdcall Sleep(unsigned long);

bool fe10_aurora_start(const char *disc, bool headless);
void fe10_os_safe_point(void);
void fe10_os_idle_yield(void);
void fe10_os_host_wait_begin(void);
void fe10_os_host_wait_end(void);
void AIInit(void *stack);
int fe10_os_is_running_game_thread(void);
void AIStopDMA(void);
void *__stdcall GetCurrentProcess(void);
int __stdcall TerminateProcess(void *process, unsigned int code);
unsigned long long fe10_audio_dsp_frames(void);
extern unsigned long long fe10_audio_frames_mixed, fe10_audio_frames_unmixed, fe10_audio_frames_with_voices;
extern unsigned long long fe10_audio_voices_stopped;
const char *fe10_ax_mixer_error(void);
void fe10_audio_out_close(void);
void fe10_os_visit_threads(void (*visit)(void *key, int state, int base, int priority, int suspend, void *host,
                                         const char *waiting));
/* windows_arenas.c answers the archive words (0x90000000 + offset), where the SDK header says void*. */
unsigned int fe10_mem2_arena_lo(void) __asm__("OSGetMEM2ArenaLo");
unsigned int fe10_mem2_arena_hi(void) __asm__("OSGetMEM2ArenaHi");
void *fe10_native_archive_decode(unsigned int address);
}

namespace {

int failures;
#define CHECK(c, ...)                                                                                              \
    do {                                                                                                           \
        if (!(c)) {                                                                                                \
            ++failures;                                                                                            \
            printf("FAIL %s:%d: ", __FILE__, __LINE__);                                                            \
            printf(__VA_ARGS__);                                                                                   \
            printf("\n");                                                                                          \
        }                                                                                                          \
    } while (0)

/* The probe's part of the MEM2 arena, handed out from its start in 32-byte units. */
class ArenaCarver {
public:
    ArenaCarver() : mNext(fe10_mem2_arena_lo()), mEnd(fe10_mem2_arena_hi()) {}

    void *Take(u32 bytes, const char *what) {
        const u32 rounded = (bytes + 31u) & ~31u;
        if (rounded > mEnd - mNext) {
            printf("FAIL: %s needs %u bytes, the MEM2 arena has %u left\n", what, rounded, mEnd - mNext);
            return NULL;
        }
        void *const pointer = fe10_native_archive_decode(mNext);
        printf("%s: %u bytes at MEM2 arena word 0x%08X, physical 0x%08X\n", what, bytes, mNext,
               static_cast<u32>(reinterpret_cast<uintptr_t>(OSCachedToPhysical(pointer))));
        mNext += rounded;
        return pointer;
    }

private:
    u32 mNext;
    u32 mEnd;
};

/* Lets the other game threads (nw4r's sound and task threads) and the audio interrupts run for `ms`, calling
 * the player's per-frame update every 16 ms as the game's main loop does, and watching the AX voices. */
struct VoiceWatch {
    unsigned long long framesWithVoice;
    int maxRunning;
    bool sampled;
    AXPB sample;
    unsigned long long sampledAtFrame;
    unsigned long long firstRunningFrame;
};

void ObserveVoices(VoiceWatch &rWatch) {
    const AXPB *const pbs = __AXGetPBs();
    int running = 0;
    const AXPB *pRunning = NULL;
    for (s32 i = 0; pbs != NULL && i < AXGetMaxVoices(); ++i) {
        if (pbs[i].state == AX_VOICE_RUN) {
            ++running;
            pRunning = &pbs[i];
        }
    }
    if (running > rWatch.maxRunning) rWatch.maxRunning = running;
    if (running == 0) return;
    const unsigned long long frame = fe10_audio_dsp_frames();
    if (rWatch.firstRunningFrame == 0) rWatch.firstRunningFrame = frame;
    /* Ten frames in, the volume ramps of the start are over. */
    if (!rWatch.sampled && frame >= rWatch.firstRunningFrame + 10) {
        rWatch.sample = *pRunning;
        rWatch.sampled = true;
        rWatch.sampledAtFrame = frame;
    }
}

void RunFor(unsigned long ms, nw4r::snd::SoundArchivePlayer &rPlayer, VoiceWatch &rWatch) {
    const unsigned long start = GetTickCount();
    unsigned long lastUpdate = start;
    while (GetTickCount() - start < ms) {
        fe10_os_host_wait_begin();
        Sleep(1);
        fe10_os_host_wait_end();
        fe10_os_safe_point();
        fe10_os_idle_yield();
        ObserveVoices(rWatch);
        if (GetTickCount() - lastUpdate >= 16) {
            lastUpdate = GetTickCount();
            rPlayer.Update();
        }
    }
}

void PrintThread(void *key, int state, int base, int priority, int suspend, void *host, const char *waiting) {
    (void)host;
    printf("THREAD %p state %d base %d priority %d suspend %d %s\n", key, state, base, priority, suspend, waiting);
}

} // namespace

int main(int argc, char **argv) {
    const char *const archivePath = argc > 1 ? argv[1] : "Sound/sound_us.brsar";
    /* "-": no group to load (a stream sound reads its own file). */
    const char *const groupLabel = argc > 2 ? argv[2] : "GROUP_STATIC";
    const char *const soundLabel = argc > 3 ? argv[3] : "SE1_SYS_SAVE_OK1";
    const unsigned long playMs = argc > 4 ? static_cast<unsigned long>(atoi(argv[4])) : 3500;
    /* In samples, through StartInfo; 0 starts the sound as the game's plain StartSound does. */
    const int startOffset = argc > 5 ? atoi(argv[5]) : 0;
    const bool loadGroup = groupLabel[0] != '-';

    CHECK(fe10_aurora_start(getenv("FE10_DISC"), true), "Aurora could not mount FE10_DISC");
    if (failures) goto done;

    {
        /* fn_8024CF54: fn_802BCE78(0), fn_802BDC48(), fn_802B22CC(4, 3). */
        AIInit(NULL);
        AXInit();
        nw4r::snd::SoundSystem::InitSoundSystem(4, 3);
        CHECK(nw4r::snd::SoundSystem::IsInitializedSoundSystem(), "nw4r sound system not initialized");
        printf("AX and nw4r initialized, DSP frames so far %llu\n", fe10_audio_dsp_frames());

        ArenaCarver arena;
        static nw4r::snd::DvdSoundArchive archive;
        CHECK(archive.Open(archivePath), "DvdSoundArchive::Open(\"%s\") failed", archivePath);
        if (failures) goto done;
        const u32 headerSize = archive.GetHeaderSize();
        const u32 labelSize = archive.GetLabelStringDataSize();
        void *const pHeader = arena.Take(headerSize, "archive header");
        void *const pLabels = arena.Take(labelSize, "archive label strings");
        if (!pHeader || !pLabels) goto done;
        CHECK(archive.LoadHeader(pHeader, headerSize), "LoadHeader failed");
        CHECK(archive.LoadLabelStringData(pLabels, labelSize), "LoadLabelStringData failed");
        if (failures) goto done;

        static nw4r::snd::SoundArchivePlayer player;
        const u32 playerSize = player.GetRequiredMemSize(&archive);
        const u32 streamSize = player.GetRequiredStrmBufferSize(&archive);
        void *const pPlayerMemory = arena.Take(playerSize, "player memory");
        void *const pStreamMemory = arena.Take(streamSize, "stream buffer");
        if (!pPlayerMemory || !pStreamMemory) goto done;
        CHECK(player.Setup(&archive, pPlayerMemory, playerSize, pStreamMemory, streamSize),
              "SoundArchivePlayer::Setup failed");
        if (failures) goto done;

        /* fn_8024CF54: fn_802B16E0(sHeap, ..., 0x1800000). */
        static nw4r::snd::SoundHeap heap;
        const u32 heapSize = 0x1800000;
        void *const pHeap = arena.Take(heapSize, "sound heap");
        if (!pHeap) goto done;
        CHECK(heap.Create(pHeap, heapSize), "SoundHeap::Create failed");

        const u32 groupId = loadGroup ? archive.ConvertLabelStringToGroupId(groupLabel)
                                      : nw4r::snd::SoundArchive::INVALID_ID;
        const u32 soundId = archive.ConvertLabelStringToSoundId(soundLabel);
        const nw4r::snd::SoundType soundType = archive.GetSoundType(soundId);
        printf("group %s: id %u; sound %s: id %u, type %d\n", groupLabel, groupId, soundLabel, soundId,
               static_cast<int>(soundType));
        CHECK(soundId != nw4r::snd::SoundArchive::INVALID_ID, "sound label not found");
        CHECK(!loadGroup || groupId != nw4r::snd::SoundArchive::INVALID_ID, "group label not found");
        CHECK(soundType == nw4r::snd::SOUND_TYPE_WAVE || soundType == nw4r::snd::SOUND_TYPE_STRM,
              "sound %s is neither a wave nor a stream sound", soundLabel);
        if (failures) goto done;

        if (loadGroup) {
            const unsigned long loadStart = GetTickCount();
            CHECK(player.LoadGroup(groupId, &heap, 0), "LoadGroup(%u) failed", groupId);
            if (failures) goto done;
            const void *const pGroup = player.GetGroupAddress(groupId);
            const void *const pGroupWaves = player.GetGroupWaveDataAddress(groupId);
            printf("group loaded in %lu ms: files at physical 0x%08X, wave data at physical 0x%08X\n",
                   GetTickCount() - loadStart,
                   static_cast<u32>(reinterpret_cast<uintptr_t>(OSCachedToPhysical(pGroup))),
                   pGroupWaves ? static_cast<u32>(reinterpret_cast<uintptr_t>(OSCachedToPhysical(pGroupWaves)))
                               : 0u);
        }
        if (soundType == nw4r::snd::SOUND_TYPE_STRM) {
            nw4r::snd::SoundArchive::FileInfo fileInfo;
            nw4r::snd::SoundArchive::SoundInfo soundInfo;
            CHECK(archive.ReadSoundInfo(soundId, &soundInfo), "ReadSoundInfo(%u) failed", soundId);
            CHECK(archive.detail_ReadFileInfo(soundInfo.fileId, &fileInfo), "ReadFileInfo failed");
            if (failures) goto done;
            /* One line the script reads: the stream buffer the voice must play from. */
            printf("STREAM file=%s size=%u buffer=0x%08X bytes=%u\n",
                   fileInfo.extFilePath ? fileInfo.extFilePath : "(in archive)", fileInfo.fileSize,
                   static_cast<u32>(reinterpret_cast<uintptr_t>(OSCachedToPhysical(pStreamMemory))), streamSize);

            /* The ADPCM histories of one block, read by nw4r's own StrmFileLoader on a stream of the archive, as
             * StrmPlayer::LoadHeader does for a start offset: the block of the offset, else the middle one. */
            static char streamObject[512];
            nw4r::ut::FileStream *const pStream =
                archive.detail_OpenFileStream(soundInfo.fileId, streamObject, sizeof(streamObject));
            CHECK(pStream != NULL, "detail_OpenFileStream(%u) failed", soundInfo.fileId);
            if (failures) goto done;
            const u32 headerBytes = 0x4000;
            void *const pStrmHeader = arena.Take(headerBytes, "stream file header");
            if (!pStrmHeader) goto done;
            nw4r::snd::detail::StrmFileLoader loader(*pStream);
            nw4r::snd::detail::StrmInfo strmInfo;
            CHECK(loader.LoadFileHeader(pStrmHeader, headerBytes), "StrmFileLoader::LoadFileHeader failed");
            CHECK(loader.ReadStrmInfo(&strmInfo), "StrmFileLoader::ReadStrmInfo failed");
            if (failures) goto done;
            const int block = strmInfo.blockSamples == 0 ? 0
                              : startOffset != 0     ? startOffset / static_cast<int>(strmInfo.blockSamples)
                                                     : static_cast<int>(strmInfo.numBlocks / 2);
            u16 yn1[nw4r::snd::detail::StrmPlayer::StrmHeader::STRM_CHANNEL_MAX] = {};
            u16 yn2[nw4r::snd::detail::StrmPlayer::StrmHeader::STRM_CHANNEL_MAX] = {};
            const int channels = strmInfo.numChannels < nw4r::snd::detail::StrmPlayer::StrmHeader::STRM_CHANNEL_MAX
                                     ? strmInfo.numChannels
                                     : nw4r::snd::detail::StrmPlayer::StrmHeader::STRM_CHANNEL_MAX;
            CHECK(loader.ReadAdpcBlockData(yn1, yn2, block, strmInfo.numChannels),
                  "StrmFileLoader::ReadAdpcBlockData failed");
            printf("STRMINFO rate=%d channels=%d blocks=%u blockSamples=%u loop=%u\n", strmInfo.sampleRate,
                   strmInfo.numChannels, strmInfo.numBlocks, strmInfo.blockSamples, strmInfo.loopFlag);
            printf("ADPC block=%d", block);
            for (int c = 0; c < channels; ++c)
                printf(" yn1_%d=%d yn2_%d=%d", c, static_cast<s16>(yn1[c]), c, static_cast<s16>(yn2[c]));
            printf("\n");
            pStream->Close();
        }

        VoiceWatch watch = {};
        /* Silence before the sound, so that the capture shows where it starts. */
        RunFor(200, player, watch);
        CHECK(watch.maxRunning == 0, "%d voices ran before the sound started", watch.maxRunning);

        const unsigned long long mixedBefore = fe10_audio_frames_mixed;
        const unsigned long long unmixedBefore = fe10_audio_frames_unmixed;
        const unsigned long long voiceFramesBefore = fe10_audio_frames_with_voices;
        const unsigned long long stoppedBefore = fe10_audio_voices_stopped;
        const unsigned long long startFrame = fe10_audio_dsp_frames();
        static nw4r::snd::SoundHandle handle;
        nw4r::snd::SoundStartable::StartInfo startInfo = {};
        startInfo.enableFlag = nw4r::snd::SoundStartable::StartInfo::ENABLE_START_OFFSET;
        startInfo.startOffsetType = nw4r::snd::SoundStartable::StartInfo::START_OFFSET_TYPE_SAMPLE;
        startInfo.startOffset = startOffset;
        /* SoundStartable::detail_StartSound, which is private: set up, then start once prepared. */
        const nw4r::snd::SoundStartable::StartResult started =
            player.detail_SetupSound(&handle, soundId, false, startOffset != 0 ? &startInfo : NULL);
        CHECK(started == nw4r::snd::SoundStartable::START_SUCCESS, "StartSound(%u) failed: %d", soundId,
              static_cast<int>(started));
        if (started == nw4r::snd::SoundStartable::START_SUCCESS) handle.StartPrepared();
        CHECK(handle.IsAttachedSound(), "the handle holds no sound after StartSound");
        printf("StartSound(%s, offset %d) at DSP frame %llu\n", soundLabel, startOffset, startFrame);
        fflush(NULL);
        RunFor(playMs, player, watch);

        const unsigned long long mixed = fe10_audio_frames_mixed - mixedBefore;
        const unsigned long long unmixed = fe10_audio_frames_unmixed - unmixedBefore;
        const unsigned long long voiceFrames = fe10_audio_frames_with_voices - voiceFramesBefore;
        printf("after %lu ms: %llu frames mixed, %llu not mixed, %llu with an active voice, at most %d voices "
               "running, %llu voices stopped, handle %s\n",
               playMs, mixed, unmixed, voiceFrames, watch.maxRunning, fe10_audio_voices_stopped - stoppedBefore,
               handle.IsAttachedSound() ? "still attached" : "released");
        if (watch.firstRunningFrame)
            printf("first running voice at DSP frame %llu (%llu after StartSound)\n", watch.firstRunningFrame,
                   watch.firstRunningFrame - startFrame);
        printf("DSP frames so far %llu\n", fe10_audio_dsp_frames());
        if (watch.maxRunning == 0) {
            fe10_os_visit_threads(PrintThread);
            printf("main thread holds the baton: %d\n", fe10_os_is_running_game_thread());
        }
        CHECK(watch.maxRunning >= 1, "no AX voice ran");
        CHECK(voiceFrames > 0, "the mixer saw no active voice");
        CHECK(mixed > 0 && unmixed == 0, "frames not mixed: %llu (%s)", unmixed, fe10_ax_mixer_error());
        CHECK(!handle.IsAttachedSound(), "the sound did not finish within %lu ms", playMs);
        if (watch.sampled) {
            const AXPB &pb = watch.sample;
            const u32 current = static_cast<u32>(pb.addr.currentAddressHi) << 16 | pb.addr.currentAddressLo;
            const u32 end = static_cast<u32>(pb.addr.endAddressHi) << 16 | pb.addr.endAddressLo;
            /* One line the script reads: the voice's parameters once its start ramps are over. */
            printf("VOICE frame=%llu format=%u loop=%u srcSelect=%u coefSelect=%u ratio=0x%04X%04X mixerCtrl=0x%08X "
                   "vL=%u vR=%u vS=%u vAuxAL=%u vAuxBL=%u vAuxCL=%u ve=%u veDelta=%d gain=%u lpf=%u current=0x%08X "
                   "end=0x%08X\n",
                   watch.sampledAtFrame - startFrame, pb.addr.format, pb.addr.loopFlag, pb.srcSelect, pb.coefSelect,
                   pb.src.ratioHi, pb.src.ratioLo, static_cast<u32>(pb.mixerCtrl), pb.mix.vL, pb.mix.vR, pb.mix.vS,
                   pb.mix.vAuxAL, pb.mix.vAuxBL, pb.mix.vAuxCL, pb.ve.currentVolume,
                   static_cast<int>(static_cast<s16>(pb.ve.currentDelta)), pb.adpcm.gain, pb.lpf.on, current, end);
        }
    }

done:
    /* No AI block after this one: the next would open the capture again. */
    AIStopDMA();
    fe10_audio_out_close();
    printf(failures ? "check_native_nw4r_sound: %d failure(s)\n" : "check_native_nw4r_sound: ok\n", failures);
    fflush(NULL);
    /* The sound threads and Aurora are still running. Leaving through main or _Exit ran destructors under them
     * and ended in "libc++abi: terminating"; the shutdown is not what the probe checks (the bench ends the same
     * way). */
    TerminateProcess(GetCurrentProcess(), failures ? 1u : 0u);
    return failures ? 1 : 0;
}
