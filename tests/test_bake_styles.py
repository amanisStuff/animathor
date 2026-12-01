"""Bake styles: the bake must keep the outline the user sees.

F-03 (non-blocking bug recorded in the interview): "Bake styles does not work
correctly".  Baking replaces the styled outline with permanent geometry, so the
baked geometry has to reproduce the sampled outline that was on screen.

B-13: baking is destructive by user choice.  No confirmation dialog; the UI
warns on hover (tooltip) and under the Bake styles control.
"""

import math
import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402

pygame.init()
pygame.font.init()

import config as cfg  # noqa: E402
from models import brushpaths as m  # noqa: E402
from models import waves as w  # noqa: E402
from models import waves_extra as we  # noqa: E402
from views.icons import BUTTON_TIPS  # noqa: E402
from views.widgets import Button, Slider, make_fonts  # noqa: E402


def _styled_brushpath(style="wave", amplitude=40.0, draw_max_points=4):
    """A brushpath with one enabled style on its single component."""
    points = [(10.0 * i, 40.0 * math.sin(i / 5.0)) for i in range(30)]
    segs = w.brushpath_to_beziers(points, simplify_epsilon=2.0, max_points=8, algorithm="fit")
    brushpath = m.new_brushpath(segs)
    components = m._brushpath_components(brushpath)
    components[0] = dict(components[0])
    components[0]["raw_points"] = list(points)
    components[0]["draw_max_points"] = draw_max_points
    if style == "wave":
        params = w.default_wave_params()
        params["enabled"] = True
        params["amplitude"] = amplitude
        params["frequency"] = 0.5
    else:
        params = w.default_noise_params()
        params["enabled"] = True
        params["location"] = amplitude
    w._set_distortion_style(components[0], params, 0)
    brushpath["components"] = components
    return brushpath


def _max_deviation(polyline_a, polyline_b):
    """Largest distance from a point of *polyline_a* to *polyline_b*."""
    def distance_to(pt, poly):
        best = float("inf")
        for i in range(len(poly) - 1):
            ax, ay = poly[i]
            bx, by = poly[i + 1]
            dx, dy = bx - ax, by - ay
            length2 = dx * dx + dy * dy
            if length2 <= 1e-12:
                d = math.hypot(pt[0] - ax, pt[1] - ay)
            else:
                t = ((pt[0] - ax) * dx + (pt[1] - ay) * dy) / length2
                t = max(0.0, min(1.0, t))
                px, py = ax + t * dx, ay + t * dy
                d = math.hypot(pt[0] - px, pt[1] - py)
            best = min(best, d)
        return best
    return max(distance_to(pt, polyline_b) for pt in polyline_a)


def _sample_segs(segs, steps=24):
    out = []
    for i, (p0, c1, c2, p3) in enumerate(segs):
        if i == 0:
            out.append(tuple(p0))
        for k in range(1, steps + 1):
            out.append(w.cubic_bezier_point(p0, c1, c2, p3, k / steps))
    return out


class TestBakeKeepsTheRenderedOutline(unittest.TestCase):
    def test_baked_wave_geometry_matches_the_styled_outline(self):
        brushpath = _styled_brushpath("wave")
        rendered = we.sample_distorted_component(brushpath, 0, samples_per_seg=24)
        baked = we.bake_component_distortion(brushpath, 0)

        self.assertIsNot(baked, brushpath)
        deviation = _max_deviation(rendered, _sample_segs(m.segs_of(baked)))
        self.assertLess(deviation, 2.0,
                        "baked geometry drifted %.2fpx from the styled outline" % deviation)

    def test_bake_is_independent_of_the_tracing_point_limit(self):
        """The tracing point limit belongs to drawing, not to baking."""
        deviations = []
        for max_points in (4, 8, 32):
            brushpath = _styled_brushpath("wave", draw_max_points=max_points)
            rendered = we.sample_distorted_component(brushpath, 0, samples_per_seg=24)
            baked = we.bake_component_distortion(brushpath, 0)
            deviations.append(_max_deviation(rendered, _sample_segs(m.segs_of(baked))))
        for deviation in deviations:
            self.assertLess(deviation, 2.0)

    def test_bake_removes_the_style_and_keeps_the_polar_controls_in_sync(self):
        brushpath = _styled_brushpath("wave")
        baked = we.bake_component_distortion(brushpath, 0)

        components = m._brushpath_components(baked)
        self.assertEqual(w._get_distortion_styles(components[0]), [])
        segs = m.segs_of(baked)
        expected = m.inner_controls_from_segs(segs)
        self.assertEqual(baked["inner_controls"], expected)

    def test_bake_keeps_the_component_and_brushpath_segments_aligned(self):
        brushpath = _styled_brushpath("wave")
        baked = we.bake_component_distortion(brushpath, 0)
        components = m._brushpath_components(baked)
        ranges = m._component_ranges(baked)
        segs = m.segs_of(baked)
        for ci, (s0, s1) in enumerate(ranges):
            self.assertEqual(components[ci]["segs"], list(segs[s0:s1]))


class TestBakeWarningUi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.screen = pygame.Surface((cfg.WIDTH, cfg.HEIGHT))
        pygame.font.init()
        cls.fonts = make_fonts()

    def test_bake_tip_warns_that_baking_is_destructive(self):
        tip = BUTTON_TIPS["wave_apply"]
        self.assertIn("Bake styles", tip)
        self.assertIn("destructive", tip.lower())

    def test_effects_panel_draws_a_warning_under_bake_styles(self):
        import views.panel as panel_view

        brushpath = _styled_brushpath("wave")
        boost = Button((0, 0, cfg.PANEL_W - 40, 34), "Boost limit")
        slider = Slider(cfg.PANEL_X + 20, 0, cfg.PANEL_W - 40, 2, 5, 4)
        width_slider = Slider(cfg.PANEL_X + 20, 0, cfg.PANEL_W - 40, 1, 20, 3)
        cut_slider = Slider(cfg.PANEL_X + 20, 0, cfg.PANEL_W - 40, 0, 20, 0)
        cut_slider.track.width = 0
        state = {
            "tool_mode": "edit", "max_points": 4, "boost_points": False,
            "NORMAL_MAX_POINTS": 5, "BOOST_MAX_POINTS": 100,
            "slider": slider, "width_slider": width_slider, "cut_gap_slider": cut_slider,
            "buttons": {"boost": boost, "actions": []},
            "brushpath_count": 1, "selected_shapes": {0}, "selected_obj": brushpath,
            "brushpath": brushpath, "selection_submode": "brushpath",
            "selected_brushpath": (0, 0), "selected_brushpaths": [(0, 0)],
            "stroke_swatch_rects": [pygame.Rect(0, 0, 0, 0) for _ in range(12)],
            "fill_swatch_rects": [pygame.Rect(0, 0, 0, 0) for _ in range(12)],
            "color_target": "stroke", "picker_h": 10.0, "picker_s": 0.5, "picker_v": 0.8,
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
        panel_view.draw_panel(self.screen, self.fonts, (0, 0), state)
        self.assertGreater(state["wave_bake_rect"].width, 0)


if __name__ == "__main__":
    unittest.main()
