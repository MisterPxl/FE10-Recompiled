"""NW4R sound (nw4r::snd) and its utilities (nw4r::ut) from lib/ogws, compiled for the Windows x64 port.

The sources of lib/ are compiled as they are, with these edits (each marked TARGET_PC in the overlaid text):
- pointer arithmetic of ut_algorithm.h holds a host address (uintptr_t), where the console's code used u32;
- callback arguments and user data that carry a pointer (channel, wave sound, sequence track, voice user
  context, aux bus context, sound thread messages) are uintptr_t;
- the sound files are read in place, big-endian: inside the file format blocks u16/s16/u32/s32/f32 name
  ut::BigEndian<T>, which converts on each access (big_endian_edits);
- AXFX allocation takes a size_t; FxReverbHi gets a read accessor for the game (fe10_GetParam).

The objects own their storage at host size: the game's static slots for them (sndmgr.h) are defined with the
real nw4r types in native-port/nw4r_sound_objects.cpp (native_audio_lifecycle_overlay.py rewrites the game's
accesses), and the game's DOL names reach the native methods through native_nw4r_aliases.py.

snd_SoundArchivePlayer.cpp is not one of these units: FE10's SoundArchivePlayer has no unit in units.json and
the ogws source matches 30 of the 32 functions of FE10's range (two not proven). It is compiled apart, by
native_nw4r_sap_approximation.py.
"""

from collections.abc import Callable
from pathlib import Path

NW4R = Path('lib/ogws/src/nw4r')
INCLUDE = Path('lib/ogws/include/nw4r')

# nw4r::math (math_types.cpp) is left out: its matrix functions are paired-single assembly (psq_l/psq_st)
# inside ASM(...), which compiles to nothing outside CodeWarrior. What snd needs from it is provided apart.
NW4R_UNIT_PREFIXES: tuple[str, ...] = ('lib/ogws/src/nw4r/snd/', 'lib/ogws/src/nw4r/ut/')


def is_nw4r_unit(source: str) -> bool:
    return source.startswith(NW4R_UNIT_PREFIXES)


def nw4r_include_flags(tree: Path) -> list[str]:
    """CodeWarrior searches its access paths recursively: snd's headers reach the Bluetooth stack's headers
    (snd_Voice.h -> WPAD.h -> SC.h -> BTE.h, which includes "data_types.h" from BTE/gki/platform) by name.
    Clang gets each BTE directory that holds a header, searched after every other directory."""
    bte = tree / 'lib/ogws/include/revolution/BTE'
    directories = sorted({path.parent for path in bte.rglob('*.h')})
    return [flag for directory in directories for flag in ('-idirafter', directory.relative_to(tree).as_posix())]


# The on-disk structures of the sound files: each header keeps them in its own namespace block.
FILE_FORMAT_BLOCKS: tuple[tuple[str, str, str], ...] = (
    ('snd/snd_SoundArchiveFile.h', 'namespace SoundArchiveFile {\n', '} // namespace SoundArchiveFile\n'),
    ('snd/snd_SeqFile.h', 'namespace SeqFile {\n', '} // namespace SeqFile\n'),
    ('snd/snd_BankFile.h', 'namespace BankFile {\n', '} // namespace BankFile\n'),
    ('snd/snd_WaveFile.h', 'namespace WaveFile {\n', '}; // namespace WaveFile\n'),
    ('snd/snd_WsdFile.h', 'namespace WsdFile {\n', '}; // namespace WsdFile\n'),
    ('snd/snd_StrmFile.h', 'namespace StrmFile {\n', '} // namespace StrmFile\n'),
)
BIG_ENDIAN_TYPES = (('u16', 'unsigned short'), ('s16', 'signed short'), ('u32', 'unsigned long'),
                    ('s32', 'signed long'), ('f32', 'float'))
BIG_ENDIAN_BEGIN = ('/* TARGET_PC: the sound files are big-endian; their fields convert on each access. */\n'
                    + ''.join(f'#define {short} ::nw4r::ut::BigEndian<{full}>\n' for short, full in BIG_ENDIAN_TYPES))
