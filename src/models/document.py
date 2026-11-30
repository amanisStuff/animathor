"""Model: document serialization (save/load) and export helpers.

The native format is a JSON payload (optionally wrapped in an XML ``.athors``
file). Two details matter for round-trip fidelity:

* brushpaths carry ``set`` fields (``corner_nodes``, ``hidden_segs``) whose
  elements are ``(segment_index, node_name)`` tuples; JSON has neither sets
  nor tuple keys, so they use an explicit tagged representation.
* ``meta.view`` records the camera and is restored on open.

Version 3 writes canonical brushpath keys and a legacy shadow key generated
from the same in-memory value.  A brushpath carries a **stroke**: its colour
and thickness are stored as ``stroke_color`` / ``stroke_width``.  Version 2
documents are still accepted, and the intermediate ``brushpath_color`` /
``brushpath_width`` names are still read.  The legacy keys are removed in a
future cleanup phase.
"""
import ast
import json
import os
import xml.etree.ElementTree as ET

from models.brushpaths import (
    inner_controls_from_segs,
    normalize_inner_controls,
    segs_from_inner_controls,
)

_SET_MARKER = "__animathor_set__"
_SET_FIELDS = ("corner_nodes", "corner_anchors", "hidden_segs")

_CURRENT_VERSION = 3
_SUPPORTED_VERSIONS = (2, 3)
# Canonical key first, legacy serialized key second. Applied recursively so
# top-level brushpaths, brushpath fields and meta.symbols definitions all move
# through one migration table.
_KEY_ALIASES = (
    ("brushpaths", "strokes"),
    # A brushpath carries a stroke: its colour and thickness.  `stroke_color` /
    # `stroke_width` are canonical; `brushpath_color` / `brushpath_width` are the
    # intermediate (2026-11-29) names and stay readable as legacy keys.
    ("stroke_color", "brushpath_color"),
    ("stroke_width", "brushpath_width"),
    ("corner_nodes", "corner_anchors"),
)


class DocumentFormatError(ValueError):
    """Raised when a document version is missing, unknown or malformed."""


def _check_version(version, source):
    if version is None:
        return 2  # earliest saved documents had no version field
    try:
        value = int(version)
    except (TypeError, ValueError):
        raise DocumentFormatError(f"Unsupported document version {version!r} in {source}") from None
    if value not in _SUPPORTED_VERSIONS:
        raise DocumentFormatError(f"Unsupported document version {value!r} in {source}")
    return value


def _normalize_keys(obj):
    """Read canonical and legacy keys from one source of truth."""
    if isinstance(obj, list):
        return [_normalize_keys(x) for x in obj]
    if isinstance(obj, dict):
        out = {str(k): _normalize_keys(v) for k, v in obj.items()}
        for canonical, legacy in _KEY_ALIASES:
            if legacy in out:
                if canonical not in out:
                    out[canonical] = out[legacy]
                del out[legacy]
        return out
    return obj


def _with_legacy_keys(obj):
    """Write a legacy shadow key from the same canonical JSONable value."""
    if isinstance(obj, list):
        return [_with_legacy_keys(x) for x in obj]
    if isinstance(obj, dict):
        out = {str(k): _with_legacy_keys(v) for k, v in obj.items()}
        for canonical, legacy in _KEY_ALIASES:
            if canonical in out:
                out[legacy] = out[canonical]
        return out
    return obj


def _prepare_data(data, source="document payload"):
    """Validate version and canonicalize legacy keys before restoration."""
    if isinstance(data, list):
        data = {"version": 2, "brushpaths": data, "meta": {}}
    if not isinstance(data, dict):
        raise DocumentFormatError(f"Document payload must be an object or list in {source}")
    version = _check_version(data.get("version"), source)
    data = dict(data)
    data["version"] = version
    return _normalize_keys(data)


def _to_jsonable(obj):
    if isinstance(obj, (set, frozenset)):
        # Stable order keeps serialization deterministic.
        return {_SET_MARKER: [_to_jsonable(x) for x in sorted(obj, key=repr)]}
    if isinstance(obj, tuple):
        return [_to_jsonable(x) for x in obj]
    if isinstance(obj, list):
        return [_to_jsonable(x) for x in obj]
    if isinstance(obj, dict):
        return {str(k): _to_jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (str, int, float, bool)) or obj is None:
        return obj
    # numpy scalars etc
    try:
        return float(obj)
    except Exception:
        return str(obj)


