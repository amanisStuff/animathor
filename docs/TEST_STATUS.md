# Test status

> This file is the single authority for current test counts, per `docs/GLOSSARY.md#Doc authority`.
> Historical counts in `docs/SEMANTIC_SPLIT_ANALYSIS.md`, `docs/SEMANTIC_SPLIT_PLAN.md` and `BUG_REPORT.md` are superseded.

## Current result (2026-11-30)

Command:

```text
python -m unittest discover -s tests -t .
```

Result: **487 tests ran in 6.125s — OK**.

Baseline before the implementation was **432 tests — OK**. New tests cover document migration, canonical polar inner-control storage, Noise style migration and sampled-point offsets, snapping/joining/undo behaviour, node-revisit closure, panel event sync, the vocabulary guard, the brushpath/stroke distinction, the Bake styles fix (fidelity + destructive warning), and the `anchor` → **node** vocabulary sweep.

## Focused gates

All commands were run from the repository root.

```text
python -m unittest tests.test_ui_spacing tests.test_panel_control_overlaps tests.test_icons tests.test_vocabulary_guard tests.test_brushpath_stroke_terms tests.test_document_migration
Ran 37 tests in 0.588s — OK

python -m unittest tests.test_ui_spacing tests.test_panel_control_overlaps tests.test_icons tests.test_vocabulary_guard tests.test_bake_styles
Ran 30 tests in 0.822s — OK

python -m unittest tests.test_ui_spacing tests.test_panel_control_overlaps tests.test_icons tests.test_vocabulary_guard tests.test_bake_styles
Ran 32 tests in 0.999s — OK (after the anchor -> node sweep)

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

## Bake styles fix (2026-11-30)

F-03 ("Bake styles does not work correctly") and the B-13 destructive warning are implemented.

- The bake now fits the **sampled styled outline** that was on screen. The fit no longer inherits the tracing point limit (`draw_max_points`); it always uses algorithm `"fit"` with `BAKE_FIT_EPSILON = 1.0` and `BAKE_FIT_MAX_POINTS = 240`.
- Measured deviation from the rendered styled outline: **max 14.016px → 0.700px**, **mean 4.372px → 0.160px**, and identical for `draw_max_points` 4 / 8 / 32.
- The polar `inner_controls`, the component segments and the per-node widths are re-synced after the bake (`_sync_inner_controls`, `_sync_component_segs`, `_remap_point_widths`).
- B-13 UI rule applied: **no confirmation dialog**; the destructive effect is announced in the "Bake styles" tooltip (`src/views/icons.py`) and in a "Warning: destructive" caption under the control (`src/views/panel_domain_effects.py`).
- New test file: `tests/test_bake_styles.py` (6 tests — outline fidelity, independence from the tracing point limit, style removal with polar controls in sync, component/brushpath segment alignment, tooltip warning, warning caption).
- Verified: `python -m unittest discover -s tests -t .` → **Ran 485 tests in 6.131s OK**; UI spacing/overlap/icon/vocabulary/bake gates → **Ran 30 tests in 0.822s OK**. Ruff remains unavailable in this environment.

## `anchor` → node sweep (2026-11-30)

The decided term **node** (the draggable on-curve dot) was still leaking through identifiers, comments and UI text.

- **Code:** `add_anchor_at` → `add_node_at`, `delete_anchor` → `delete_node`, `_anchor_handle_slots` → `_node_handle_slots`, `_mirror_anchor` → `_mirror_node`, `marker_anchors` → `marker_nodes`, `add_anchor` → `add_node`, `_bezier_pen_add_anchor` → `_bezier_pen_add_node`; the Bezier-pen runtime key `"anchors"` → `"nodes"` (`ctx.nodes`).
- **UI:** "Nodes / curve", slider "Nodes", "Boost nodes", "Boost Node Limit", "Tracing: Fit (fewest nodes)", "Backspace: undo last node."; "Join to merge" → "then use Join"; "Apply to" → "Affects"; "Release mouse to apply." → "Release mouse to replace the brushpath."; "click ON to apply" → "click ON to enable"; "Enter: finish open path." → "Enter: complete the path."; "Esc to finish" → "Esc to end"; "nodes/handles unchanged" → "nodes/inner controls stay."; "drag nodes and handles" → "drag nodes and inner controls".
- **Internal wording:** the joining action no longer uses "merge" (`merged` → `joined` in `src/models/brushpaths.py`, docstrings now say "join").
- **Kept (allowlisted, non-domain):** `shape_menu_anchor`, `bbox_handle_anchor_local`, the legacy persisted key `corner_anchors`; "sampled points" (the decided Noise wording) and a star's "Points" (its tips).
- **Guard:** `tests/test_vocabulary_guard.py` gained two tests — `anchor` is banned in domain code and tests (with the allowlist above), and user-facing strings may not use `merge`, `apply`, `anchor`, `finish`, `commit`, `point handle`, `nodes and handles`, `point limit` or "points / curve".
- **README (behaviour authority):** "Points / curve" → "Nodes / curve", "points per curve" → "nodes per curve", "move on-curve points" → "move a node along the curve", the "freehand sketch" wording is now "your pointer movement as a **sketch**", and the terminology note states that "anchor" and "Selection" are no longer on screen.
- Verified: `python -m unittest discover -s tests -t .` → **Ran 487 tests in 6.125s OK**; UI spacing/overlap/icon/vocabulary/bake gates → **Ran 32 tests in 0.999s OK**. Ruff remains unavailable in this environment.