BIG_ENDIAN_END = ''.join(f'#undef {short}\n' for short, _ in BIG_ENDIAN_TYPES)
BIG_ENDIAN_TEMPLATE = '''
#ifdef __cplusplus
/* TARGET_PC: a field of a big-endian file read on a little-endian host (the sound files of the disc are read
 * in place, as the console reads them). Trivial, the size and alignment of T, so file structures keep their
 * layout; it converts when read (operator T) and when written (operator=). */
namespace nw4r {
namespace ut {
inline unsigned short SwapBytes(unsigned short v) { return __builtin_bswap16(v); }
inline signed short SwapBytes(signed short v) { return (signed short)__builtin_bswap16((unsigned short)v); }
inline unsigned long SwapBytes(unsigned long v) { return __builtin_bswap32(v); }
inline signed long SwapBytes(signed long v) { return (signed long)__builtin_bswap32((unsigned long)v); }
inline float SwapBytes(float v) {
    unsigned int bits;
    __builtin_memcpy(&bits, &v, sizeof bits);
    bits = __builtin_bswap32(bits);
    __builtin_memcpy(&v, &bits, sizeof bits);
    return v;
}
template <typename T> struct BigEndian {
    T raw;
    operator T() const { return SwapBytes(raw); }
    BigEndian& operator=(T value) { raw = SwapBytes(value); return *this; }
};
} // namespace ut
} // namespace nw4r
#endif
'''


def big_endian_edits(edit: Callable[[Path, str, str], None]) -> None:
    """The sound files (BRSAR, BRSEQ, BRBNK, BRWAV, BRWSD, BRSTM) are read in place through structures; on the
    PC their 16- and 32-bit fields are big-endian. Inside each file format block (and in the shared headers,
    references and tables of ut and Util) u16/s16/u32/s32/f32 name BigEndian<T>. ReadBigEndian stays the
    identity (NW4R_LITTLE_ENDIAN is not defined): the fields are already converted when it sees them."""
    edit(INCLUDE / 'types_nw4r.h', '#define NW4R_VERSION(major, minor)',
         BIG_ENDIAN_TEMPLATE + '\n#define NW4R_VERSION(major, minor)')
    for header, begin, end in FILE_FORMAT_BLOCKS:
        edit(INCLUDE / header, begin, begin + BIG_ENDIAN_BEGIN)
        edit(INCLUDE / header, end, BIG_ENDIAN_END + end)
    binary = INCLUDE / 'ut/ut_binaryFileFormat.h'
    edit(binary, 'struct BinaryBlockHeader {', BIG_ENDIAN_BEGIN + 'struct BinaryBlockHeader {')
    edit(binary, '\nbool IsValidBinaryFile(', '\n' + BIG_ENDIAN_END + 'bool IsValidBinaryFile(')
    util = INCLUDE / 'snd/snd_Util.h'
    edit(util, '        u16 reserved; // at 0x2\n        u32 value;    // at 0x4',
         '        ut::BigEndian<unsigned short> reserved; // at 0x2 (TARGET_PC: big-endian)\n'
         '        ut::BigEndian<unsigned long> value;     // at 0x4')
    edit(util, '        u32 count;  // at 0x0\n        T items[1]; // at 0x4',
         '        ut::BigEndian<unsigned long> count; // at 0x0 (TARGET_PC: big-endian)\n'
         '        T items[1];                         // at 0x4')
    # The archive's file position table holds FilePos records of the file: a big-endian copy of the type.
    edit(INCLUDE / 'snd/snd_SoundArchiveFile.h',
         'typedef Util::Table<Util::DataRef<SoundArchive::FilePos> > FilePosTable;',
         'struct FilePos {\n    u32 groupId; // at 0x0\n    u32 index;   // at 0x4\n};\n'
         'typedef Util::Table<Util::DataRef<FilePos> > FilePosTable;')
    reader = NW4R / 'snd/snd_SoundArchiveFile.cpp'
    edit(reader, 'const SoundArchive::FilePos* pSrc =', 'const SoundArchiveFile::FilePos* pSrc =')
    edit(reader, '    *pPos = *pSrc;', '    pPos->groupId = pSrc->groupId; /* TARGET_PC: from the big-endian record */\n'
                                     '    pPos->index = pSrc->index;')
    # AdpcmInfo (snd_Types.h) is both a record of the wave and stream files and a runtime value: converted
    # where it is copied out of a file.
    edit(INCLUDE / 'snd/snd_Types.h', '    u16 PADDING_0x2E;         // at 0x2E\n};\n',
         '    u16 PADDING_0x2E;         // at 0x2E\n};\n\n'
         '/* TARGET_PC: an AdpcmInfo of a big-endian file, every field a u16. */\n'
         'inline AdpcmInfo AdpcmInfoFromFile(const AdpcmInfo& rFile) {\n'
         '    AdpcmInfo info = rFile;\n'
         '    u16* pWords = reinterpret_cast<u16*>(&info);\n'
         '    for (unsigned int i = 0; i < sizeof(info) / sizeof(u16); i++) {\n'
         '        pWords[i] = __builtin_bswap16(pWords[i]);\n'
         '    }\n'
         '    return info;\n'
         '}\n')
    edit(NW4R / 'snd/snd_WaveFile.cpp', 'rParam.adpcmInfo = *pAdpcmInfo;',
         'rParam.adpcmInfo = AdpcmInfoFromFile(*pAdpcmInfo);')
    # The wave info's channel table is read through a local pointer, outside the file format block.
    edit(NW4R / 'snd/snd_WaveFile.cpp', '    const u32* pInfoOffsetTable = static_cast<const u32*>(',
         '    /* TARGET_PC: offsets of the big-endian file */\n'
         '    const ut::BigEndian<unsigned long>* pInfoOffsetTable =\n'
         '        static_cast<const ut::BigEndian<unsigned long>*>(')
    edit(NW4R / 'snd/snd_StrmFile.cpp', '*pAdpcmInfo = *pSrcInfo;', '*pAdpcmInfo = AdpcmInfoFromFile(*pSrcInfo);')
    # The ADPC block's histories (a stream started at an offset) are read into a local buffer, outside the file
    # format block.
    edit(NW4R / 'snd/snd_StrmFile.cpp', '    u16 buffer[StrmPlayer::StrmHeader::STRM_CHANNEL_MAX * 2] ALIGN(32);',
         '    /* TARGET_PC: histories of the big-endian file */\n'
         '    ut::BigEndian<unsigned short> buffer[StrmPlayer::StrmHeader::STRM_CHANNEL_MAX * 2] ALIGN(32);')


