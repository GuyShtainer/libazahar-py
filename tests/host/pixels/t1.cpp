// T1 of phase 56: the plain part of the drawing count, with no core. It checks itself and prints every result as bits,
// so that run.sh can hold the two machines' output against each other.

#include <cmath>
#include <cstdio>
#include <cstring>
#include <limits>

#include "video_core/pica/lazpy_pixels.h"

using namespace LazPy::Pixels;

static int failures = 0;

static unsigned Bits(float f) {
    unsigned u;
    std::memcpy(&u, &f, 4);
    return std::isnan(f) ? 0x7fc00000u : u;
}

// The viewport is the middle 200 x 120 pixels of a 400 x 240 target, so the viewport's cuts and the box's differ.
static View Middle() {
    View v;
    v.half_width = 100, v.half_height = 60, v.corner_x = 100, v.corner_y = 60, v.right = 400, v.bottom = 240;
    return v;
}

static Position Q(float x, float y, float z = -0.5f) {
    return {x, y, z, 1.0f};
}

struct Case {
    const char* name;
    Position a, b, c;
    int pixels; // -1: the one that is smaller than a pixel
    int cull = 0;
    int box_right = 400;
};

static const Case kCases[] = {
    {"inside", Q(-1, -1), Q(1, -1), Q(-1, 1), 12000},
    {"left", Q(-2, -1), Q(0, -1), Q(-2, 1), 3000},
    {"right", Q(2, -1), Q(0, -1), Q(2, 1), 3000},
    {"bottom", Q(-1, -2), Q(-1, 0), Q(1, -2), 3000},
    {"top", Q(-1, 2), Q(-1, 0), Q(1, 2), 3000},
    {"near", Q(-1, -1), Q(1, -1), Q(-1, 1, -1.5f), 9000},
    {"all_w0", {0, 0, 0, 0}, {1, 0, 0, 0}, {0, 1, 0, 0}, 0},
    {"one_w0", Q(-0.5f, -0.5f), Q(0.5f, -0.5f), {0, 0.5f, 0, 0}, 9000},
    {"box", Q(-1, -1), Q(1, -1), Q(-1, 1), 9000, 0, 200},
    {"cull_cw", Q(-1, -1), Q(1, -1), Q(-1, 1), 0, 1},
    {"cull_ccw", Q(-1, -1), Q(1, -1), Q(-1, 1), 12000, 2},
    {"sliver", Q(0, 0), Q(1.0f / 1600, 0), Q(0, 1.0f / 960), -1},
};

static long long AreaOf(const Case& c, unsigned cuts) {
    View v = Middle();
    v.cull = c.cull;
    v.right = c.box_right;
    v.cuts = cuts;
    return Area(c.a, c.b, c.c, v);
}

int main(int argc, char** argv) {
    // `t1 nocut N` leaves cut N out: the run must fail.
    const unsigned cuts = argc > 2 && !std::strcmp(argv[1], "nocut") ? CutAll & ~(1u << (argv[2][0] - '0')) : CutAll;
    for (const Case& c : kCases) {
        const long long got = AreaOf(c, cuts);
        const long long want = c.pixels < 0 ? 1 : c.pixels * static_cast<long long>(kPixel);
        std::printf("area %s %lld\n", c.name, got);
        if (got != want) {
            std::fprintf(stderr, "FAIL area %s: %lld, wanted %lld\n", c.name, got, want);
            failures++;
        }
    }
    const float inf = std::numeric_limits<float>::infinity();
    const float nan = std::numeric_limits<float>::quiet_NaN();
    const float exps[] = {0.0f, 1.0f, -1.0f, 0.5f, 3.75f, -7.3f, 127.9f, -140.0f, 128.0f, -151.0f, nan};
    const float logs[] = {1.0f, 2.0f, 0.5f, 10.0f, 1.0e-30f, 3.3e38f, 0.75f, 1.4142135f, 0.0f, -1.0f, inf};
    const auto check = [](const char* name, float x, float got, float want) {
        std::printf("%s %08x %08x\n", name, Bits(x), Bits(got));
        const bool same = Bits(got) == Bits(want) || std::fabs(got - want) <= std::fabs(want) * 2.4e-7f;
        if (!same) {
            std::fprintf(stderr, "FAIL %s(%g): %.9g, wanted %.9g\n", name, x, got, want);
            failures++;
        }
    };
    for (float x : exps) {
        check("exp2", x, Exp2(x), std::exp2(x));
    }
    for (float x : logs) {
        check("log2", x, Log2(x), std::log2(x));
    }
    const float movas[] = {3.0e9f, -3.0e9f, nan, 5.9f, -5.9f};
    const int wanted[] = {0, 0, 0, 5, -5};
    for (int i = 0; i < 5; i++) {
        std::printf("mova %08x %d\n", Bits(movas[i]), MovaValue(movas[i]));
        if (MovaValue(movas[i]) != wanted[i]) {
            std::fprintf(stderr, "FAIL mova(%g)\n", movas[i]);
            failures++;
        }
    }
    // Every how many triangles one is run, for a list that has used nothing: by the budget (triangles x 3 x vertex
    // cost in half of it) or by the cap (no draw runs more than 171), whichever is larger.
    const struct {
        unsigned triangles, vertex_cost, wanted;
    } strides[] = {{171, 1, 1}, {172, 1, 2}, {1000, 18, 6}, {20000, 18, 117}, {1000, 100, 24}};
    for (const auto& s : strides) {
        const unsigned got = Stride(s.triangles, s.vertex_cost, 0);
        std::printf("stride %u %u %u\n", s.triangles, s.vertex_cost, got);
        if (got != s.wanted) {
            std::fprintf(stderr, "FAIL stride(%u, %u): %u, wanted %u\n", s.triangles, s.vertex_cost, got, s.wanted);
            failures++;
        }
    }
    return failures ? 1 : 0;
}
