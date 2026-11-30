import copy
import os
import unittest
from unittest import mock

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from bezier import cubic_bezier_point  # noqa: E402
from models import brushpaths as brushpaths_model  # noqa: E402
from models import waves as waves_model  # noqa: E402
from models import waves_extra as waves_extra  # noqa: E402


BASE_SEG = ((0.0, 0.0), (40.0, -60.0), (160.0, 60.0), (200.0, 0.0))


def _noise_style(location=24.0, seed=5, **overrides):
    style = waves_model.default_noise_params()
    style.update({
        "enabled": True,
        "location": location,
        "noise_scale": 2.0,
        "seed": seed,
        "affect_rotate": False,
        "affect_length": False,
    })
    style.update(overrides)
    return style


def _brushpath_with_noise(style=None):
    brushpath = brushpaths_model.new_brushpath([tuple(BASE_SEG)])
    comps = brushpaths_model._brushpath_components(brushpath)
    comp = dict(comps[0])
    if style is not None:
        waves_model._set_distortion_style(comp, style)
    brushpath["components"] = [comp]
    return brushpath


class TestNoiseSampledPoints(unittest.TestCase):
    def test_sampled_offsets_apply_to_sampled_geometry_only(self):
        brushpath = _brushpath_with_noise(_noise_style())
        stored_segs = copy.deepcopy(brushpaths_model.segs_of(brushpath))

        sampled = waves_extra.sample_distorted_component(brushpath, 0)
        base = [cubic_bezier_point(*BASE_SEG, i / 24.0) for i in range(25)]

        self.assertEqual(len(sampled), len(base))
        # Open ends stay pinned; interior sampled points move.
        self.assertEqual(sampled[0], base[0])
        self.assertEqual(sampled[-1], base[-1])
        self.assertTrue(any(
            abs(sampled[i][0] - base[i][0]) > 1.0 or abs(sampled[i][1] - base[i][1]) > 1.0
            for i in range(1, len(base) - 1)
        ))
        # Stored p0/c1/c2/p3 values are never relocated by Noise.
        self.assertEqual(brushpaths_model.segs_of(brushpath), stored_segs)
        # There is no competing edit-view transform that relocates nodes/handles.
        self.assertIsNone(waves_extra.component_display_segs(brushpath, 0))
        self.assertEqual(waves_extra.brushpath_display_segs(brushpath), stored_segs)

    def test_bake_uses_sampled_offsets_and_leaves_no_handle_transform(self):
        brushpath = _brushpath_with_noise(_noise_style(location=30.0, seed=9))
        sampled = waves_extra.sample_distorted_component(brushpath, 0)

        with mock.patch.object(
            waves_extra, "brushpath_to_beziers", wraps=waves_extra.brushpath_to_beziers
        ) as fit:
            baked = waves_extra.bake_component_distortion(brushpath, 0)

        self.assertIsNot(baked, brushpath)
        self.assertTrue(fit.called)
        fitted_points = [tuple(p) for p in fit.call_args[0][0]]
        self.assertEqual(fitted_points, sampled)

        comps = brushpaths_model._brushpath_components(baked)
        styles = waves_model._component_styles(comps[0])
        self.assertFalse(any(s.get("type") in ("noise", "displacement") for s in styles))
        self.assertNotIn("wave", comps[0])
        self.assertNotEqual(
            brushpaths_model.segs_of(baked), brushpaths_model.segs_of(brushpath)
        )
        self.assertIsNone(waves_extra.component_display_segs(baked, 0))


if __name__ == "__main__":
    unittest.main()
