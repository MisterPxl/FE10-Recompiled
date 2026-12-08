#pragma cplusplus on
#pragma cplusplus reset
#pragma auto_inline on
#pragma push
#pragma cplusplus on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma pack(push, 1)
#pragma pack(pop)

int fn_8017F4C8(void *source, unsigned int dest)
{
    unsigned char *dst = (unsigned char *)dest;
    unsigned char *start = dst;
    signed char block;
    signed char flags = 0;
    int size;
    unsigned char *src = source;
    if (src[0] != 0x10) return 0;
    size = src[1] + (src[2] << 8);
    size += src[3] << 16;
    src += 4;
    for (;;) {
        if (size == dst - start) break;
        if (flags == 0) {
            block = *src++;
            flags = 8;
        }
        if (block >= 0) {
            *dst++ = *src++;
        } else {
            unsigned char *ref;
            int length;
            int offset;
            int i = 0;
            length = (*src >> 4 & 0xf) + 3;
            offset = (*src++ & 0xf) << 8;
            offset += *src++;
            ref = dst - offset - 1;
            for (; i < length; ++i, ++ref, ++dst) *dst = *ref;
        }
        block <<= 1;
        flags--;
    }
    return dst - start;
}
