"""Extra hooks for build.py --cpu. Keep normal runs free of draw timings."""


def instrument(patches):
    def stamp(anchor, label):
        return (anchor, f"perf_cpu::frame.{label} = perf_cpu::now();\n    ", "", 1)

    patches["src/m_Do/m_Do_main.cpp"] = [
        stamp("const auto timing = dusk::game_clock::advance();", "sim"),
        stamp("const float step = timing.interpolating ?", "interp"),
        stamp("fpcM_DrawIterater((fpcM_DrawIteraterFunc)fpcM_Draw);", "actors"),
        stamp("cAPIGph_Painter();", "paint"),
        stamp("aurora_end_frame();\n\n        FrameMark;", "drain"),
    ]
    device = patches["lib/d3d9/device.cpp"]
    device.extend([
        ("void replay() noexcept {", "", "\n  perf_cpu::frame.replay = perf_cpu::now();", 1),
        ("  full_viewport();\n  s_draws.clear();", "", "\n  perf_cpu::frame.overlay = perf_cpu::now();", 1),
        ("  for (auto& draw : s_draws) {", "", """
    auto& perf = perf_cpu::frame.kind[draw.particle ? perf_cpu::Particle :
        !draw.perspective ? perf_cpu::Flat : draw.palette ? perf_cpu::Palette : perf_cpu::World];
    perf_cpu::Timer perfDraw{perf.replay};""", 1),
        ("      check(d->DrawIndexedPrimitiveUP(", """
      ++perf.calls;
      perf.vertices += vertices;
      perf.triangles += indices / 3;
      perf_cpu::Timer perfSubmit{perf.submit};
""", "", 1),
        ("  LARGE_INTEGER stamp;", "  perf_cpu::save(perf_route::count);\n", "", 1),
        ("  perf_route::record(stamp,", "  perf_cpu::frame.afterPresent = perf_cpu::now();\n", "", 1),
    ])
