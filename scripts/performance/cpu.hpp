#pragma once
#include <chrono>
#include <cstdio>

// Optional main-thread timing. No logging or allocation inside the measured loop.
namespace perf_cpu {
inline long long now() {
    return std::chrono::duration_cast<std::chrono::nanoseconds>(
        std::chrono::steady_clock::now().time_since_epoch()).count();
}
struct Batch {
    long long replay, submit;
    int calls, vertices, triangles;
};
enum Kind { Flat, World, Palette, Particle, Kinds };
struct Frame {
    long long afterPresent, sim, interp, actors, paint, drain, replay, overlay, beforePresent;
    Batch kind[Kinds];
};
inline Frame rows[32768], frame;
struct Timer {
    long long& value;
    long long begin = now();
    ~Timer() { value += now() - begin; }
};
inline void save(int n) {
    if (n >= 32768) return;
    frame.beforePresent = now();
    rows[n] = frame;
    frame = {};
}
inline void write(int n) {
    auto f = std::fopen("stages.csv", "w");
    if (!f) return;
    std::fprintf(f, "index,previous_present_ms,events_ms,sim_ms,interp_ms,actors_ms,paint_ms,drain_ms,replay_ms,overlay_ms");
    const char* labels[] = {"flat","world","palette","particle"};
    for (auto label : labels)
        std::fprintf(f, ",%s_ms,%s_submit_ms,%s_calls,%s_vertices,%s_triangles", label,label,label,label,label);
    std::fprintf(f, "\n");
    for (int i=1; i<n; ++i) {
        const auto& r = rows[i];
        auto prev = rows[i-1].beforePresent;
        std::fprintf(f, "%d", i);
        for (auto t : {r.afterPresent,r.sim,r.interp,r.actors,r.paint,r.drain,r.replay,r.overlay,r.beforePresent}) {
            std::fprintf(f, ",%.6f", (t-prev)*1e-6);
            prev = t;
        }
        for (auto& k : r.kind)
            std::fprintf(f, ",%.6f,%.6f,%d,%d,%d", k.replay*1e-6, k.submit*1e-6, k.calls,k.vertices,k.triangles);
        std::fprintf(f, "\n");
    }
    std::fclose(f);
}
} // namespace perf_cpu