def _doc_payload(brushpaths, meta=None):
    canonical = {
        "format": "animathor-document",
        "version": _CURRENT_VERSION,
        "meta": _to_jsonable(_convert_brushpath_geometry(meta or {}, prefer_polar=False)),
        "brushpaths": _to_jsonable(_convert_brushpath_geometry(brushpaths, prefer_polar=False)),
    }
    return _with_legacy_keys(canonical)


def serialize_document(brushpaths, meta=None):
    return json.dumps(_doc_payload(brushpaths, meta), indent=2)


def serialize_document_xml(brushpaths, meta=None):
    root = ET.Element("athor", {"format": "animathor-document", "version": str(_CURRENT_VERSION)})
    payload = ET.SubElement(root, "payload")
    # store full document payload as JSON text inside XML for fidelity
    payload.text = json.dumps(_doc_payload(brushpaths, meta), ensure_ascii=False)
    try:
        ET.indent(root, space="  ", level=0)
    except Exception:
        pass
    return ET.tostring(root, encoding="unicode", xml_declaration=True)


def _freeze(obj):
    """Turn JSON lists back into hashable tuples (for set elements)."""
    if isinstance(obj, list):
        return tuple(_freeze(x) for x in obj)
    if isinstance(obj, dict):
        return {k: _freeze(v) for k, v in obj.items()}
    return obj


def _legacy_set(value):
    """Recover a set written by older versions as ``str(a_set)``."""
    if not isinstance(value, str):
        return value
    text = value.strip()
    if not (text.startswith("{") and text.endswith("}")):
        return value
    try:
        parsed = ast.literal_eval(text)
    except Exception:
        return value
    if isinstance(parsed, (set, frozenset)):
        return set(_freeze(x) for x in parsed)
    return value


def _keyify(obj):
    """Convert JSON-loaded node/width keys back to ``(i, name)`` tuples."""
    if isinstance(obj, list):
        return [_keyify(x) for x in obj]
    if isinstance(obj, dict):
        if _SET_MARKER in obj:
            values = obj[_SET_MARKER]
            if isinstance(values, list):
                return set(_freeze(_keyify(x)) for x in values)
        out = {}
        for k, v in obj.items():
            nk = k
            # brushpath-level maps use "seg_i,node_name" string keys (or str(tuple) legacy)
            if isinstance(k, str) and "," in k:
                s = k.strip()
                if s.startswith("(") and s.endswith(")"):
                    s = s[1:-1]
                parts = [p.strip().strip("'\"") for p in s.split(",", 1)]
                if len(parts) == 2:
                    try:
                        nk = (int(parts[0]), parts[1])
                    except Exception:
                        nk = k
            value = _keyify(v)
            if k in _SET_FIELDS:
                value = _legacy_set(value)
            out[nk] = value
        return out
    return obj


def _restore_brushpath_like(obj):
    """Reconstruct a brushpath dict (or nested structure) from JSON-loaded form."""
    def tuples(o):
        if isinstance(o, list):
            # point or seg: [[x,y],[x,y],[x,y],[x,y]] or [x,y]
            if len(o) == 2 and all(isinstance(x, (int, float)) for x in o):
                return (float(o[0]), float(o[1]))
            return tuple(tuples(x) for x in o)
        if isinstance(o, dict):
            return {k: tuples(v) for k, v in o.items()}
        return o
    if isinstance(obj, dict):
        return tuples(_keyify(obj))
    return obj


