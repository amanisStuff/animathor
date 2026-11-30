import json
import os
import tempfile
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from models.brushpaths import new_brushpath  # noqa: E402
from models.document import (  # noqa: E402
    DocumentFormatError,
    deserialize_document,
    deserialize_document_with_meta,
    deserialize_document_xml,
    load_document_with_meta,
    save_document,
    serialize_document,
    serialize_document_xml,
)

SEGS = [
    ((0.0, 0.0), (1.0, 0.0), (2.0, 1.0), (3.0, 1.0)),
    ((3.0, 1.0), (4.0, 1.0), (5.0, 0.0), (6.0, 0.0)),
]


class TestDocumentMigration(unittest.TestCase):
    def test_v3_write_includes_canonical_and_legacy_shadow_keys(self):
        brushpath = new_brushpath(
            SEGS,
            stroke_color=(0.2, 0.3, 0.4),
            stroke_width=4.5,
            corner_nodes={(0, "p0")},
        )
        meta = {"symbols": {"s1": {"name": "Symbol 1", "brushpaths": [brushpath]}}}
        data = json.loads(serialize_document([brushpath], meta))

        self.assertEqual(data["version"], 3)
        self.assertEqual(data["brushpaths"], data["strokes"])
        # canonical: the stroke a brushpath carries
        self.assertEqual(data["brushpaths"][0]["stroke_color"], [0.2, 0.3, 0.4])
        self.assertEqual(data["brushpaths"][0]["stroke_width"], 4.5)
        # legacy shadow: the intermediate (2026-11-29) brushpath_* names
        self.assertEqual(data["brushpaths"][0]["brushpath_color"], [0.2, 0.3, 0.4])
        self.assertEqual(data["brushpaths"][0]["brushpath_width"], 4.5)
        self.assertEqual(data["strokes"][0]["stroke_color"], [0.2, 0.3, 0.4])
        self.assertEqual(data["brushpaths"][0]["corner_nodes"], data["strokes"][0]["corner_anchors"])
        symbol = data["meta"]["symbols"]["s1"]
        self.assertEqual(symbol["brushpaths"], symbol["strokes"])

        loaded, loaded_meta = deserialize_document_with_meta(json.dumps(data))
        self.assertEqual(loaded[0]["stroke_color"], (0.2, 0.3, 0.4))
        self.assertEqual(loaded[0]["stroke_width"], 4.5)
        self.assertEqual(loaded[0]["corner_nodes"], {(0, "p0")})
        self.assertNotIn("brushpath_color", loaded[0])
        self.assertNotIn("brushpath_width", loaded[0])
        self.assertEqual(loaded_meta["symbols"]["s1"]["brushpaths"][0]["stroke_color"], (0.2, 0.3, 0.4))

    def test_v2_read_maps_legacy_keys_to_canonical(self):
        legacy = {
            "format": "animathor-document",
            "version": 2,
            "strokes": [{
                "segs": [list(p) for p in SEGS[0]],
                "stroke_color": [0.1, 0.2, 0.3],
                "stroke_width": 2.0,
                "corner_anchors": {"__animathor_set__": [[0, "p0"]]},
                "hidden_segs": {"__animathor_set__": []},
            }],
            "meta": {"symbols": {"old": {"strokes": [{
                "segs": [list(p) for p in SEGS[1]],
                "stroke_color": [0.4, 0.5, 0.6],
                "stroke_width": 1.0,
            }]}}},
        }
        loaded, meta = deserialize_document_with_meta(json.dumps(legacy))
        self.assertEqual(loaded[0]["stroke_color"], (0.1, 0.2, 0.3))
        self.assertEqual(loaded[0]["stroke_width"], 2.0)
        self.assertEqual(loaded[0]["corner_nodes"], {(0, "p0")})
        self.assertNotIn("brushpath_color", loaded[0])
        self.assertEqual(meta["symbols"]["old"]["brushpaths"][0]["stroke_color"], (0.4, 0.5, 0.6))

    def test_intermediate_brushpath_colour_keys_still_load(self):
        """The 2026-11-29 build wrote brushpath_color/brushpath_width."""
        intermediate = {
            "format": "animathor-document",
            "version": 3,
            "brushpaths": [{
                "segs": [list(p) for p in SEGS[0]],
                "brushpath_color": [0.7, 0.1, 0.2],
                "brushpath_width": 6.0,
            }],
            "meta": {},
        }
        loaded = deserialize_document(json.dumps(intermediate))
        self.assertEqual(loaded[0]["stroke_color"], (0.7, 0.1, 0.2))
        self.assertEqual(loaded[0]["stroke_width"], 6.0)
        self.assertNotIn("brushpath_color", loaded[0])

    def test_canonical_key_wins_when_both_key_sets_present(self):
        mixed = {
            "version": 3,
            "brushpaths": [{"segs": [], "stroke_color": [1.0, 0.0, 0.0],
                            "brushpath_color": [0.0, 1.0, 0.0]}],
            "strokes": [{"segs": [], "stroke_color": [0.0, 0.0, 1.0]}],
        }
        loaded = deserialize_document(json.dumps(mixed))
        self.assertEqual(loaded[0]["stroke_color"], (1.0, 0.0, 0.0))

    def test_unknown_version_is_rejected(self):
        with self.assertRaises(DocumentFormatError):
            deserialize_document(json.dumps({"version": 99, "brushpaths": []}))

    def test_xml_round_trip_keeps_migration_keys(self):
        brushpath = new_brushpath(SEGS, corner_nodes={(1, "p3")})
        text = serialize_document_xml([brushpath])
        self.assertIn('version="3"', text)
        loaded = deserialize_document_xml(text)
        self.assertEqual(loaded[0]["corner_nodes"], {(1, "p3")})
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "round.athors")
            save_document(path, [brushpath])
            loaded_from_file, _ = load_document_with_meta(path)
            self.assertEqual(loaded_from_file[0]["corner_nodes"], {(1, "p3")})


if __name__ == "__main__":
    unittest.main()
