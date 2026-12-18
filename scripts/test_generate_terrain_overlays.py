import unittest

from generate_terrain_overlays import select


def candidate(**values):
    row = dict(stage="F_SP121", archive="R11_00.arc", model="model.bmd",
               name="dd_MA00_Jari_A_v_x", ground_review="first", road_review="0")
    return row | values


class OverlayTableTest(unittest.TestCase):
    def test_room_keys_and_priority(self):
        rows = [
            candidate(),
            candidate(archive="R10_00.arc"),  # untagged gravel
            candidate(archive="R00_00.arc"),  # manual mesh fallback
            candidate(archive="R03_00.arc", ground_review="secondary"),
            candidate(archive="R04_00.arc", road_review="1"),
            candidate(archive="STG_00.arc"),
            candidate(archive="R06_00.arc", model="door.bmd"),
            candidate(stage="F_SP00", archive="R00_00.arc", name="hh_MA00_kusakiwa_v_x"),
        ]
        expected = [("F_SP00", 0, "hh_MA00_kusakiwa_v_x"), ("F_SP121", 11, "dd_MA00_Jari_A_v_x")]
        self.assertEqual(select(rows), expected)
        self.assertEqual(select(reversed(rows)), expected)

    def test_ambiguous_with_opaque_shape(self):
        with self.assertRaisesRegex(ValueError, "Ambiguous"):
            select([candidate(), candidate(model="model1.bmd", ground_review="")])

    def test_invalid_label(self):
        with self.assertRaisesRegex(ValueError, "Unexpected"):
            select([candidate(name='bad"_v_x')])


if __name__ == "__main__":
    unittest.main()
