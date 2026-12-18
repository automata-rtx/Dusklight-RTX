"""Frame pacing statistics for a single measured interval."""

import math
import statistics


def summarize(samples_ms):
    """Use inclusive linear percentiles and the slowest ceil(1%) for low1."""
    samples = list(samples_ms)
    if not samples or any(type(ms) not in (int, float) or not math.isfinite(ms) or ms <= 0
                          for ms in samples):
        raise ValueError("Expected one or more finite positive frame durations in milliseconds")

    samples.sort()
    n = len(samples)
    seconds = math.fsum(samples) / 1000
    slowest = samples[-math.ceil(n / 100):]
    cuts = statistics.quantiles(samples, n=100, method="inclusive") if n > 1 else samples * 99
    return {
        "frames": n,
        "seconds": seconds,
        "fps": n / seconds,
        "low1": 1000 / statistics.fmean(slowest),
        "p50_ms": cuts[49],
        "p95_ms": cuts[94],
        "p99_ms": cuts[98],
        "max_ms": samples[-1],
        "over16": sum(ms > 1000 / 60 for ms in samples),
        "over33": sum(ms > 1000 / 30 for ms in samples),
    }
