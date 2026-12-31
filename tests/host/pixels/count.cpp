// The host tests of the drawing count (T1, T2 and T5 of phase 58). The judge is Azahar's interpreter with 0073's
// first counting run, every register cleared before each vertex; every NaN is one value. Built by build.sh against the
// core's own files of the count; LAZPY_FAULT plants their faults. Usage: count bits|shaders|mesh [groups].
// Exit 1 if anything differs; prints a hash of what was counted, equal for every build that counts the same.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <memory>
#include <string>
#include <utility>
#include <vector>

#include "env.h"
#include "judge.h"
#include "video_core/pica/lazpy_count.h"
#include "video_core/pica/lazpy_pixels.h"
#include "video_core/pica/lazpy_shader.h"
#include "video_core/pica/shader_unit.h"
#include "video_core/pica/vertex_loader.h"

namespace {

using Pica::f24;
namespace Px = LazPy::Pixels;
namespace Count = LazPy::Count;

u64 g_seed = 1;
u64 Next() { // splitmix64: the same numbers from every compiler
    u64 z = (g_seed += 0x9E3779B97F4A7C15ull);
    z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ull;
    z = (z ^ (z >> 27)) * 0x94D049BB133111EBull;
    return z ^ (z >> 31);
}
u32 Below(u32 n) {
    return static_cast<u32>(Next() % n);
}

float FromBits(u32 bits) {
    float v;
    std::memcpy(&v, &bits, 4);
    return v;
}
float Value() {
    const u32 r = static_cast<u32>(Next());
    switch (Below(9)) {
    case 0:
        return FromBits(r);
    case 1:
        return static_cast<float>(static_cast<s32>(r % 2001) - 1000) / 256.0f;
    case 2:
        return FromBits(0x7FC00000u | (r & 0x803FFFFFu)); // NaN
    case 3:
        return FromBits(0x7F800000u | (r & 0x80000000u)); // infinity
    case 4:
        return FromBits(r & 0x80000000u); // zero of either sign
    case 5:
        return FromBits(r & 0x807FFFFFu); // denormal
    case 6:
        return static_cast<float>(static_cast<s32>(r % 401) - 200); // an address offset
    case 7:
        return 1.0f + static_cast<float>(r % 4096) * 0x1p-23f; // where a fused add rounds differently
    default:
        return FromBits((r & 0x807FFFFFu) | (((r >> 3) % 64 + 96) << 23));
    }
}

u64 g_hash = 0xCBF29CE484222325ull;
u64 g_bad = 0;
void Hash(u32 v) {
    g_hash = (g_hash ^ v) * 0x100000001B3ull;
}
u32 Canon(float v) {
    u32 bits;
    std::memcpy(&bits, &v, 4);
    return v != v ? 0x7FC00000u : bits;
}

// ---------------------------------------------------------------------------------------------------------- encoding

constexpr u32 kIdentity = 0xF | (0x360u) | (0x360u << 9) | (0x360u << 18); // descriptor 0: xyzw, all written
u32 Arith(u32 op, u32 dest, u32 src1, u32 src2, u32 desc = 0, u32 addr = 0) {
    return op << 26 | dest << 21 | addr << 19 | src1 << 12 | src2 << 7 | desc;
}
u32 Flow(u32 op, u32 dest, u32 num, u32 id = 0, u32 refx = 0, u32 refy = 0) {
    return op << 26 | refx << 25 | refy << 24 | id << 22 | dest << 10 | num;
}
constexpr u32 kEnd = 0x22u << 26;
constexpr u32 V0 = 0x00, R0 = 0x10, C0 = 0x20; // source registers
constexpr u32 O0 = 0x00, T0 = 0x10;            // destinations

const u32 kArithmetic[] = {0x00, 0x01, 0x02, 0x03, 0x05, 0x06, 0x08, 0x09, 0x0A, 0x0B,
                           0x0C, 0x0D, 0x0E, 0x0F, 0x12, 0x13, 0x18, 0x1A, 0x1B, 0x2E, 0x30, 0x38};
const char* kNames[] = {"add",  "dp3",  "dp4",  "dph", "ex2", "lg2",  "mul",  "sge", "slt", "flr",  "max",
                        "min",  "rcp",  "rsq",  "mova", "mov", "dphi", "sgei", "slti", "cmp", "madi", "mad"};

// A source that holds something: an input, one of the temporaries r0-r3 (r3 is written only by the shader's own
// instructions, so what a vertex finds there shows whether it was cleared), or, in a field wide enough, a uniform.
u32 Source(bool wide) {
    const u32 kind = Below(wide ? 3 : 2);
    return kind == 0 ? V0 + Below(4) : kind == 1 ? R0 + Below(4) : C0 + Below(96);
}

u32 RandomArithmetic(u32 op) {
    const u32 dest = Below(2) ? O0 + Below(4) : T0 + Below(4);
    const u32 addr = Below(4);
    if (op == 0x38) {
        return 7u << 29 | dest << 24 | addr << 22 | Source(false) << 17 | Source(true) << 10 | Source(false) << 5 |
               Below(32);
    }
    if (op == 0x30) {
        return 6u << 29 | dest << 24 | addr << 22 | Source(false) << 17 | Source(false) << 12 | Source(true) << 5 |
               Below(32);
    }
    if (op == 0x2E) {
        return (0x2Eu >> 1) << 27 | Below(8) << 24 | Below(8) << 21 | addr << 19 | Source(true) << 12 |
               Source(false) << 7 | Below(128);
    }
    if (op == 0x18 || op == 0x1A || op == 0x1B) { // the inverted forms: the wide field is the second
        return op << 26 | dest << 21 | addr << 19 | Source(false) << 14 | Source(true) << 7 | Below(128);
    }
    return Arith(op, dest, Source(true), Source(false), Below(128), addr);
}

void RandomUniforms(Pica::ShaderSetup& setup) {
    for (int i = 0; i < 96; ++i) {
        for (int c = 0; c < 4; ++c) {
            setup.uniforms.f[i][c] = f24::FromFloat32(Value());
        }
    }
    for (auto& b : setup.uniforms.b) {
        b = Below(2) != 0;
    }
    for (auto& i : setup.uniforms.i) {
        i = Common::Vec4<u8>(static_cast<u8>(Below(4)), static_cast<u8>(Below(256)), static_cast<u8>(Below(256)), 0);
    }
}

// ---------------------------------------------------------------------------------------------------- one comparison

u64 g_vertices = 0;

struct Result {
    u32 regs[32][4]; // temporaries, then outputs
    u32 cc[2], a[3], steps;
};

void Clear(Pica::ShaderUnit& unit) {
    unit.address_registers[0] = unit.address_registers[1] = unit.address_registers[2] = 0;
    unit.conditional_code[0] = unit.conditional_code[1] = false;
    unit.input = {};
    unit.temporary = {};
    unit.output = {};
    unit.output_bank = false;
}

Result Read(const Pica::ShaderUnit& unit, u32 steps) {
    Result r;
    for (int i = 0; i < 16; ++i) {
        for (int c = 0; c < 4; ++c) {
            r.regs[i][c] = Canon(unit.temporary[i][c].ToFloat32());
            r.regs[16 + i][c] = Canon(unit.output[0][i][c].ToFloat32());
        }
    }
    r.cc[0] = unit.conditional_code[0];
    r.cc[1] = unit.conditional_code[1];
    for (int i = 0; i < 3; ++i) {
        r.a[i] = static_cast<u32>(unit.address_registers[i]);
    }
    r.steps = steps;
    return r;
}

u64 g_groups = 0, g_split = 0; // groups of 8, and those that parted at a branch

template <int W>
Result Read(const LazPy::Decoded::Lanes<W>& lanes, int l, u32 steps) {
    Result r;
    for (int i = 0; i < 16; ++i) {
        for (int c = 0; c < 4; ++c) {
            r.regs[i][c] = Canon(lanes.r[16 + i][c][l]);
            r.regs[16 + i][c] = Canon(lanes.r[32 + i][c][l]);
        }
    }
    r.cc[0] = lanes.cc[0][l];
    r.cc[1] = lanes.cc[1][l];
    r.a[0] = static_cast<u32>(lanes.a[0][l]);
    r.a[1] = static_cast<u32>(lanes.a[1][l]);
    r.a[2] = static_cast<u32>(lanes.aL);
    r.steps = steps;
    return r;
}

void Same(const char* what, int width, int l, const Result& got, const Result& wanted) {
    if (std::memcmp(&got, &wanted, sizeof(Result)) != 0 && g_bad++ < 4) {
        const u32* a = reinterpret_cast<const u32*>(&got);
        const u32* b = reinterpret_cast<const u32*>(&wanted);
        std::size_t i = 0;
        while (a[i] == b[i]) {
            ++i;
        }
        std::printf("DIFF %s, %d wide, lane %d word %zu: got %08x, the judge %08x\n", what, width, l, i, a[i], b[i]);
    }
}

// Runs 8 inputs from `entry` through the judge, and through the count's shader side by side and each alone, and
// compares every register.
void Compare(const char* what, Pica::ShaderSetup& setup, u32 entry, const float (&in)[8][4][4]) {
    static const Pica::Shader::JudgeEngine judge;
    static Pica::ShaderUnit unit;
    static auto program = std::make_unique<LazPy::Decoded::Program>();
    static LazPy::Decoded::Lanes<8> eight;
    static LazPy::Decoded::Lanes<1> one;
    const u64 code = setup.GetProgramCodeHash();
    const u64 swizzle = setup.GetSwizzleDataHash();
    if (program->code_hash != code || program->swizzle_hash != swizzle) {
        *program = {};
        program->code_hash = code;
        program->swizzle_hash = swizzle;
    }
    setup.entry_point = entry;
    const auto load = [&in](auto& lanes, int lane, int from) {
        for (int r = 0; r < 4; ++r) {
            for (int c = 0; c < 4; ++c) {
                lanes.r[r][c][lane] = in[from][r][c];
            }
        }
    };
    Result wanted[8];
    for (int l = 0; l < 8; ++l) {
        Clear(unit);
        for (int r = 0; r < 4; ++r) {
            for (int c = 0; c < 4; ++c) {
                unit.input[r][c] = f24::FromFloat32(in[l][r][c]);
            }
        }
        u32 steps = 0;
        judge.RunCounted(setup, unit, steps);
        wanted[l] = Read(unit, steps);
        const u32* words = reinterpret_cast<const u32*>(&wanted[l]);
        for (std::size_t i = 0; i < sizeof(Result) / 4; ++i) {
            Hash(words[i]);
        }
    }
    eight.Clear();
    for (int l = 0; l < 8; ++l) {
        load(eight, l, l);
    }
    const u32 together = LazPy::Decoded::Run(*program, setup, eight, entry);
    g_groups++;
    g_split += together == LazPy::Decoded::kDiverged;
    for (int l = 0; l < 8; ++l) {
        if (together != LazPy::Decoded::kDiverged) {
            Same(what, 8, l, Read(eight, l, together), wanted[l]);
        }
        one.Clear();
        load(one, 0, l);
        const u32 steps = LazPy::Decoded::Run(*program, setup, one, entry);
        Same(what, 1, l, Read(one, 0, steps), wanted[l]);
    }
    g_vertices += 8;
}

void Load(Pica::ShaderSetup& setup, const std::vector<u32>& code) {
    for (u32 i = 0; i < 256; ++i) {
        setup.UpdateProgramCode(i, i < code.size() ? code[i] : kEnd);
    }
}

void Inputs(float (&in)[8][4][4], bool same_group) {
    for (int l = 0; l < 8; ++l) {
        for (int r = 0; r < 4; ++r) {
            for (int c = 0; c < 4; ++c) {
                in[l][r][c] = (same_group && l > 0 && Below(8) != 0) ? in[0][r][c] : Value();
            }
        }
    }
}

// --------------------------------------------------------------------------------------------------------- the tests

void Instructions(Pica::ShaderSetup& setup, u32 groups) {
    static float in[8][4][4];
    for (std::size_t k = 0; k < std::size(kArithmetic); ++k) {
        const u64 before = g_bad;
        for (u32 batch = 0; batch < groups / 128; ++batch) {
            RandomUniforms(setup);
            for (u32 d = 1; d < 128; ++d) {
                setup.UpdateSwizzleData(d, static_cast<u32>(Next()));
            }
            std::vector<u32> code = {Arith(0x13, T0 + 0, V0 + 0, 0), Arith(0x13, T0 + 1, V0 + 1, 0),
                                     Arith(0x13, T0 + 2, V0 + 2, 0), Arith(0x12, 0, V0 + 3, 0)};
            for (int i = 0; i < 4; ++i) {
                code.push_back(RandomArithmetic(kArithmetic[k]));
            }
            code.push_back(kEnd);
            Load(setup, code);
            for (int group = 0; group < 128; ++group) {
                Inputs(in, false);
                Compare(kNames[k], setup, 0, in);
            }
        }
        std::printf("instruction %-5s %s\n", kNames[k], g_bad == before ? "equal" : "DIFFERS");
    }
    setup.UpdateSwizzleData(0, kIdentity);
}

// Random programs of arithmetic and all flow instructions, with jumps in both directions and stacks that overflow.
void Flows(Pica::ShaderSetup& setup) {
    static float in[8][4][4];
    const u64 before = g_bad;
    constexpr u32 kLength = 24;
    for (u32 program = 0; program < 4000; ++program) {
        RandomUniforms(setup);
        std::vector<u32> code;
        for (u32 i = 0; i < kLength; ++i) {
            const u32 dest = 1 + Below(kLength);
            switch (Below(16)) {
            case 0:
                code.push_back(Flow(0x2C, dest, 0, Below(4), Below(2), Below(2))); // jmpc
                break;
            case 1:
                code.push_back(Flow(0x2D, dest, Below(2), Below(16))); // jmpu
                break;
            case 2:
                code.push_back(Flow(0x24, dest, 1 + Below(4))); // call
                break;
            case 3:
                code.push_back(Flow(0x25, dest, 1 + Below(4), Below(4), Below(2), Below(2))); // callc
                break;
            case 4:
                code.push_back(Flow(0x26, dest, 1 + Below(4), Below(16))); // callu
                break;
            case 5:
                code.push_back(Flow(0x27, std::min(kLength, i + 2 + Below(4)), Below(4), Below(16))); // ifu
                break;
            case 6:
                code.push_back(Flow(0x28, std::min(kLength, i + 2 + Below(4)), Below(4), Below(4), Below(2),
                                    Below(2))); // ifc
                break;
            case 7:
                code.push_back(Flow(0x29, std::min(kLength, i + 1 + Below(4)), 0, Below(4))); // loop
                break;
            case 8:
                code.push_back(0x20u << 26); // break
                break;
            case 9:
                code.push_back(Flow(0x23, 0, 0, Below(4), Below(2), Below(2))); // breakc
                break;
            case 10:
                code.push_back(Below(4) == 0 ? kEnd : 0x21u << 26); // end, nop
                break;
            case 11:
                code.push_back(Arith(0x2E, 0, V0 + Below(4), V0 + Below(4)) | Below(6) << 24 | Below(6) << 21); // cmp
                break;
            default:
                code.push_back(Arith(0x00, Below(2) ? O0 + Below(4) : T0 + Below(4), Below(2) ? R0 + Below(4) : C0 + Below(8),
                                     Below(2) ? V0 + Below(4) : R0 + Below(4), 0, Below(4)));
                break;
            }
        }
        code.push_back(kEnd);
        Load(setup, code);
        for (int group = 0; group < 8; ++group) {
            Inputs(in, group < 6);
            Compare("flow", setup, 0, in);
        }
    }
    std::printf("random programs with flow %s\n", g_bad == before ? "equal" : "DIFFERS");
}

// ------------------------------------------------------------------------------------------------- the count itself

// What a draw of a list of triangles must give, from the judge's positions alone: the register that holds the position
// and what the list has used before are the test's to say.
struct Expected {
    bool counted = false;
    u32 stride = 0, vertices = 0;
    s64 area = 0, cost = 0;
    u64 steps = 0; // that the draw adds to the list's
};

Px::View ViewOf(const T::Env& env) {
    const auto& framebuffer = env.regs.internal.framebuffer.framebuffer;
    Px::View view;
    view.half_width = framebuffer.GetWidth() / 2.0f;
    view.half_height = framebuffer.GetHeight() / 2.0f;
    view.right = static_cast<s32>(framebuffer.GetWidth());
    view.bottom = static_cast<s32>(framebuffer.GetHeight());
    return view;
}

Px::Position Judge(T::Env& env, int position, u32 index, u32 vertex, u32& steps) {
    static const Pica::Shader::JudgeEngine judge;
    static Pica::ShaderUnit unit;
    const auto loader = Pica::VertexLoader(T::Mem(), env.regs.internal.pipeline);
    Pica::AttributeBuffer input{};
    loader.LoadVertex(env.regs.internal.pipeline.vertex_attributes.GetPhysicalBaseAddress(), index, vertex, input,
                      env.defaults);
    Clear(unit);
    unit.LoadInput(env.regs.internal.vs, input);
    env.vs_setup.entry_point = env.regs.internal.vs.main_offset;
    steps = 0;
    judge.RunCounted(env.vs_setup, unit, steps);
    const auto& out = unit.output[0][position];
    return {out[0].ToFloat32(), out[1].ToFloat32(), out[2].ToFloat32(), out[3].ToFloat32()};
}

u32 VertexOf(bool indexed, u32 index) {
    return indexed ? reinterpret_cast<const u16*>(T::ram + T::kIndices)[index] : index;
}

Expected Expect(T::Env& env, int position, bool indexed, u32 triangles, u64 used) {
    Expected e;
    u32 steps = 0;
    Judge(env, position, 0, VertexOf(indexed, 0), steps);
    e.stride = Px::Stride(triangles, steps + Px::kLoad, static_cast<s64>(used));
    e.cost = static_cast<s64>(triangles) * Px::kLeast;
    if (e.stride == 0) {
        e.vertices = 1;
        e.steps = steps + Px::kLoad;
        return e;
    }
    std::vector<u32> list; // the last 64 vertices that ran
    std::vector<Px::Position> results;
    std::vector<s64> areas;
    u32 next = 0;
    const Px::View view = ViewOf(env);
    for (u32 t = 0; t < triangles; t += e.stride) {
        Px::Position corner[3];
        for (u32 n = 0; n < 3; ++n) {
            const u32 index = t * 3 + n;
            const u32 vertex = VertexOf(indexed, index);
            std::size_t at = 0;
            while (at < list.size() && list[at] != vertex) {
                ++at;
            }
            if (indexed && at < list.size()) {
                corner[n] = results[at];
                continue;
            }
            corner[n] = Judge(env, position, index, vertex, steps);
            e.vertices++;
            e.steps += steps + Px::kLoad;
            if (indexed) {
                if (list.size() < 64) {
                    list.push_back(vertex);
                    results.push_back(corner[n]);
                } else {
                    list[next] = vertex;
                    results[next] = corner[n];
                    next = (next + 1) % 64;
                }
            }
        }
        areas.push_back(Px::Area(corner[0], corner[1], corner[2], view));
    }
    const Px::Count count = Px::Weigh(areas, triangles, e.stride);
    e.counted = true;
    e.area = count.area;
    e.cost = count.cost;
    return e;
}

u64 g_draws = 0;
// One draw of the core's count against the judge's.
void Draw(const std::string& name, T::Env& env, Count::List& list, int position, bool indexed, u32 triangles,
          bool say = false) {
    env.regs.internal.pipeline.num_vertices = triangles * 3;
    const u64 used = list.steps;
    const s64 pixels = list.pixel_cost;
    const Expected e = Expect(env, position, indexed, triangles, used);
    const Count::Result r = Count::Draw(list, env.regs.internal, T::Mem(), env.vs_setup, env.defaults, indexed, triangles);
    // A draw past the budget of a shader the list knows runs no vertex.
    const bool skipped = !e.counted && !r.counted && r.vertices == 0 && list.steps == used;
    const bool same = r.counted == e.counted && (skipped || (r.stride == e.stride || !e.counted)) &&
                      (skipped || (r.vertices == e.vertices && list.steps - used == e.steps)) && r.area == e.area &&
                      r.cost == e.cost && list.pixel_cost - pixels == e.cost - static_cast<s64>(triangles) * Px::kLeast;
    ++g_draws;
    if (!same) {
        ++g_bad;
    }
    if (!same || say) {
        std::printf("draw %-34s %s counted %d/%d k %u/%u vertices %u/%u area %lld/%lld steps %llu/%llu\n", name.c_str(),
                    same ? "equal  " : "DIFFERS", r.counted, e.counted, r.stride, e.stride, r.vertices, e.vertices,
                    (long long)r.area, (long long)e.area, (unsigned long long)(list.steps - used),
                    (unsigned long long)e.steps);
    }
    for (const u64 v : {static_cast<u64>(r.counted), static_cast<u64>(r.vertices), static_cast<u64>(r.area),
                        static_cast<u64>(r.cost), list.steps}) {
        Hash(static_cast<u32>(v));
    }
}

// Triangles in `ram`: three corners each, x y z of clip space with w 1.
struct Mesh {
    std::vector<float> corners;
    std::vector<u16> indices; // empty: not indexed
    u32 Triangles() const {
        return static_cast<u32>((indices.empty() ? corners.size() / 3 : indices.size()) / 3);
    }
    void Put(T::Env& env) const {
        std::memcpy(T::ram, corners.data(), corners.size() * sizeof(float));
        std::memcpy(T::ram + T::kIndices, indices.data(), indices.size() * sizeof(u16));
    }
};

float Uniform01() {
    return static_cast<float>(Next() % 1000000) / 1000000.0f;
}

void Triangle(Mesh& mesh, float x, float y, float width, float height) {
    for (const float v : {x, y, -0.5f, x + width, y, -0.5f, x, y + height, -0.5f}) {
        mesh.corners.push_back(v);
    }
}

// A grid of `columns` x `rows` quads over the target; the height of row r is `height(r)` parts of the whole.
template <typename F>
Mesh Grid(u32 columns, u32 rows, F height, bool indexed) {
    std::vector<float> y = {0.0f};
    for (u32 r = 0; r < rows; ++r) {
        y.push_back(y.back() + height(r));
    }
    const float total = y.back();
    std::vector<float> points;
    for (u32 r = 0; r <= rows; ++r) {
        for (u32 c = 0; c <= columns; ++c) {
            const bool edge = c == 0 || c == columns;
            points.push_back(-1.0f + 2.0f * (c + (edge ? 0.0f : 0.3f * (Uniform01() - 0.5f))) / columns);
            points.push_back(-1.0f + 2.0f * y[r] / total);
            points.push_back(-0.5f);
        }
    }
    Mesh mesh;
    for (u32 r = 0; r < rows; ++r) {
        for (u32 c = 0; c < columns; ++c) {
            const u16 a = static_cast<u16>(r * (columns + 1) + c);
            const u16 b = a + 1, d = static_cast<u16>(a + columns + 1), e = d + 1;
            for (const u16 i : {a, b, d, b, e, d}) {
                mesh.indices.push_back(i);
            }
        }
    }
    if (indexed) {
        mesh.corners = points;
    } else {
        for (const u16 i : mesh.indices) {
            mesh.corners.insert(mesh.corners.end(), points.begin() + 3 * i, points.begin() + 3 * i + 3);
        }
        mesh.indices.clear();
    }
    return mesh;
}

s64 CostOf(s64 area) {
    return std::max(Px::kLeast, Px::kPerPixel * area / Px::kPixel);
}

// The shader that moves position and colour out: 3 steps.
void MoveShader(T::Env& env) {
    Load(env.vs_setup, {Arith(0x13, O0, V0, 0), Arith(0x13, O0 + 1, V0 + 1, 0), kEnd});
    env.vs_setup.UpdateSwizzleData(0, kIdentity);
    env.regs.internal.vs.main_offset.Assign(0);
}

void Thinned() {
    T::Env env;
    T::SetRegs(env, 1024, 1024);
    MoveShader(env);
    const Px::View view = ViewOf(env);
    // Every triangle's cost, as a count that ran all of them would add it.
    const auto full = [&](const Mesh& mesh) {
        std::vector<s64> costs;
        for (u32 t = 0; t < mesh.Triangles(); ++t) {
            Px::Position p[3];
            for (u32 n = 0; n < 3; ++n) {
                const float* v = &mesh.corners[3 * (mesh.indices.empty() ? 3 * t + n : mesh.indices[3 * t + n])];
                p[n] = {v[0], v[1], v[2], 1.0f};
            }
            costs.push_back(CostOf(Px::Area(p[0], p[1], p[2], view)));
        }
        return costs;
    };
    const auto one = [&](const char* name, const Mesh& mesh, double limit) {
        mesh.Put(env);
        Count::List list;
        const bool indexed = !mesh.indices.empty();
        Draw(name, env, list, 0, indexed, mesh.Triangles(), true);
        s64 truth = 0;
        for (const s64 cost : full(mesh)) {
            truth += cost;
        }
        const s64 got = list.pixel_cost + static_cast<s64>(mesh.Triangles()) * Px::kLeast;
        const double error = 100.0 * (static_cast<double>(got) / truth - 1.0);
        const bool ok = limit == 0 || std::fabs(error) <= limit;
        std::printf("thinned %-22s %5u triangles: %+6.1f %% of the full count%s\n", name, mesh.Triangles(), error,
                    limit == 0 ? " (no limit)" : ok ? "" : " OVER THE LIMIT");
        g_bad += !ok;
    };
    g_seed = 11;
    // Even: rows of one height. Uneven: rows that grow as ground seen from a camera does, so that the areas' standard
    // deviation is about their mean; in the mesh's own order.
    const auto even = [](u32) { return 1.0f; };
    const auto uneven = [](u32 r) { return std::pow(1.075f, static_cast<float>(r)); };
    one("even", Grid(50, 100, even, false), 10);
    const Mesh rough = Grid(80, 60, uneven, false);
    one("uneven", rough, 15);
    one("uneven, indexed", Grid(80, 60, uneven, true), 15);
    one("even, indexed", Grid(100, 100, even, true), 10);
    // Small enough that every triangle runs, so that neighbours share vertices: which of them the list of 64 still
    // holds, and so what runs, must be as if they ran one by one.
    one("small, indexed", Grid(15, 5, even, true), 1);
    {
        const u32 triangles = 5130, k = (triangles + Px::kCap - 1) / Px::kCap;
        Mesh stripes;
        for (u32 t = 0; t < triangles; ++t) {
            const float side = t % k == 0 ? 0.2f : 0.02f;
            Triangle(stripes, -0.9f + 1.6f * Uniform01(), -0.9f + 1.6f * Uniform01(), side, side);
        }
        one("stripes of period k", stripes, 0);
    }
    // The odds of the cap: a mesh's triangles in 1,000 other orders, weighed as the core weighs them.
    const auto odds = [&](const char* name, const Mesh& mesh) {
        std::vector<std::pair<s64, s64>> order; // each triangle's area and cost
        double truth = 0;
        for (u32 t = 0; t < mesh.Triangles(); ++t) {
            Px::Position p[3];
            for (u32 n = 0; n < 3; ++n) {
                const float* v = &mesh.corners[3 * (mesh.indices.empty() ? 3 * t + n : mesh.indices[3 * t + n])];
                p[n] = {v[0], v[1], v[2], 1.0f};
            }
            const s64 area = Px::Area(p[0], p[1], p[2], view);
            order.emplace_back(area, CostOf(area));
            truth += CostOf(area);
        }
        const u32 n = mesh.Triangles(), stride = (n + Px::kCap - 1) / Px::kCap;
        double mean = truth / n, spread = 0;
        for (const auto& triangle : order) {
            spread += (triangle.second - mean) * (triangle.second - mean);
        }
        std::vector<s64> areas;
        double sum = 0, squares = 0;
        u32 over = 0;
        for (int round = 0; round < 1000; ++round) {
            for (u32 i = n - 1; i > 0; --i) {
                std::swap(order[i], order[Below(i + 1)]);
            }
            areas.clear();
            for (u32 i = 0; i < n; i += stride) {
                areas.push_back(order[i].first);
            }
            const double error = Px::Weigh(areas, n, stride).cost / truth - 1.0;
            sum += error;
            squares += error * error;
            over += std::fabs(error) > 0.15;
        }
        std::printf("odds %s: %u of %u triangles, costs vary %.2f of their mean: mean error %+.1f %%, standard deviation "
                    "%.1f %%, %u of 1000 orders more than 15 %% off\n",
                    name, (n + stride - 1) / stride, n, std::sqrt(spread / n) / mean, sum / 10, 100 * std::sqrt(squares / 1000),
                    over);
    };
    odds("uneven", rough);
    // 990 triangles of 20 pixels and 10 of 5,000, so k = 6. Two large ones are among those run (0 and 6), eight are
    // not: fewer than 4, so each of the two counts once. The cost by hand, in thousandths of a tick: a large one is
    // 5,000 x 1,580 once and 39,300 for each of the 5 more it stands for; the other 165 run are 39,300 for each of
    // theirs, 6 and the last one 4.
    {
        Mesh few;
        for (u32 t = 0; t < 1000; ++t) {
            const bool big = t <= 9 && t != 8;
            const bool also = t == 11;
            const float width = (big || also) ? 100.0f : 8.0f, height = (big || also) ? 100.0f : 5.0f; // pixels
            const float x = static_cast<float>(t % 50) * 16.0f, y = static_cast<float>(t / 50) * 16.0f;
            Triangle(few, x / 512 - 1, y / 512 - 1, width / 512, height / 512);
        }
        few.Put(env);
        Count::List list;
        Draw("ten large triangles", env, list, 0, false, 1000, true);
        const s64 got = list.pixel_cost + 1000 * Px::kLeast;
        const s64 by_hand = 2 * (5'000 * Px::kPerPixel + 5 * Px::kLeast) + (164 * 6 + 4) * Px::kLeast;
        std::printf("thinned ten large triangles: cost %lld, by hand %lld\n", (long long)got, (long long)by_hand);
        g_bad += got != by_hand;
        odds("ten large", few);
    }
}

// An attribute that the shader reads and no loader fills (and no fixed value): it reads zero, whatever the computer's
// memory held. The stack under the count is filled first, so that a vertex that keeps a part of it shows.
[[gnu::noinline]] void FillStack() {
    volatile float junk[1 << 18];
    for (auto& v : junk) {
        v = 0.5f;
    }
}

void Unfilled() {
    T::Env env;
    T::SetRegs(env);
    auto& attributes = env.regs.internal.pipeline.vertex_attributes;
    attributes.max_attribute_index.Assign(2);
    env.regs.internal.vs.max_input_attribute_index.Assign(2);
    env.regs.internal.vs.input_attribute_to_register_map_low = 0x210;
    env.regs.internal.pipeline.num_vertices = 3;
    Load(env.vs_setup, {Arith(0x00, O0, V0, V0 + 2), Arith(0x13, O0 + 1, V0 + 1, 0), kEnd});
    env.vs_setup.UpdateSwizzleData(0, kIdentity);
    env.regs.internal.vs.main_offset.Assign(0);
    const float half[9] = {-1, -1, -0.5f, 1, -1, -0.5f, -1, 1, -0.5f}; // half of the 240 x 400 target
    std::memcpy(T::ram, half, sizeof(half));
    const s64 wanted = 48'000 * Px::kPixel;
    Count::List list;
    FillStack();
    const Count::Result drawn = Count::Draw(list, env.regs.internal, T::Mem(), env.vs_setup, env.defaults, false, 1);
    FillStack();
    const Count::Covered covered =
        Count::Cover(list, env.regs.internal, T::Mem(), env.vs_setup, env.defaults, false);
    const bool same = drawn.area == wanted && covered.followed && covered.area == wanted;
    std::printf("draw %-34s %s pixels %lld, all of the draw %lld, by hand 48000\n", "an attribute nothing fills",
                same ? "equal  " : "DIFFERS", (long long)(drawn.area / Px::kPixel), (long long)(covered.area / Px::kPixel));
    g_bad += !same;
    g_draws++;
    Hash(static_cast<u32>(drawn.area));
    Hash(static_cast<u32>(covered.area));
}

// The shaders of T2 and the two of T1 that show what a vertex keeps of the one before it.
void Shaders() {
    const u32 add = 0x00, mov = 0x13, dp4 = 0x02;
    g_seed = 23;
    T::Env env;
    T::SetRegs(env);
    // An indexed mesh with corners inside and outside the target.
    Mesh mesh = Grid(30, 30, [](u32 r) { return 1.0f + (r % 5); }, true);
    for (float& v : mesh.corners) {
        v = v * 1.1f;
    }
    mesh.Put(env);
    auto& uniforms = env.vs_setup.uniforms;
    uniforms = {}; // a shader here reads constants that nothing below sets (the loop: c12 on)
    for (int r = 0; r < 4; ++r) {
        for (int c = 0; c < 4; ++c) {
            uniforms.f[r][c] = f24::FromFloat32(r == c ? 0.9f : 0.0f);
            uniforms.f[10 + r][c] = f24::FromFloat32(c == r ? 0.01f : 0.0f);
        }
    }
    uniforms.i[0] = Common::Vec4<u8>(5, 2, 3, 0);
    uniforms.b[0] = true;
    struct Shader {
        const char* name;
        std::vector<u32> code;
        u32 entry;
        u32 mask;     // of the outputs
        int position; // the register
    };
    const std::vector<u32> two = [&] {
        std::vector<u32> code = {Arith(mov, O0, V0, 0), Arith(mov, O0 + 1, V0 + 1, 0), kEnd};
        for (int i = 0; i < 90; ++i) { // the second entry point, at 3
            code.push_back(Arith(add, T0 + 9, C0 + 11, R0 + 9));
        }
        code.push_back(Arith(add, O0, V0, R0 + 9));
        code.push_back(kEnd);
        return code;
    }();
    const std::vector<Shader> shaders = {
        {"a loop", {Flow(0x29, 2, 0, 0), Arith(add, T0, C0 + 10, R0, 0, 3), Arith(add, T0 + 1, C0 + 12, R0 + 1),
                    Arith(add, O0, V0, R0), kEnd}, 0, 3, 0},
        {"a call", {Flow(0x24, 3, 2), Arith(add, O0, V0, R0), kEnd, Arith(add, T0, C0 + 10, C0 + 11),
                    Arith(add, T0, R0, R0)}, 0, 3, 0},
        {"a jump on a uniform", {Flow(0x2D, 2, 0, 0), Arith(add, O0, V0, C0 + 10), Arith(mov, O0 + 1, V0, 0), kEnd},
         0, 3, 0},
        {"a matrix picked by an index", {Arith(0x12, 0, V0 + 1, 0), Arith(dp4, O0, C0 + 0, V0, 0, 1),
                                         Arith(dp4, O0 + 1, C0 + 1, V0, 0, 1), Arith(dp4, O0 + 2, C0 + 2, V0, 0, 1),
                                         Arith(dp4, O0 + 3, C0 + 3, V0, 0, 1), kEnd}, 0, 3, 0},
        {"two entry points, the long one", two, 3, 3, 0},
        {"two entry points, the short one", two, 0, 3, 0},
        {"position from another register", {Arith(mov, O0 + 2, V0, 0), Arith(mov, O0, V0 + 1, 0), kEnd}, 0, 5, 2},
        // What a shader reads without writing it: a temporary, then the address register and the condition codes.
        {"a register never written", {Arith(add, O0, R0 + 3, V0), Arith(mov, T0 + 3, C0 + 13, 0), kEnd}, 0, 3, 0},
        {"an address never set", {Arith(dp4, O0, C0 + 0, V0, 0, 1), Arith(dp4, O0 + 1, C0 + 1, V0, 0, 1),
                                  Arith(mov, O0 + 2, V0, 0), Arith(0x12, 0, V0 + 1, 0), kEnd}, 0, 3, 0},
        // Vertices left of the middle take one side and the rest the other, so that a group of 8 parts.
        {"a branch per vertex", {Arith(0x2E, 0, C0 + 14, V0, 0) | 2u << 24 | 2u << 21, Flow(0x28, 3, 1, 2, 1, 0),
                                 Arith(add, O0, V0, C0 + 13), Arith(add, O0, V0, R0), kEnd}, 0, 3, 0},
    };
    uniforms.f[13][0] = f24::FromFloat32(0.3f);
    uniforms.f[11][3] = f24::FromFloat32(0.0005f);
    auto& vs = env.regs.internal.vs;
    auto& rast = env.regs.internal.rasterizer;
    const auto use = [&](const Shader& s) {
        Load(env.vs_setup, s.code);
        env.vs_setup.UpdateSwizzleData(0, kIdentity);
        vs.main_offset.Assign(s.entry);
        vs.output_mask.Assign(s.mask);
        rast.vs_output_attributes[0].raw = s.position == 0 ? 0x03020100 : 0x0B0A0908;
        rast.vs_output_attributes[1].raw = s.position == 0 ? 0x0B0A0908 : 0x03020100;
    };
    // Each in a list of its own, then all in one list, twice over: the second time the list knows what each costs, and
    // the budget runs out on the way.
    for (const Shader& s : shaders) {
        use(s);
        Count::List list;
        Draw(s.name, env, list, s.position, true, 1800, true);
    }
    Count::List list;
    for (int round = 0; round < 2; ++round) {
        for (const Shader& s : shaders) {
            use(s);
            Draw(std::string("one list, ") + s.name, env, list, s.position, true, 600);
        }
    }
    // The long entry until nothing of it is counted, then the short one, which still is.
    Count::List entries;
    use(shaders[4]);
    for (int i = 0; i < 12; ++i) {
        Draw("long entry, again", env, entries, 0, true, 1800);
    }
    use(shaders[5]);
    Draw("short entry after the long one", env, entries, 0, true, 1800, true);
}

} // namespace

int main(int argc, char** argv) {
    const std::string part = argc > 1 ? argv[1] : "bits";
    const u32 groups = argc > 2 ? static_cast<u32>(std::atoi(argv[2])) : 1024;
    static std::vector<u8> ram(8 << 20);
    T::ram = ram.data();
    T::ram_size = ram.size();
    static Pica::ShaderSetup setup;
    setup.UpdateSwizzleData(0, kIdentity);
    if (part == "bits") {
        Instructions(setup, groups);
        Flows(setup);
        std::printf("groups of 8: %llu, of which parted %llu\n", (unsigned long long)g_groups, (unsigned long long)g_split);
    } else if (part == "shaders") {
        Shaders();
        Unfilled();
    } else if (part == "mesh") {
        Thinned();
    } else {
        std::fprintf(stderr, "no part %s\n", part.c_str());
        return 2;
    }
    std::printf("%s: vertices compared %llu, draws %llu, differences %llu, hash %016llx\n", part.c_str(),
                (unsigned long long)g_vertices, (unsigned long long)g_draws, (unsigned long long)g_bad,
                (unsigned long long)g_hash);
    return g_bad ? 1 : 0;
}
