import unittest

from survey_terrain import measure


def triangle(axis, offset, size=4):
    points = []
    for a, b in ((0, 0), (size, 0), (0, size)):
        point = [a, b]
        point.insert(axis, offset)
        points.append(point)
    return points


def base(name, face, **overrides):
    row = dict(name=name, overlay_state=0, depth=1, write=1, blend=0, alpha_test="7/0/1/7/0")
    row.update(overrides)
    return row, [face]


def survey(faces, *bases):
    row = dict(overlay_state=1, alpha_levels=2, depth=1, write=0)
    measure([(row, faces), *bases])
    return row


class TerrainSurveyTest(unittest.TestCase):
    def test_both_sides_and_all_axes(self):
        for axis in range(3):
            for gap in (-10, 10):
                with self.subTest(axis=axis, gap=gap):
                    row = survey([triangle(axis, 0)], base("wall", triangle(axis, gap)[::-1]))
                    self.assertEqual(row["nearby_10_pct"], 100)
                    self.assertEqual(row["nearby_review"], 1)
                    self.assertEqual(row["backed_10_pct"], 100 if axis == 1 and gap < 0 else 0)

    def test_nearest_material_area_without_double_counting(self):
        row = survey([triangle(1, 0), triangle(1, 30, 2)],
                     base("far", triangle(1, -6)), base("near", triangle(1, 2)),
                     base("other", triangle(1, 29)))
        self.assertEqual(row["nearest_10_by_material_pct"], "near=80.00 | other=20.00")
        self.assertEqual(row["backed_1_pct"], 20)

    def test_reject_unsuitable_receivers(self):
        row = survey([triangle(2, 0)], base("distant", triangle(2, 11)),
                     base("transparent", triangle(2, 1), blend=1),
                     base("cutout", triangle(2, 2), alpha_test="6/0/1/7/0"),
                     base("no-write", triangle(2, 0), write=0))
        self.assertEqual(row["nearby_10_pct"], 0)
        self.assertEqual(row["nearby_review"], 0)
        self.assertEqual(row["nearest_10_by_material_pct"], "")

    def test_degenerate_and_missing_bases(self):
        self.assertEqual(survey([triangle(0, 0, 0)])["nearby_10_pct"], "")
        self.assertEqual(survey([triangle(1, 0)])["nearby_10_pct"], 0)


if __name__ == "__main__":
    unittest.main()