def _convert_brushpath_geometry(obj, prefer_polar=True):
    """Ensure brushpath-like dicts carry canonical polar inner controls.

    On load, stored polar records are authoritative and regenerate the absolute
    compatibility view; old geometry with only ``segs`` is converted.  On save,
    the in-memory ``segs`` are authoritative so polar records are refreshed from
    whatever geometry the app last wrote.
    """
    if isinstance(obj, list):
        return [_convert_brushpath_geometry(x, prefer_polar=prefer_polar) for x in obj]
    if isinstance(obj, tuple):
        return tuple(_convert_brushpath_geometry(x, prefer_polar=prefer_polar) for x in obj)
    if isinstance(obj, dict):
        out = {k: _convert_brushpath_geometry(v, prefer_polar=prefer_polar) for k, v in obj.items()}
        segs = out.get("segs")
        controls = out.get("inner_controls")
        if isinstance(segs, (list, tuple)):
            if prefer_polar and isinstance(controls, (list, tuple)):
                out["inner_controls"] = normalize_inner_controls(controls)
                out["segs"] = segs_from_inner_controls(segs, out["inner_controls"])
            else:
                out["inner_controls"] = inner_controls_from_segs(segs)
        elif isinstance(controls, (list, tuple)):
            out["inner_controls"] = normalize_inner_controls(controls)
        return out
    return obj


def _brushpaths_from_data(data):
    if isinstance(data, list):
        values = data
    elif isinstance(data, dict):
        values = data.get("brushpaths", [])
    else:
        values = []

    # Keyify first (set markers are JSON lists), then rebuild point tuples.
    restored = [_restore_brushpath_like(s) if isinstance(s, dict) else s for s in values]
    return [_convert_brushpath_geometry(s) for s in restored]


def _meta_from_data(data):
    if isinstance(data, dict):
        meta = data.get("meta") or {}
        if not isinstance(meta, dict):
            return {}
        meta = dict(meta)
        # Restore brushpath-like data stored in meta (e.g. symbol definitions).
        try:
            syms = meta.get("symbols")
            if isinstance(syms, dict):
                out_syms = {}
                for sid, sdef in syms.items():
                    if not isinstance(sdef, dict):
                        continue
                    nd = dict(sdef)
                    sbrushpaths = nd.get("brushpaths")
                    if isinstance(sbrushpaths, list):
                        nd["brushpaths"] = [
                            _convert_brushpath_geometry(_restore_brushpath_like(s))
                            for s in sbrushpaths
                        ]
                    out_syms[str(sid)] = nd
                meta["symbols"] = out_syms
        except Exception:
            pass
        return meta
    return {}


def deserialize_document_with_meta(text):
    data = _prepare_data(json.loads(text), "JSON document")
    return _brushpaths_from_data(data), _meta_from_data(data)


def deserialize_document_xml_with_meta(text):
    root = ET.fromstring(text)
    root_version = _check_version(root.attrib.get("version"), ".athors root")
    payload = root.find("payload")
    if payload is None or payload.text is None:
        # fallback: try legacy/nested forms
        brushpaths_el = root.find("brushpaths")
        if brushpaths_el is None:
            brushpaths_el = root.find("strokes")  # legacy v2 XML element
        if brushpaths_el is not None and brushpaths_el.text:
            data = _prepare_data(json.loads(brushpaths_el.text), "XML brushpaths")
            return _brushpaths_from_data(data), _meta_from_data(data)
        if root_version == 2:
            return [], {}
        raise DocumentFormatError("XML document has no payload")
    data = _prepare_data(json.loads(payload.text), "XML document")
    return _brushpaths_from_data(data), _meta_from_data(data)


def deserialize_document(text):
    return deserialize_document_with_meta(text)[0]


def deserialize_document_xml(text):
    return deserialize_document_xml_with_meta(text)[0]


def _is_athors_path(path):
    return str(path).lower().endswith(".athors")


def save_document(path, brushpaths, meta=None):
    if _is_athors_path(path):
        text = serialize_document_xml(brushpaths, meta)
    else:
        text = serialize_document(brushpaths, meta)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def load_document_with_meta(path):
    """Return ``(brushpaths, meta)`` so callers can restore camera state."""
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()
    if _is_athors_path(path):
        try:
            return deserialize_document_xml_with_meta(text)
        except DocumentFormatError:
            raise
        except Exception:
            # fallback in case content format differs
            return deserialize_document_with_meta(text)
    # auto-detect XML vs JSON
    stripped = text.lstrip()
    if stripped.startswith("<"):
        try:
            return deserialize_document_xml_with_meta(text)
        except DocumentFormatError:
            raise
        except Exception:
            pass
    return deserialize_document_with_meta(text)


def load_document(path):
    return load_document_with_meta(path)[0]
