#include <dawn/native/DawnNative.h>

static_assert(sizeof(dawn::native::DawnInstanceDescriptor) == 0x50);

// Keep the descriptor initialization on the MinGW side of Dawn's C API.
dawn::native::DawnInstanceDescriptor::DawnInstanceDescriptor()
{
    sType = wgpu::SType::DawnInstanceDescriptor;
}