def nw4r_edits(edit: Callable[[Path, str, str], None]) -> None:
    big_endian_edits(edit)
    algorithm = INCLUDE / 'ut/ut_algorithm.h'
    edit(algorithm, 'inline u32 GetIntPtr(const void* pPtr) {\n    return reinterpret_cast<u32>(pPtr);',
         '/* TARGET_PC: a host address does not fit in u32. */\n'
         'inline uintptr_t GetIntPtr(const void* pPtr) {\n    return reinterpret_cast<uintptr_t>(pPtr);')
    edit(algorithm, '    u32 value = reinterpret_cast<u32>(pPtr);',  # both RoundUp and RoundDown
         '    uintptr_t value = reinterpret_cast<uintptr_t>(pPtr); /* TARGET_PC */')
    edit(algorithm, '    u32 rounded = (alignment + value - 1) & ~(alignment - 1);',
         '    uintptr_t rounded = (alignment + value - 1) & ~static_cast<uintptr_t>(alignment - 1);')
    edit(algorithm, '    u32 rounded = value & ~(alignment - 1);',
         '    uintptr_t rounded = value & ~static_cast<uintptr_t>(alignment - 1);')

    snd_include = INCLUDE / 'snd'
    snd = NW4R / 'snd'
    # A channel's callback argument is the SeqTrack* or WsdPlayer* that started it, cast back in the callback.
    for path in (snd_include / 'snd_Channel.h', snd_include / 'snd_SeqTrack.h',
                 snd_include / 'snd_SoundArchivePlayer.h', snd_include / 'snd_WaveSound.h',
                 snd_include / 'snd_WsdPlayer.h', snd / 'snd_Channel.cpp', snd / 'snd_SeqTrack.cpp',
                 snd / 'snd_WaveSound.cpp', snd / 'snd_WsdPlayer.cpp'):
        edit(path, 'u32 callbackArg', 'uintptr_t callbackArg')
    for path in (snd_include / 'snd_Channel.h', snd_include / 'snd_WsdPlayer.h'):
        edit(path, '    u32 mCallbackData; ', '    uintptr_t mCallbackData; /* TARGET_PC: a host pointer */ ')
    edit(snd_include / 'snd_NoteOnCallback.h', '    u32 channelCallbackData; ',
         '    uintptr_t channelCallbackData; /* TARGET_PC */ ')
    for path in (snd / 'snd_SeqTrack.cpp', snd / 'snd_WsdPlayer.cpp'):
        edit(path, 'reinterpret_cast<u32>(this)', 'reinterpret_cast<uintptr_t>(this)')
    # The voice's user context (AXVPB.userContext, uintptr_t in native_audio_sdk_overlay.py).
    edit(snd / 'snd_AxVoiceManager.cpp', 'reinterpret_cast<u32>(pVoice)', 'reinterpret_cast<uintptr_t>(pVoice)')
    # The auxiliary callback's context is the bus number, passed as a pointer.
    edit(snd / 'snd_AxManager.cpp', 'static_cast<AuxBus>(reinterpret_cast<u32>(pContext))',
         'static_cast<AuxBus>(reinterpret_cast<uintptr_t>(pContext))')
    # The sound thread's messages are small numbers sent as pointers.
    edit(snd / 'snd_SoundThread.cpp', 'reinterpret_cast<u32>(msg)', 'reinterpret_cast<uintptr_t>(msg)')
    # DSP sample addresses are 32-bit words of the parameter block. pBase holds OSCachedToPhysical's result there,
    # the console's physical address of the sample data (OSAddress.h under TARGET_PC, native_audio_sdk_overlay.py).
    edit(snd / 'snd_AxVoice.cpp', 'reinterpret_cast<u32>(pBase)',
         'static_cast<u32>(reinterpret_cast<uintptr_t>(pBase)) /* TARGET_PC: physical */')
    # A voice that does not loop is pointed at the zero buffer after its end (AxVoice::SetAddr, StopAtPoint): a
    # host global, which the DSP reads at a physical address of its own (windows_native_memory.c).
    edit(snd / 'snd_AxManager.cpp', '    mZeroBufferAddress = sZeroBuffer;\n',
         '    mZeroBufferAddress = sZeroBuffer;\n'
         '    fe10_dsp_register_static("NW4RZeroBuffer", sZeroBuffer, sizeof(sZeroBuffer), FALSE,\n'
         '                             FE10_DSP_RAW_BYTES); /* TARGET_PC */\n')
    # AXFX allocates through hooks that take a size_t (AXFXHooks.h).
    for path in (snd_include / 'snd_AxfxImpl.h', snd / 'snd_AxfxImpl.cpp'):
        edit(path, 'Alloc(u32 size)', 'Alloc(size_t size)')
    # FileStream::Seek is declared but never defined (the DOL has no such function: every stream overrides
    # it). It is the class's key function for clang, which then emits FileStream's vtable nowhere; pure, the
    # key function is Cancel (ut_FileStream.cpp).
    edit(INCLUDE / 'ut/ut_FileStream.h', '    virtual void Seek(s32 offset, u32 origin); // at 0x44',
         '    virtual void Seek(s32 offset, u32 origin) = 0; // at 0x44 (TARGET_PC: never defined)')
    # Aurora's DVD keeps its own handle after the console's fields of DVDFileInfo (aurora/include/dolphin/
    # dvd.h, TARGET_PC); nw4r's file streams hold the SDK's record, which must have the same layout.
    edit(Path('lib/ogws/include/revolution/DVD/dvd.h'), '    DVDAsyncCallback callback; // at 0x38\n} DVDFileInfo;',
         '    DVDAsyncCallback callback; // at 0x38\n'
         '    void* auroraHandle;        // TARGET_PC: Aurora\'s DVD (aurora/include/dolphin/dvd.h)\n} DVDFileInfo;')
    # FE10 reads the reverb parameters at their Wii offset (fn_80256EE8): a read accessor for
    # native-port/nw4r_sound_objects.cpp, which hands the game the native field.
    edit(snd_include / 'snd_FxReverbHi.h', '    ReverbHiParam mParam;     // at 0x18',
         '    ReverbHiParam mParam;     // at 0x18\n\npublic:\n'
         '    const ReverbHiParam& fe10_GetParam() const { return mParam; } /* TARGET_PC */')
