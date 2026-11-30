"""Regression coverage for F-04 polar inner-control storage."""

import json
import math
import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from models.brushpaths import (  # noqa: E402
    inner_controls_of,
    new_brushpath,
    segs_of,
    set_brushpath_point,
    set_inner_controls,
)
from models.document import deserialize_document, serialize_document  # noqa: E402


SEGS = [
    ((0.0, 0.0), (3.0, 0.0), (7.0, 4.0), (10.0, 4.0)),
]


def _assert_polar_close(test, actual, expected):
    test.assertAlmostEqual(actual[0], expected[0], places=6)
    test.assertAlmostEqual(actual[1], expected[1], places=6)


class TestInnerControls(unittest.TestCase):
    def test_new_brushpath_keeps_absolute_view_identity_and_derives_polar(self):
        brushpath = new_brushpath(SEGS)
        self.assertIs(segs_of(brushpath), SEGS)
        controls = inner_controls_of(brushpath)
        self.assertEqual(len(controls), 1)
        _assert_polar_close(self, controls[0]["c1"], (0.0, 3.0))
        _assert_polar_close(self, controls[0]["c2"], (math.pi, 3.0))

    def test_polar_controls_rebuild_absolute_view(self):
        owners = [((0.0, 0.0), (0.0, 0.0), (10.0, 0.0), (10.0, 0.0))]
        controls = [{"c1": (0.0, 2.0), "c2": (math.pi, 2.0)}]
        brushpath = new_brushpath(owners, inner_controls=controls)
        seg = segs_of(brushpath)[0]
        self.assertAlmostEqual(seg[1][0], 2.0, places=6)
        self.assertAlmostEqual(seg[1][1], 0.0, places=6)
        self.assertAlmostEqual(seg[2][0], 8.0, places=6)
        self.assertAlmostEqual(seg[2][1], 0.0, places=6)

    def test_zero_length_control_is_finite_and_at_owner(self):
        brushpath = new_brushpath(SEGS, inner_controls=[{"c1": (0.0, 0.0), "c2": (1.0, 0.0)}])
        seg = segs_of(brushpath)[0]
        self.assertEqual(seg[1], (0.0, 0.0))
        controls = inner_controls_of(brushpath)
        _assert_polar_close(self, controls[0]["c1"], (0.0, 0.0))
        self.assertTrue(math.isfinite(controls[0]["c2"][0]))

    def test_smooth_node_keeps_opposite_equal_length_controls(self):
        segs = [
            ((0.0, 0.0), (4.0, 0.0), (8.0, 2.0), (10.0, 0.0)),
            ((10.0, 0.0), (12.0, -2.0), (16.0, 0.0), (20.0, 0.0)),
        ]
        brushpath = new_brushpath(segs)
        moved = set_brushpath_point(brushpath, 1, "c1", (12.0, 2.0))
        controls = inner_controls_of(moved)
        c1 = controls[1]["c1"]
        c2 = controls[0]["c2"]
        self.assertAlmostEqual(c1[1], c2[1], places=6)
        self.assertAlmostEqual((c1[0] - c2[0]) % (2.0 * math.pi), math.pi, places=6)

    def test_corner_node_keeps_independent_controls(self):
        segs = [
            ((0.0, 0.0), (4.0, 0.0), (8.0, 2.0), (10.0, 0.0)),
            ((10.0, 0.0), (12.0, -2.0), (16.0, 0.0), (20.0, 0.0)),
        ]
        brushpath = new_brushpath(segs, corner_nodes={(0, "p3"), (1, "p0")})
        before = inner_controls_of(brushpath)[0]["c2"]
        moved = set_brushpath_point(brushpath, 1, "c1", (12.0, 2.0))
        after = inner_controls_of(moved)
        _assert_polar_close(self, after[0]["c2"], before)
        self.assertEqual(moved["corner_nodes"], {(0, "p3"), (1, "p0")})

    def test_set_inner_controls_regenerates_absolute_view(self):
        brushpath = new_brushpath(SEGS)
        changed = set_inner_controls(brushpath, [{"c1": (math.pi / 2.0, 4.0), "c2": (0.0, 1.0)}])
        seg = segs_of(changed)[0]
        self.assertAlmostEqual(seg[1][0], 0.0, places=6)
        self.assertAlmostEqual(seg[1][1], 4.0, places=6)
        self.assertAlmostEqual(seg[2][0], 11.0, places=6)
        self.assertAlmostEqual(seg[2][1], 4.0, places=6)
        self.assertEqual(len(inner_controls_of(changed)), 1)

    def test_legacy_absolute_geometry_loads_with_polar_controls(self):
        payload = {
            "version": 3,
            "brushpaths": [{"segs": [[list(p) for p in seg] for seg in SEGS]}],
        }
        loaded = deserialize_document(json.dumps(payload))
        controls = inner_controls_of(loaded[0])
        _assert_polar_close(self, controls[0]["c1"], (0.0, 3.0))
        _assert_polar_close(self, controls[0]["c2"], (math.pi, 3.0))

    def test_polar_controls_are_authoritative_on_load(self):
        brushpath = new_brushpath(SEGS, inner_controls=[{"c1": (0.0, 5.0), "c2": (math.pi, 1.0)}])
        payload = json.loads(serialize_document([brushpath]))
        payload["brushpaths"][0]["segs"] = [[list(p) for p in SEGS[0]]]
        loaded = deserialize_document(json.dumps(payload))
        controls = inner_controls_of(loaded[0])
        _assert_polar_close(self, controls[0]["c1"], (0.0, 5.0))
        _assert_polar_close(self, controls[0]["c2"], (math.pi, 1.0))
        self.assertAlmostEqual(segs_of(loaded[0])[0][1][0], 5.0, places=6)

    def test_save_refreshes_polar_controls_from_in_memory_segs(self):
        brushpath = new_brushpath(SEGS, inner_controls=[{"c1": (0.0, 5.0), "c2": (math.pi, 1.0)}])
        # Simulate a geometry edit that bypassed ``segs_of`` before saving.
        brushpath["segs"] = [
            ((0.0, 0.0), (0.0, 9.0), (14.0, 8.0), (10.0, 4.0)),
        ]
        payload = json.loads(serialize_document([brushpath]))
        saved = payload["brushpaths"][0]["inner_controls"][0]
        _assert_polar_close(self, saved["c1"], (math.pi / 2.0, 9.0))
        _assert_polar_close(self, saved["c2"], (math.pi / 4.0, math.sqrt(32.0)))
        loaded = deserialize_document(json.dumps(payload))
        loaded_seg = segs_of(loaded[0])[0]
        self.assertAlmostEqual(loaded_seg[1][1], 9.0, places=6)


if __name__ == "__main__":
    unittest.main()
