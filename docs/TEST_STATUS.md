# Test status

> This file is the single authority for current test counts, per `docs/GLOSSARY.md#Doc authority`.
> Historical counts in `docs/SEMANTIC_SPLIT_ANALYSIS.md`, `docs/SEMANTIC_SPLIT_PLAN.md` and `BUG_REPORT.md` are superseded.

## Current result (2026-11-30)

Command:

```text
python -m unittest discover -s tests -t .
```

Result: **479 tests ran in 5.818s — OK**.

Baseline before the implementation was **432 tests — OK**. New tests cover document migration, canonical polar inner-control storage, Noise style migration and sampled-point offsets, snapping/joining/undo behaviour, node-revisit closure, panel event sync, the vocabulary guard, and the brushpath/stroke distinction.

## Focused gates

All commands were run from the repository root.

```text
python -m unittest tests.test_ui_spacing tests.test_panel_control_overlaps tests.test_icons tests.test_vocabulary_guard tests.test_brushpath_stroke_terms tests.test_document_migration
Ran 37 tests in 0.588s — OK

python -m unittest tests.test_document_migration tests.test_inner_controls tests.test_noise_migration tests.test_snap_join_undo tests.test_panel_event_sync
Ran 37 tests in 0.017s — OK

python -m unittest tests.test_noise_migration tests.test_noise_sampled_points
Ran 9 tests in 0.005s — OK

python -m unittest tests.test_duplicate_functions
Ran 8 tests in 0.030s — OK
```

Notes:

- Pygame emits a harmless `pkg_resources` deprecation warning. The suite also emits harmless `ResourceWarning` messages from test fixtures and intentionally logs `File not found: ...\missing.py` while exercising file-load failure handling.
- Icon loading keeps an unoptimized surface when no display exists, so a UI test that initializes fonts before a display cannot poison the icon cache.
- `python -m ruff check src tests` could not run in this environment: `No module named ruff`. The configured Ruff settings are in `pyproject.toml` (`E`, `F`, `W`, `I`, line length 120, `E501` ignored).
- `python tools/complexity_score.py` completed; the highest reported score was 8.
- `python tools/duplicate_functions.py --all` completed as a diagnostic. It reports small test-double helpers and the existing `duplicated.py` fixture; `tests/test_duplicate_functions.py` passes.

## Required gates

Run the full suite after every implementation phase. UI text/layout changes also require:

- `tests/test_ui_spacing.py`
- `tests/test_panel_control_overlaps.py`
- `tests/test_icons.py`
- `tests/test_vocabulary_guard.py`

Update the count in this file after the final green run.

## Phase 10 doc closure (2026-11-30)
- User chose to keep all deferred gates (B-01–B-13, B-13 edge cases) deferred with no owners/dates.
- Docs refreshed (glossary/backlog/plan/interview/test status). Temporary aliases/shadow writes/old-key reads retained for compatibility.
- Full suite last verified green: `python -m unittest discover -s tests -t .` → **Ran 470 tests in 9.675s OK**. Ruff unavailable in this environment (recorded above). Domain-expert sign-off remains pending if desired.

## Brushpath/stroke correction (2026-11-30)

The domain expert corrected the vocabulary: *"there is a mistake brush path and stroke are not interchangable, a brushpath can have a stroke (ie a color and thickness )"*.

- A **brushpath** is the drawn geometry; it carries a **stroke** (colour + thickness).
- Canonical fields are now `stroke_color` / `stroke_width`; the intermediate `brushpath_color` / `brushpath_width` names stay readable as legacy persisted keys and are still shadow-written.
- The colour panel tab is labelled **"Stroke"**, the width field **"Stroke width"**, and the colour-tab runtime value is `"stroke"`.
- `tests/test_brushpath_stroke_terms.py` covers the model, the persistence round trip, the legacy-key read and the UI labels; `tests/test_vocabulary_guard.py` now bans `stroke` only where it names the geometry.
- Verified: `python -m unittest discover -s tests -t .` → **Ran 479 tests in 5.818s OK**; UI spacing/overlap/icon/vocabulary/migration gates → **Ran 37 tests in 0.588s OK**. Ruff remains unavailable in this environment.
