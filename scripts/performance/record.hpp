#pragma once
#include "route.hpp"

namespace perf_route {
struct Sample {
    long long qpc;
    int status, draws, particles, water, tick, room, layer, dark;
    float x,y,z,px,py,pz,day;
};
inline Sample buffer[32768], current;
inline int count;
inline long long start, frequency;

inline void record(LARGE_INTEGER now, HRESULT hr, HWND window) {
    if (!start) {
        static unsigned poll;
        if ((++poll % 16) || !ticks || GetFileAttributesA("ready.flag") == INVALID_FILE_ATTRIBUTES) {
            current = {};
            return;
        }
        LARGE_INTEGER hz;
        QueryPerformanceFrequency(&hz);
        frequency = hz.QuadPart;
        start = now.QuadPart;
    }
    seconds = double(now.QuadPart - start) / frequency;
    if (count >= 32768) return;
    current.qpc = now.QuadPart;
    current.status = hr;
    current.px = px; current.py = py; current.pz = pz;
    current.day = clockTime; current.tick = ticks;
    current.room = room; current.layer = layer; current.dark = twilight;
    buffer[count++] = current;
    current = {};
    if (seconds < finish && count < 32768) return;
    FILE* file = std::fopen("frames.csv", "w");
    if (!file) std::abort();
    std::fprintf(file, "qpc_s,status,draws,particles,water,tick,room,layer,dark,x,y,z,px,py,pz,day,stage\n");
    for (int i=0; i<count; ++i) {
        const auto& s = buffer[i];
        std::fprintf(file, "%.9f,%d,%d,%d,%d,%d,%d,%d,%d,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%.2f,%s\n",
            double(s.qpc)/frequency, s.status, s.draws, s.particles, s.water, s.tick, s.room,
            s.layer, s.dark, s.x,s.y,s.z,s.px,s.py,s.pz,s.day,stage);
    }
    std::fclose(file);
#ifdef DUSK_BENCH_CPU
    perf_cpu::write(count);
#endif
    count = 32768;
    PostMessageW(window, WM_CLOSE, 0, 0);
}
} // namespace perf_route
