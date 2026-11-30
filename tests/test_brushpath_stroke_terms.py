"""Brushpath vs stroke: the colour + thickness a brushpath carries.

Domain correction (2026-11-30, recorded verbatim in
``docs/UBIQUITOUS_LANGUAGE_INTERVIEW.md`` §5):

    "there is a mistake brush path and stroke are not interchangable,
     a brushpath can have a stroke (ie a color and thickness )"

These tests lock the distinction in code, persistence and UI text.
"""

import json
import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402

pygame.init()
pygame.font.init()

import config as cfg  # noqa: E402
from models.brushpaths import new_brushpath  # noqa: E402
from models.document import deserialize_document, serialize_document  # noqa: E402
from views.icons import BUTTON_TIPS  # noqa: E402
from views.widgets import Button, Slider, make_fonts  # noqa: E402

SEGS = [
    ((0.0, 0.0), (1.0, 0.0), (2.0, 1.0), (3.0, 1.0)),
]


class TestBrushpathCarriesStroke(unittest.TestCase):
    def test_new_brushpath_stores_the_stroke_fields(self):
        brushpath = new_brushpath(SEGS, stroke_color=(0.2, 0.3, 0.4), stroke_width=4.5)
        self.assertEqual(brushpath["stroke_color"], (0.2, 0.3, 0.4))
        self.assertEqual(brushpath["stroke_width"], 4.5)
        # the retired intermediate names must not come back
        self.assertNotIn("brushpath_color", brushpath)
        self.assertNotIn("brushpath_width", brushpath)

    def test_document_round_trip_keeps_the_stroke(self):
        brushpath = new_brushpath(SEGS, stroke_color=(0.2, 0.3, 0.4), stroke_width=4.5)
        data = json.loads(serialize_document([brushpath]))
        self.assertEqual(data["brushpaths"][0]["stroke_color"], [0.2, 0.3, 0.4])
        self.assertEqual(data["brushpaths"][0]["stroke_width"], 4.5)

        loaded = deserialize_document(json.dumps(data))
        self.assertEqual(loaded[0]["stroke_color"], (0.2, 0.3, 0.4))
        self.assertEqual(loaded[0]["stroke_width"], 4.5)

    def test_intermediate_brushpath_colour_keys_still_load(self):
        """The 2026-11-29 build wrote brushpath_color / brushpath_width."""
        payload = {
            "version": 3,
            "brushpaths": [{
                "segs": [list(p) for p in SEGS[0]],
                "brushpath_color": [0.7, 0.1, 0.2],
                "brushpath_width": 6.0,
            }],
            "meta": {},
        }
        loaded = deserialize_document(json.dumps(payload))
        self.assertEqual(loaded[0]["stroke_color"], (0.7, 0.1, 0.2))
        self.assertEqual(loaded[0]["stroke_width"], 6.0)
        self.assertNotIn("brushpath_color", loaded[0])


class TestStrokeUserInterface(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.screen = pygame.Surface((cfg.WIDTH, cfg.HEIGHT))
        pygame.font.init()
        cls.fonts = make_fonts()

    def _state(self, color_target="stroke"):
        boost = Button((0, 0, cfg.PANEL_W - 40, 34), "Boost limit")
        slider = Slider(cfg.PANEL_X + 20, 0, cfg.PANEL_W - 40, 2, 5, 4)
        width_slider = Slider(cfg.PANEL_X + 20, 0, cfg.PANEL_W - 40, 1, 20, 3)
        cut_slider = Slider(cfg.PANEL_X + 20, 0, cfg.PANEL_W - 40, 0, 20, 0)
        cut_slider.track.width = 0
        brushpath = new_brushpath(SEGS, stroke_color=(0.2, 0.3, 0.4), stroke_width=4.5)
        return {
            "tool_mode": "edit", "max_points": 4, "boost_points": False,
            "NORMAL_MAX_POINTS": 5, "BOOST_MAX_POINTS": 100,
            "slider": slider, "width_slider": width_slider, "cut_gap_slider": cut_slider,
            "buttons": {"boost": boost, "actions": []},
            "brushpath_count": 1, "selected_brushpaths": {0}, "selected_obj": brushpath,
            "brushpath": brushpath, "selection_submode": "transform",
            "stroke_swatch_rects": [pygame.Rect(0, 0, 0, 0) for _ in range(12)],
            "fill_swatch_rects": [pygame.Rect(0, 0, 0, 0) for _ in range(12)],
            "color_target": color_target, "picker_h": 10.0, "picker_s": 0.5, "picker_v": 0.8,
            "picker_drag_sv": False, "picker_drag_hue": False,
            "sv_rect": pygame.Rect(0, 0, 0, 0), "hue_rect": pygame.Rect(0, 0, 0, 0),
            "tab_stroke_rect": pygame.Rect(0, 0, 0, 0), "tab_fill_rect": pygame.Rect(0, 0, 0, 0),
            "nofill_rect": pygame.Rect(0, 0, 0, 0), "nodes_toggle_rect": pygame.Rect(0, 0, 0, 0),
            "draw_tool": "brush", "draw_shape": "brush", "trace_algorithm": "fit",
            "snap_enabled": True, "join_on_snap": True,
            "join_snap_toggle_rect": pygame.Rect(0, 0, 0, 0),
            "reference_image": None, "cut_gap": 0, "panel_scroll": 0,
            "selection_bbox": None,
        }

    def test_width_field_is_labelled_stroke_width(self):
        import views.panel as panel_view

        state = self._state()
        panel_view.draw_panel(self.screen, self.fonts, (0, 0), state)
        self.assertEqual(state["width_slider"].label, "Stroke width")

    def test_colour_tabs_use_the_stroke_and_fill_names(self):
        import views.panel as panel_view

        state = self._state()
        panel_view.draw_panel(self.screen, self.fonts, (0, 0), state)
        # the stroke tab publishes its own rect; the retired brushpath tab is gone
        self.assertGreater(state["tab_stroke_rect"].width, 0)
        self.assertNotIn("tab_brushpath_rect", state)

    def test_default_colour_target_is_the_stroke(self):
        from controllers.app_state import AppState

        self.assertEqual(AppState().ui.color_target, "stroke")

    def test_bake_styles_tip_uses_the_canonical_name(self):
        tip = BUTTON_TIPS["wave_apply"]
        self.assertTrue(tip.startswith("Bake styles"), tip)


if __name__ == "__main__":
    unittest.main()
