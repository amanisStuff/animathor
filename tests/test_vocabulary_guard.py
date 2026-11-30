"""Phase 10 guard for retired ubiquitous-language terms.

Only canonical domain code, UI text and authoritative docs are scanned.  The
explicit allowlists cover Cairo/SVG vocabulary, quoted history, historical
guides, and migration code that must still read old persisted keys.

Domain correction (2026-11-30): **stroke** and **brushpath** are not
interchangeable.  A brushpath is the drawn geometry; a brushpath *carries* a
**stroke** (its colour and thickness).  The guard therefore bans `stroke`
only where it names the geometry, and requires the canonical stroke fields.
"""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# (label, pattern).  The same word can be legal in a renderer file, so each
# hit is checked against an explicit allowlist below.
FORBIDDEN = (
    # `stroke` as a name for the geometric object stays retired.
    ("geometry `strokes`", re.compile(r"\bstrokes\b", re.IGNORECASE)),
    ("geometry `stroke path`", re.compile(r"\bstroke paths?\b", re.IGNORECASE)),
    ("geometry `stroke geometry`", re.compile(r"\bstroke geometry\b", re.IGNORECASE)),
    ("geometry `stroke segments`", re.compile(r"\bstroke segments?\b", re.IGNORECASE)),
    ("geometry `stroke points`", re.compile(r"\bstroke points?\b", re.IGNORECASE)),
    ("geometry `selected stroke`", re.compile(r"\bselected strokes?\b", re.IGNORECASE)),
    ("geometry `active stroke`", re.compile(r"\bactive strokes?\b", re.IGNORECASE)),
    ("field `selected_strokes`", re.compile(r"\bselected_strokes\b")),
    ("field `active_stroke`", re.compile(r"\bactive_stroke\b")),
    ("field `stroke_mode`", re.compile(r"\bstroke_mode\b")),
    ("`brushmark`", re.compile(r"\bbrushmark\b", re.IGNORECASE)),
    ("`raw stroke`", re.compile(r"\braw stroke\b", re.IGNORECASE)),
    ("field `corner_anchors`", re.compile(r"\bcorner_anchors\b")),
    ("`is_corner_anchor`", re.compile(r"\bis_corner_anchor\b")),
    ("`set_anchor_smooth`", re.compile(r"\bset_anchor_smooth\b")),
    ("`merge_connected_strokes`", re.compile(r"\bmerge_connected_strokes\b")),
    ("`_close_path_if_needed`", re.compile(r"\b_?close_path_if_needed\b")),
    ("`default_displacement_params`", re.compile(r"\bdefault_displacement_params\b")),
    ("style `displacement`", re.compile(r"\bdisplacement\b", re.IGNORECASE)),
)

# The retired intermediate names for the stroke a brushpath carries.  They stay
# readable as persisted keys, so only non-migration source is checked.
RETIRED_STROKE_FIELDS = (
    ("field `brushpath_color`", re.compile(r"\bbrushpath_color\b")),
    ("field `brushpath_width`", re.compile(r"\bbrushpath_width\b")),
)

# Legacy-key migration code only.  Cairo/SVG need no exemption: the renderer
# and SVG use "stroke" with the same meaning as the domain (the colour and
# thickness a brushpath carries).
SOURCE_ALLOW = {
    "src/models/document.py": {
        "geometry `strokes`",
        "field `brushpath_color`",
        "field `brushpath_width`",
        "field `corner_anchors`",
    },
    "src/models/waves.py": {"style `displacement`"},
    "src/models/waves_extra.py": {"style `displacement`"},
    "src/views/panel_domain_effects.py": {"style `displacement`"},
}

HISTORICAL_DOCS = {
    "BUG_REPORT.md",
    "docs/GLOSSARY.md",
    "docs/RENAME_BACKLOG.md",
    "docs/SEMANTIC_SPLIT_ANALYSIS.md",
    "docs/SEMANTIC_SPLIT_PLAN.md",
    "docs/UBIQUITOUS_LANGUAGE_IMPLEMENTATION_PLAN.md",
    "docs/UBIQUITOUS_LANGUAGE_INTERVIEW.md",
}

# Lines in authoritative docs that explicitly quote or flag an old label.
DOC_LINE_MARKERS = (
    "older labels",
    "rename pending",
    "still open",
    "current label",
    "current ui label",
    "compatibility shim",
    "renderer-only",
    "still contains older",
    "intermediate",
    "correction",
)


def _iter_lines(path):
    return path.read_text(encoding="utf-8").splitlines()


def _doc_line_allowed(rel, line, label):
    if rel in HISTORICAL_DOCS:
        return True
    return any(marker in line.lower() for marker in DOC_LINE_MARKERS)


class TestVocabularyGuard(unittest.TestCase):
    def test_retired_terms_only_in_allowlisted_source(self):
        violations = []
        for path in sorted((ROOT / "src").rglob("*.py")):
            rel = path.relative_to(ROOT).as_posix()
            allowed = SOURCE_ALLOW.get(rel, set())
            for line_no, line in enumerate(_iter_lines(path), 1):
                for label, pattern in FORBIDDEN:
                    if pattern.search(line) and label not in allowed:
                        violations.append(f"{rel}:{line_no}: {label}: {line.strip()}")
                for label, pattern in RETIRED_STROKE_FIELDS:
                    if pattern.search(line) and label not in allowed:
                        violations.append(f"{rel}:{line_no}: {label}: {line.strip()}")
        self.assertEqual(violations, [], "\n".join(violations))

    def test_retired_terms_only_in_allowlisted_authoritative_docs(self):
        violations = []
        doc_paths = [ROOT / "README.md", ROOT / "docs/ARCHITECTURE.md", ROOT / "docs/TEST_STATUS.md"]
        for path in doc_paths:
            rel = path.relative_to(ROOT).as_posix()
            for line_no, line in enumerate(_iter_lines(path), 1):
                for label, pattern in FORBIDDEN:
                    if pattern.search(line) and not _doc_line_allowed(rel, line, label):
                        violations.append(f"{rel}:{line_no}: {label}: {line.strip()}")
                for label, pattern in RETIRED_STROKE_FIELDS:
                    if pattern.search(line) and not _doc_line_allowed(rel, line, label):
                        violations.append(f"{rel}:{line_no}: {label}: {line.strip()}")
        self.assertEqual(violations, [], "\n".join(violations))

    def test_stroke_is_the_canonical_appearance_term(self):
        """The brushpath/stroke correction must survive in code and docs."""
        brushpaths = (ROOT / "src/models/brushpaths.py").read_text(encoding="utf-8")
        self.assertIn('"stroke_color"', brushpaths)
        self.assertIn('"stroke_width"', brushpaths)
        glossary = (ROOT / "docs/GLOSSARY.md").read_text(encoding="utf-8")
        self.assertIn("| **stroke** |", glossary)
        self.assertIn("The **colour and thickness** a brushpath carries", glossary)


if __name__ == "__main__":
    unittest.main()
