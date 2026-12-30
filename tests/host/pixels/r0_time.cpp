// R0, the speed trial of phase 56: the host time of one step of the core's shader interpreter, and of its
// shader JIT beside it. Built by r0.sh against the finished objects of a built core. Not part of the core.
#include <algorithm>
#include <array>
#include <chrono>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <iterator>
#include <string>
#include <vector>
#include "video_core/pica/shader_setup.h"
#include "video_core/pica/shader_unit.h"
#include "video_core/shader/shader_interpreter.h"
#include "video_core/shader/shader_jit.h"

namespace {

constexpr int Vertices = 12000;
constexpr int Runs = 5;

u32 Word(const std::vector<unsigned char>& data, std::size_t offset) {
    u32 value = 0;
    if (offset + 4 > data.size()) {
        std::fprintf(stderr, "shbin too short\n");
        std::exit(2);
    }
    std::memcpy(&value, data.data() + offset, 4); // this Mac is little-endian, as the file is
    return value;
}

// DVLB: header, the offsets of the DVLEs, then the DVLP with the code and the operand descriptors.
u32 Load(const char* path, Pica::ShaderSetup& setup) {
    std::ifstream file(path, std::ios::binary);
    const std::vector<unsigned char> data{std::istreambuf_iterator<char>(file), {}};
    const u32 dvles = Word(data, 4);
    const std::size_t dvlp = 8 + 4 * dvles;
    const std::size_t code = dvlp + Word(data, dvlp + 8);
    const u32 words = Word(data, dvlp + 12);
    const std::size_t descriptors = dvlp + Word(data, dvlp + 16);
    const u32 count = Word(data, dvlp + 20);
    for (u32 i = 0; i < words; ++i) {
        setup.UpdateProgramCode(i, Word(data, code + 4 * i));
    }
    for (u32 i = 0; i < count; ++i) {
        setup.UpdateSwizzleData(i, Word(data, descriptors + 8 * i));
    }
    return Word(data, Word(data, 8) + 8); // main_offset of the first DVLE
}

double Time(Pica::ShaderEngine& engine, Pica::ShaderSetup& setup, u32 entry, int steps,
            float& out_sum) {
    engine.SetupBatch(setup, entry);
    Pica::ShaderUnit unit;
    std::array<double, Runs> ns{};
    for (int run = -1; run < Runs; ++run) { // run -1 warms up
        const auto start = std::chrono::steady_clock::now();
        for (int v = 0; v < Vertices; ++v) {
            const float x = static_cast<float>(v % 100) * 0.01f + 0.1f;
            for (int c = 0; c < 4; ++c) {
                unit.input[0][c] = Pica::f24::FromFloat32(x + 0.25f * c);
                unit.input[1][c] = Pica::f24::FromFloat32(1.0f - x * 0.5f + 0.125f * c);
            }
            engine.Run(setup, unit);
            out_sum += unit.output[0][0][0].ToFloat32();
        }
        const std::chrono::duration<double, std::nano> spent =
            std::chrono::steady_clock::now() - start;
        if (run >= 0) {
            ns[run] = spent.count() / (static_cast<double>(Vertices) * steps);
        }
    }
    std::sort(ns.begin(), ns.end());
    std::printf("  runs %.2f %.2f %.2f %.2f %.2f\n", ns[0], ns[1], ns[2], ns[3], ns[4]);
    return ns[Runs / 2];
}

} // namespace

int main(int argc, char** argv) {
    if (argc != 3) {
        std::fprintf(stderr, "usage: r0_time ten.shbin hundred.shbin\n");
        return 2;
    }
    double slowest = 0;
    float sum = 0;
    for (int shader = 0; shader < 2; ++shader) {
        const int steps = shader == 0 ? 10 : 100;
        Pica::ShaderSetup setup;
        const u32 entry = Load(argv[1 + shader], setup);
        for (int i = 0; i < 8; ++i) {
            for (int c = 0; c < 4; ++c) {
                setup.uniforms.f[i][c] = Pica::f24::FromFloat32(0.1f * (i + 1) + 0.05f * c);
            }
        }
        Pica::Shader::InterpreterEngine interpreter;
        Pica::Shader::JitEngine jit;
        std::printf("%d instructions, interpreter\n", steps);
        const double slow = Time(interpreter, setup, entry, steps, sum);
        std::printf("%d instructions, jit\n", steps);
        const double fast = Time(jit, setup, entry, steps, sum);
        std::printf("R0 %d instructions: interpreter %.2f ns a step, jit %.2f ns a step\n", steps,
                    slow, fast);
        slowest = std::max(slowest, slow);
    }
    const int budget = slowest <= 2.25  ? 200000
                       : slowest <= 4.5 ? 100000
                       : slowest <= 9   ? 50000
                       : slowest <= 18  ? 25000
                                        : 0;
    std::printf("(outputs %g)\nR0 %s %.2f B %d\n", static_cast<double>(sum),
                budget ? "pass" : "fail", slowest, budget);
    return 0;
}
