import unittest

from check_hud import audit, ui_textures


def draw(index, disposition, *textures, test=0, write=0, original=True, frame=9):
    return dict(frame=frame, draw=index, disposition=disposition, zEnable=test, zWrite=write,
                originalDraw=original, boundTextures=[{"hash": f"0x{t:016x}"} for t in textures])


class HudAudit(unittest.TestCase):
    def test_normal_boundary_and_frame_reset(self):
        rows = [draw(0, "converted", 0, 1, test=1), draw(1, "ignored", 2),
                draw(2, "ui_trigger", 0, 2), draw(3, "post_injection", 3),
                draw(4, "rejected", 1, original=False), draw(0, "converted", 3, frame=10)]
        first, second = audit(rows)
        self.assertEqual(first["triggers"], [2])
        self.assertEqual(first["last_scene_draw"], 0)
        self.assertEqual(first["post_injection"], 1)
        self.assertEqual(first["review"], {})
        self.assertEqual(second["review"], {"missing_trigger": True})

    def test_early_repeat_and_late_work(self):
        rows = [draw(0, "ui_trigger"), draw(1, "post_injection", test=1),
                draw(2, "post_injection", write=1, original=False),
                draw(3, "converted"), draw(4, "ui_trigger")]
        result, = audit(rows)
        self.assertEqual(result["triggers"], [0, 4])
        self.assertEqual(result["review"], dict(trigger_before_scene=True, multiple_triggers=True,
                         post_depth=[1, 2], suppressed=[2], late_conversion=[3]))

    def test_texture_overlap_includes_trigger_and_ignores_unknown_hashes(self):
        rows = [draw(0, "converted", 0, 4, 5), draw(1, "ui_trigger", 0, 5),
                draw(2, "post_injection", 4, 4)]
        result, = audit(rows)
        self.assertEqual(result["review"], {"shared_textures": ["0x0000000000000004", "0x0000000000000005"]})

    def test_depth_tested_trigger_after_scene(self):
        result, = audit([draw(0, "converted"), draw(1, "ui_trigger", test=1)])
        self.assertEqual(result["review"], {"trigger_depth": [1]})

    def test_cursor_leaks_before_otherwise_normal_boundary(self):
        tags = ui_textures("# rtx.uiTextures = 0x1\nrtx.uiTextures = 0x02, 0x3 # cursor")
        rows = [draw(0, "converted", 1), draw(1, "converted", 2), draw(2, "ui_trigger")]
        result, = audit(rows, tags)
        self.assertEqual(result["review"], {"converted_ui": [1]})
        rows[1:] = [draw(1, "ui_trigger", 3, original=False), draw(2, "post_injection")]
        result, = audit(rows, tags)
        self.assertEqual(result["review"], {"suppressed": [1]})


if __name__ == "__main__":
    unittest.main()
