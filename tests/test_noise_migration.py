import json
import os
import unittest
import xml.etree.ElementTree as ET

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from bezier import cubic_bezier_point  # noqa: E402
from models import brushpaths as brushpaths_model  # noqa: E402
from models import document as document_model  # noqa: E402
from models import waves_extra as waves_extra  # noqa: E402
from models.waves import (  # noqa: E402
    DISTORTION_STYLE_TYPES,
    _distortion_style_active,
    _get_distortion_styles,
    _is_distortion_style,
    _merge_distortion_style,
    _set_distortion_style,
    default_noise_params,
)


LEGACY_NOISE = {
    "type": "displacement",
    "enabled": True,
    "location": 18.0,
    "noise_scale": 2.0,
    "seed": 4,
    "affect_x": True,
    "affect_y": True,
}


class TestNoiseMigration(unittest.TestCase):
    def test_default_uses_canonical_noise_type(self):
        style = default_noise_params()
        self.assertEqual(style["type"], "noise")
        self.assertIn("noise", DISTORTION_STYLE_TYPES)

    def test_legacy_displacement_style_is_read_as_noise(self):
        legacy = {
            "type": "displacement",
            "enabled": True,
            "location": 12.0,
            "affect_x": True,
            "affect_y": True,
            "affect_rotate": False,
            "affect_length": False,
        }
        self.assertTrue(_is_distortion_style(legacy))
        merged = _merge_distortion_style(legacy)
        self.assertEqual(merged["type"], "noise")
        self.assertEqual(merged["location"], 12.0)
        self.assertTrue(_distortion_style_active(merged))
        self.assertTrue(_distortion_style_active(legacy))

    def test_unknown_type_still_defaults_to_wave(self):
        merged = _merge_distortion_style({"type": "unknown"})
        self.assertEqual(merged["type"], "wave")

    def test_legacy_handle_params_alone_do_not_activate_noise(self):
        style = default_noise_params()
        style.update({
            "enabled": True,
            "location": 0.0,
            "handle_rotate": 45.0,
            "handle_length": 20.0,
        })
        self.assertFalse(_distortion_style_active(style))


def _legacy_brushpath():
    brushpath = brushpaths_model.new_brushpath([
        ((0.0, 0.0), (40.0, -60.0), (160.0, 60.0), (200.0, 0.0)),
    ])
    comps = brushpaths_model._brushpath_components(brushpath)
    comp = dict(comps[0])
    comp["styles"] = [dict(LEGACY_NOISE)]
    brushpath["components"] = [comp]
    return brushpath


def _payload(brushpath):
    payload = json.loads(document_model.serialize_document([brushpath]))
    payload["version"] = 2
    return payload


def _assert_legacy_noise_behaves_like_noise(testcase, loaded):
    comps = brushpaths_model._brushpath_components(loaded[0])
    # The stored legacy type is preserved on read, but consumers see Noise.
    testcase.assertEqual(comps[0]["styles"][0]["type"], "displacement")
    merged = _get_distortion_styles(comps[0])[0]
    testcase.assertEqual(merged["type"], "noise")
    testcase.assertTrue(_distortion_style_active(merged))

    sampled = waves_extra.sample_distorted_component(loaded[0], 0)
    base = [
        cubic_bezier_point(
            (0.0, 0.0), (40.0, -60.0), (160.0, 60.0), (200.0, 0.0), i / 24.0
        )
        for i in range(25)
    ]
    testcase.assertTrue(any(
        abs(sampled[i][0] - base[i][0]) > 1.0 or abs(sampled[i][1] - base[i][1]) > 1.0
        for i in range(1, len(base) - 1)
    ))


class TestNoiseDocumentMigration(unittest.TestCase):
    def test_legacy_json_document_reads_as_noise(self):
        text = json.dumps(_payload(_legacy_brushpath()))
        loaded = document_model.deserialize_document(text)
        _assert_legacy_noise_behaves_like_noise(self, loaded)

    def test_legacy_xml_document_reads_as_noise(self):
        root = ET.Element("athor", {
            "format": "animathor-document",
            "version": "2",
        })
        payload_el = ET.SubElement(root, "payload")
        payload_el.text = json.dumps(_payload(_legacy_brushpath()))
        loaded = document_model.deserialize_document_xml(ET.tostring(root, encoding="unicode"))
        _assert_legacy_noise_behaves_like_noise(self, loaded)

    def test_write_uses_canonical_noise_type(self):
        brushpath = _legacy_brushpath()
        comps = brushpaths_model._brushpath_components(brushpath)
        comp = dict(comps[0])
        _set_distortion_style(comp, LEGACY_NOISE)
        brushpath["components"] = [comp]

        written = document_model.serialize_document([brushpath])
        self.assertIn('"type": "noise"', written)
        self.assertNotIn('"type": "displacement"', written)


if __name__ == "__main__":
    unittest.main()
