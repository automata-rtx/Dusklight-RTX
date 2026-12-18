#pragma once
#include <cmath>
#include <cstdio>
#include <cstdlib>

// Compiled only into copies of the benchmark translation units.
namespace perf_route {
struct Route {
    float time, x, y, z, tx, ty, tz, slide, yaw;
};
inline Route load() {
    Route r{};
    auto input = std::getenv("DUSK_PERF_ROUTE");
    if (!input || std::sscanf(input, "%f,%f,%f,%f,%f,%f,%f,%f,%f", &r.time, &r.x, &r.y, &r.z,
                              &r.tx, &r.ty, &r.tz, &r.slide, &r.yaw) != 9)
        std::abort();
    return r;
}
inline const Route route = load();
inline double seconds = -1;
inline float px, py, pz, clockTime;
inline int room, layer, twilight, ticks;
inline char stage[32];
inline constexpr double still = 6, sweep = 16, follow = 28, run = 30, finish = 38;

template <class Vec>
void camera(Vec& eye, Vec& center, float& fov) {
    if (seconds >= follow) return;
    const auto& r = route;
    const float dx = r.tx - r.x, dz = r.tz - r.z;
    const float distance = std::sqrt(dx*dx + dz*dz);
    // Two identical six-second laps. Return to the start between laps.
    const float phase = seconds < sweep ? 0.f : float((seconds - sweep) * 6.28318530718 / 6);
    const float slide = r.slide * std::sin(phase);
    const float advance = r.slide * .3f * (1.f - std::cos(phase));
    const float angle = r.yaw * .01745329252f * std::sin(phase);
    eye.set(r.x + (dx*advance - dz*slide)/distance, r.y, r.z + (dz*advance + dx*slide)/distance);
    center.set(eye.x + dx*std::cos(angle) - dz*std::sin(angle), r.ty,
               eye.z + dz*std::cos(angle) + dx*std::sin(angle));
    fov = 53.f;
}
} // namespace perf_route
