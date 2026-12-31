// The state one draw is counted in: registers, a shader and memory, set up as testapp's pixel scenes set them.
#pragma once

#include <cstddef>
#include <cstdint>
#include <cstring>

#include "core/memory.h"
#include "video_core/pica/output_vertex.h"
#include "video_core/pica/regs_internal.h"
#include "video_core/pica/shader_setup.h"

namespace T {

extern u8* ram; // stubs.cpp: what GetPhysicalPointer gives for FCRAM
extern std::size_t ram_size;
Memory::MemorySystem& Mem();

constexpr u32 kIndices = 0x300000; // where the indices are in `ram`

struct Env {
    struct {
        Pica::RegsInternal internal;
    } regs{};
    Pica::ShaderSetup vs_setup;
    Pica::AttributeBuffer defaults{};
};

// A float24 register value of a positive number that needs no rounding.
inline u32 Raw24(float value) {
    u32 bits;
    std::memcpy(&bits, &value, 4);
    const u32 exponent = ((bits >> 23) & 0xFF) - 127 + 63;
    return (exponent << 16) | ((bits & 0x7FFFFF) >> 7);
}

// float3 positions from one loader, a fixed colour, o0 position and o1 colour, a width x height target that the
// viewport fills, 16-bit indices, a list of triangles.
inline void SetRegs(Env& env, u32 width = 240, u32 height = 400) {
    auto& pipeline = env.regs.internal.pipeline;
    auto& attributes = pipeline.vertex_attributes;
    attributes.format0.Assign(Pica::PipelineRegs::VertexAttributeFormat::FLOAT);
    attributes.size0.Assign(2);
    attributes.attribute_mask.Assign(2);
    attributes.max_attribute_index.Assign(1);
    attributes.attribute_loaders[0].comp0.Assign(0);
    attributes.attribute_loaders[0].byte_count.Assign(12);
    attributes.attribute_loaders[0].component_count.Assign(1);
    attributes.base_address.Assign(0x20000000 / 16);
    pipeline.index_array.offset.Assign(kIndices);
    pipeline.index_array.format.Assign(decltype(pipeline.index_array.format.Value())::SHORT);
    pipeline.triangle_topology.Assign(Pica::PipelineRegs::TriangleTopology::List);
    auto& vs = env.regs.internal.vs;
    vs.max_input_attribute_index.Assign(1);
    vs.input_attribute_to_register_map_low = 0x10;
    vs.output_mask.Assign(3);
    auto& rast = env.regs.internal.rasterizer;
    rast.vs_output_total.Assign(2);
    rast.vs_output_attributes[0].raw = 0x03020100;
    rast.vs_output_attributes[1].raw = 0x0B0A0908;
    rast.viewport_size_x.Assign(Raw24(width / 2.0f));
    rast.viewport_size_y.Assign(Raw24(height / 2.0f));
    env.regs.internal.framebuffer.framebuffer.width.Assign(width);
    env.regs.internal.framebuffer.framebuffer.height.Assign(height - 1);
    const float colour[4] = {0.2f, 0.8f, 0.4f, 1.0f};
    for (int c = 0; c < 4; ++c) {
        env.defaults[1][c] = Pica::f24::FromFloat32(colour[c]);
    }
}

} // namespace T
