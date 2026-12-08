#ifndef FE10_WINDOWS_GX_PIPE_H
#define FE10_WINDOWS_GX_PIPE_H

/* On the Wii, each store to the write-gather pipe at 0xCC008000 appends the stored bytes to the GX FIFO, in
 * the order of the stores and with the width of the stored type. The GXParam1* functions of Aurora append to
 * its FIFO in the same way, so the TARGET_PC code stores through them. The fe10_aurora bridge exports them. */

#ifdef __cplusplus
extern "C" {
#endif

void GXParam1u8(unsigned char value);
void GXParam1u16(unsigned short value);
void GXParam1f32(float value);

#ifdef __cplusplus
}

/* Stand for the pipe where the console code stores a value of one type to it: assigning to one of these objects
 * appends the value to the FIFO. Unions and pointers that reached the pipe become structures of these objects. */
extern "C++" {

struct Fe10WGPipeU8 {
    void operator=(unsigned char value) const volatile { GXParam1u8(value); }
};

struct Fe10WGPipeS16 {
    void operator=(short value) const volatile { GXParam1u16((unsigned short)value); }
};

struct Fe10WGPipeF32 {
    void operator=(float value) const volatile { GXParam1f32(value); }
};

/* The one object of type Pipe, for the code that keeps a pointer to the pipe. */
template <typename Pipe> inline Pipe &fe10_wgpipe()
{
    static Pipe pipe;
    return pipe;
}

}
#endif

#endif
