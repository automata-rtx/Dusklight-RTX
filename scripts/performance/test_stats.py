import math
import unittest

from stats import summarize


class FrameStatsTest(unittest.TestCase):
    def test_slowest_one_percent_rounds_up(self):
        result = summarize(reversed(range(1, 102)))
        self.assertEqual(result, {
            "frames": 101, "seconds": 5.151, "fps": 101 / 5.151,
            "low1": 1000 / 100.5, "p50_ms": 51, "p95_ms": 96, "p99_ms": 100,
            "max_ms": 101, "over16": 85, "over33": 68,
        })

    def test_interpolation_and_exact_percent(self):
        result = summarize([20, 10])
        self.assertEqual(result["p50_ms"], 15)
        self.assertEqual(result["p95_ms"], 19.5)
        self.assertEqual(result["p99_ms"], 19.9)
        self.assertEqual(summarize([10] * 99 + [40])["low1"], 25)

    def test_budget_boundaries(self):
        result = summarize([1000 / 60, 1000 / 30])
        self.assertEqual((result["over16"], result["over33"]), (1, 0))

    def test_single_frame(self):
        result = summarize([8.0])
        self.assertEqual(result["p99_ms"], 8)
        self.assertEqual(result["low1"], 125)

    def test_invalid_samples(self):
        for samples in ([], [0], [-1], [10, math.nan], [math.inf], [True], ["12"], [None]):
            with self.subTest(samples=samples), self.assertRaises(ValueError):
                summarize(samples)


if __name__ == "__main__":
    unittest.main()
