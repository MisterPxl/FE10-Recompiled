#ifndef FE10_AX_MIXER_H
#define FE10_AX_MIXER_H

#ifdef __cplusplus
extern "C" {
#endif

/* What one mixed AX frame did. */
typedef struct fe10_ax_mixer_frame_result {
    unsigned short voices, active_voices, aux_commands, loops, stopped;
    unsigned int written_bytes;
} fe10_ax_mixer_frame_result;

/* The AX task starts: the DSP's memory is attached and pinned (MEM1, MEM2, the zones registered so far) and the
 * frame history is the microcode's cold state (unity gains, no compressor release). Returns 0, or -1 with
 * fe10_ax_mixer_error. */
int fe10_ax_mixer_start(void);

/* Runs the command list at physical address `list` (`bytes` long) as the DSP does: voices, auxiliary buses,
 * compressor, remote and main outputs are written in place. Returns 0, or -1 with fe10_ax_mixer_error and nothing
 * written (zones registered since the start are pinned first). */
int fe10_ax_mixer_frame(unsigned int list, unsigned int bytes, fe10_ax_mixer_frame_result *result);

/* After a failed frame: zeroes the main, surround and remote outputs the list names, when it can be parsed. */
void fe10_ax_mixer_silence(unsigned int list, unsigned int bytes);

const char *fe10_ax_mixer_error(void);

#ifdef __cplusplus
}
#endif

#endif
