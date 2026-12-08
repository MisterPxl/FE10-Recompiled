// The port's DSP (native-port/windows_audio.c) runs each AX command list through Recharged's native mixer
// (platform/, CC0, see PROVENANCE.md), as Recharged's functional AX device does (ax_functional_device.cpp):
// windowed-sinc coefficients (NativeWindowedSinc4TapV1), cold history at the task's start, one memory lock per
// frame, prepare then commit. The DSP's memory is the console's physical space of windows_native_memory.c.
#include "fe10_ax_mixer.h"
#include "platform/ax_frame_commands.h"
#include "platform/ax_native_filter.h"
#include "platform/dsp_memory.h"
#include "../windows_arenas.h"
#include "../windows_native_memory.h"
#include <dolphin/os.h>
#include <cstddef>
#include <cstdint>
#include <exception>
#include <string>
#include <utility>
#include <vector>

namespace {
using namespace mscharged::platform;

constexpr std::uint32_t Mem2Physical = 0x10000000;
constexpr std::uint32_t Mem2Word = 0x90000000;
constexpr NativeAXCommandHistory ColdHistory{0x8000, 0x8000, 0x8000, 0x8000, 0, true};

struct Mixer {
    NativeAXNativeFilter filter;
    NativeDSPMemoryEndpoint endpoint{};
    NativeAXCommandHistory history = ColdHistory;
    std::vector<NativeDSPMemoryPin> pins;
    int pinned_zones = 0;
    bool attached = false;
    std::string error;
};

Mixer& State() {
    static Mixer mixer;
    return mixer;
}

static_assert(int(NativeDSPMemoryEncoding::RawBytes) == FE10_DSP_RAW_BYTES &&
              int(NativeDSPMemoryEncoding::NativeU16) == FE10_DSP_NATIVE_U16 &&
              int(NativeDSPMemoryEncoding::NativeU32) == FE10_DSP_NATIVE_U32 &&
              int(NativeDSPMemoryEncoding::AXParameterBlocks) == FE10_DSP_AX_PARAMETER_BLOCKS &&
              int(NativeDSPMemoryEncoding::AXStudio) == FE10_DSP_AX_STUDIO,
              "windows_native_memory.h numbers the encodings of dsp_memory.h");

// The first call attaches MEM1 and pins both banks, read-only: they hold the sample data (nw4r's sound heap is in
// the arena window), which the DSP only reads. Each call pins the zones registered since the last one.
void Pin(Mixer& mixer) {
    if (!mixer.attached) {
        mixer.endpoint = AttachNativeDSPMEM1();
        mixer.attached = true;
        mixer.pins.push_back(PinNativeDSPMemory(OSPhysicalToCached(0), OSGetPhysicalMemSize(), false,
                                                NativeDSPMemoryEncoding::RawBytes));
        mixer.pins.push_back(PinNativeDSPMemory(OSPhysicalToCached(Mem2Physical), OSGetMEM2ArenaHi() - Mem2Word,
                                                false, NativeDSPMemoryEncoding::RawBytes));
    }
    for (const int count = fe10_dsp_static_count(); mixer.pinned_zones < count; ++mixer.pinned_zones) {
        const fe10_dsp_zone zone = fe10_dsp_static_at(mixer.pinned_zones);
        mixer.pins.push_back(PinNativeDSPMemory(zone.address, zone.bytes, zone.writable != 0,
                                                static_cast<NativeDSPMemoryEncoding>(zone.encoding)));
    }
}

std::uint32_t Address(const NativeAXCommand& command, unsigned at) {
    return (std::uint32_t(command.arguments[at]) << 16) | command.arguments[at + 1];
}

std::uint16_t Half(const unsigned char* p) { return std::uint16_t((p[0] << 8) | p[1]); }

template <typename Operation> int Guarded(Mixer& mixer, Operation&& operation) {
    try {
        operation();
        return 0;
    } catch (const std::exception& error) {
        mixer.error = error.what();
    } catch (...) {
        mixer.error = "unknown exception";
    }
    return -1;
}
} // namespace

extern "C" int fe10_ax_mixer_start(void) {
    Mixer& mixer = State();
    return Guarded(mixer, [&] {
        Pin(mixer);
        mixer.history = ColdHistory;
    });
}

extern "C" int fe10_ax_mixer_frame(unsigned int list, unsigned int bytes, fe10_ax_mixer_frame_result* result) {
    Mixer& mixer = State();
    return Guarded(mixer, [&] {
        Pin(mixer);
        const NativeDSPMemoryScope transfers;
        NativeAXPreparedCommandFrame frame =
            PrepareNativeAXCommandFrame(mixer.endpoint, list, bytes, mixer.history, mixer.filter.View());
        CommitNativeAXCommandFrame(mixer.endpoint, frame, mixer.history);
        fe10_ax_mixer_frame_result done{};
        done.voices = frame.voice_count;
        done.active_voices = frame.active_voices;
        done.aux_commands = frame.aux_commands;
        done.written_bytes = frame.written_bytes;
        for (const NativeAXPreparedVoiceFrame& voice : frame.voices) {
            if (!voice.was_running) continue;
            done.loops = std::uint16_t(done.loops + voice.loops);
            if (Half(voice.parameters_after.data() + 0x10) == 0) ++done.stopped;
        }
        if (result) *result = done;
        RecycleNativeAXCommandFrame(std::move(frame));
    });
}

extern "C" void fe10_ax_mixer_silence(unsigned int list, unsigned int bytes) {
    Mixer& mixer = State();
    std::string error = mixer.error;
    Guarded(mixer, [&] {
        Pin(mixer);
        const NativeDSPMemoryScope transfers;
        const NativeAXCommandList parsed = ReadNativeAXCommandList(mixer.endpoint, list, bytes);
        const std::vector<unsigned char> zero(768);
        for (unsigned i = 0; i < parsed.command_count; ++i) {
            const NativeAXCommand& command = parsed.commands[i];
            if (command.opcode == NativeAXOpcode::Output || command.opcode == NativeAXOpcode::OutputDPL2) {
                const std::size_t surround = command.opcode == NativeAXOpcode::OutputDPL2 ? 768 : 384;
                DSPBackendWriteMemory(mixer.endpoint, Address(command, 1), zero.data(), surround);
                DSPBackendWriteMemory(mixer.endpoint, Address(command, 3), zero.data(), 384);
            } else if (command.opcode == NativeAXOpcode::RemoteOutput) {
                for (unsigned speaker = 0; speaker < 4; ++speaker)
                    DSPBackendWriteMemory(mixer.endpoint, Address(command, speaker * 2), zero.data(), 36);
            }
        }
    });
    mixer.error = std::move(error);
}

extern "C" const char* fe10_ax_mixer_error(void) { return State().error.c_str(); }
