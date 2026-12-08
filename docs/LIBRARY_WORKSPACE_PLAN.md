# Library Workspace — Plan

> Status: **Phase 0 answered except D-3; Phases 1–2 implemented; Phase 3 implemented for non-gated scope (D-2 browse includes Canvas shapes + stored entries with stable `library_id`s, selection/rename/insert/delete wired, untitled-N capture, grid view with labels, persistence/import edge-case tests); Phase 4 deferred for D-3; Phase 5 non-gated consolidation updated, D-3 sign-off deferred**. Analysis and finding IDs: `docs/LIBRARY_WORKSPACE_ANALYSIS.md`.
> Decision sources: `docs/GLOSSARY.md`, `docs/UBIQUITOUS_LANGUAGE_INTERVIEW.md` (Q2/Q8, 2026-11-30 clarifications), `docs/RENAME_BACKLOG.md` (B-07), `docs/UBIQUITOUS_LANGUAGE_IMPLEMENTATION_PLAN.md` (Phase 9).
> This is an execution record, not an authority change: `README.md` = behaviour, `docs/ARCHITECTURE.md` = structure, `docs/TEST_STATUS.md` = test counts.

## 1. Goal

Make the Library workspace match its decided model — a **view-only store of shapes for reuse**, separate from the Canvas workspace — so that users can browse, import, insert, and delete a specific library shape without touching the document by accident.

Success looks like: one consistent entry path, an explicit target for every library action, a real view-only boundary, and tests that lock each of these behaviours down.

## 2. Guardrails

1. **Do not guess blocked terms.** D-1/D-2 are answered and recorded in the interview/glossary/backlog; `shape state` remains internal. Artboard/group/symbol reuse, master update/detach (D-3), deeper hierarchy and artboard semantics (D-4) stay as-is until answered. Work on undecided gates is decision work, not code work.
2. **One canonical term per concept.** Canvas = document workspace; Library = shape store; Draw/Edit = Canvas subsections. Retire the "Draw workspace"/"Draw <-> Library" wording in comments (L-12).
3. **Never mutate the Canvas document from a Library interaction.** Library actions either read the store or switch to Canvas first; the user is told where the action happened.
4. **Persistence compatibility is mandatory.** Keep `meta.shape_states`, `shapeN` IDs, and the existing import-merge/save-to-opened-file contract working for old files. Any key or ID change needs a migration plus old/new round-trip tests.
5. **One user action = one undo step** for capture/insert/delete/import, per `docs/GLOSSARY.md`.
6. **UI changes pass layout gates.** Apply `config.MIN_ELEMENT_SPACING` and `docs/STYLE_GUIDE.md#Mandatory spacing rule`; run the spacing, overlap, icon and vocabulary guards.
7. **Small reversible slices.** One phase per PR; each phase adds or updates tests before changing behaviour where the behaviour is currently undefined.
8. **Doc authority split stays fixed.** No test counts in this plan or the analysis; counts go only to `docs/TEST_STATUS.md`.

## 3. Phase overview

| Phase | Name | Work | Exit gate | Status |
|---|---|---|---|---|
| 0 | Decisions and terminology | Answer D-1–D-4 (analysis §8); record answers verbatim; update glossary/backlog; decide whether UI keeps a labelled legacy term | Every gate has a recorded answer or an explicit deferral; no new label or data semantic invented from code convention | **D-1/D-2/D-4 answered (2026-12-01):** `untitled-N` until user-named; local Library = Canvas shapes; artboards are not the Library. D-3 explicitly deferred. Recorded in interview, glossary and backlog. |
| 1 | Characterization baseline | Tests for both workspace entry paths, empty routing, view-only input, render separation, import merge, capture/insert/delete/undo and save round trips | New tests pass against current behaviour; P0 gaps are documented by failing-or-pinned characterization as agreed | **Implemented:** `tests/test_library_workspace.py` pins entry paths, gating, targets, rendering, import merge, undo steps and save/open round trips |
| 2 | Boundary and target safety | Unify workspace switching; enforce view-only at the command/input boundary; make insert/delete target explicit; add visible feedback for empty/import/save | L-02, L-03, L-06, L-07 closed; UI and full-suite gates green | **Implemented:** shared `workspace_controller`, command gate, input gate, explicit targets and notices for empty Library, refused edits, no target, import result/error and save result/error |
| 3 | Browse and reuse UX | Per-library-item representation (list or thumbnails), names, selection, and a clear "insert here / back to Canvas" flow; remove render/selection mismatch | D-2 answered; L-01, L-04, L-05 closed; spacing/overlap/icon/vocabulary guards green | **Implemented for non-gated scope (2026-12-02):** Library panel lists Canvas shapes (stable `library_id`) and stored entries, supports selection/rename/Insert/Delete, Library canvas renders a labeled grid with selected highlight, D-1 menu labels use Library wording, and persistence/import/target edge-case tests added. D-3 reuse semantics remain deferred. |
| 4 | Reuse semantics | Only if D-3 decides it: master update/detach and deletion consequences. Keep artboards separate per D-4. | Decision recorded before code; new semantics covered by tests; no silent detachment | **D-4 answered; D-3 deferred (2026-12-01):** artboards stay Canvas regions, not Library entries; no master update/detach invented |
| 5 | Consolidation and sign-off | Single Library coordinator/owner, comments and architecture updated, coverage closed, docs refreshed, counts updated in `TEST_STATUS.md` | Full suite green; structural diagnostics run; docs consistent; domain sign-off recorded or explicitly deferred | **Implemented for the non-gated scope:** boundary owner, store-merge helper and architecture documented; source-comment wording cleaned; domain sign-off remains explicitly deferred with D-3 |

Phase 3 follows the answered D-1/D-2 gates. Phase 4 is deliberately gated: with D-3 deferred and D-4 resolved as distinct concepts, consolidation proceeds without inventing reuse behaviour.

## 4. Decision gates

| Gate | Question | Blocks | Required action |
|---|---|---|---|
| D-1 | User-facing name for a Library entry (current UI says "Shape State", glossary calls it internal) | L-01, all new UI labels | **Answered 2026-12-01:** default `untitled-N`, user may rename. Recorded in interview → glossary → backlog; update labels and entry storage accordingly. |
| D-2 | How the user picks a Library shape for insert/delete | L-02, L-05, Phase 3 | **Answered 2026-12-01:** local Library = Canvas shapes; browse list selection supplies the target. No `last dict key` fallback. |
| D-3 | Whether master edits propagate to instances and whether detach exists | L-08, Phase 4 | Deferred 2026-12-01; do not copy the symbol flow by convention |
| D-4 | Whether "artboard = shape library" still holds | L-09, Phase 4 | **Answered 2026-12-01:** no; artboards are Canvas layout regions, not Library entries |

Rule when a gate reopens: ask one observable question, record the answer verbatim in `docs/UBIQUITOUS_LANGUAGE_INTERVIEW.md`, update `docs/GLOSSARY.md` and `docs/RENAME_BACKLOG.md`, then schedule code work. Same rule as the existing B-gates.

## 5. Work packages

### Phase 0 — Decisions and terminology

- Review analysis §8 with the domain expert; record answers or a written deferral (owner/date if supplied).
- Decide whether "Shape State" is a deliberate legacy UI label until D-1 is answered, or whether the UI must change now. Never invent a replacement term in code.
- Update `docs/GLOSSARY.md`, `docs/RENAME_BACKLOG.md`, and `docs/UBIQUITOUS_LANGUAGE_INTERVIEW.md` only after the decision; do not touch behaviour in this phase.

### Phase 1 — Characterization baseline

Add tests (behaviour-neutral where possible) for:

- top-bar switcher vs `CMD.WORKSPACE`: empty-library routing must be the same for both entry paths (L-06);
- shape-state commands issued while `workspace == "library"`: assert the document is not mutated (L-03);
- render separation: Library shows stored definitions, Canvas shows document brushpaths (L-04);
- insert/delete target selection with two or more stored definitions (L-02);
- `Import Library…` merge: IDs reassigned, current entries preserved, save writes to the opened/current file (L-07);
- capture/insert/delete/import undo steps (one step per action);
- save/load round trip of `meta.shape_states` and the ID counter rebuild.

Test homes: extend `tests/test_all_features.py::TestShapeStateLibrary`, `tests/test_command_registry_dispatch.py`, and add a focused workspace-flow test module if needed. Record no counts here; update `docs/TEST_STATUS.md` after green runs.

### Phase 2 — Boundary and target safety

- Make workspace switching single-sourced: both the top-bar button and `CMD.WORKSPACE` call one helper that applies the empty-library routing and updates `workspace` plus `state["workspace"]` together (`src/controllers/menu_clicks.py`, `src/controllers/commands/tool_commands.py`).
- Gate shape-state commands and canvas input on `workspace`: in Library they either act on the store or route back to Canvas; never write `ctx.brushpaths` silently. Applies to `src/controllers/commands/view_commands.py`, `src/controllers/menu_pre_dispatch.py`, and any drag/selection path found by the Phase 1 audit.
- Make the insert/delete target explicit: pass a chosen Canvas shape/Library entry ID from the selected browse item; fail visibly when there is no target. The last-dictionary-key fallback is removed.
- Add user-visible feedback: empty library explains "Create shapes in Canvas" and stays in Canvas; import reports added entries; save reports that the library was written to the current file.
- Keep all existing persistence keys and undo behaviour; no new data model in this phase.

### Phase 3 — Browse and reuse UX

- Build the Library browse list from the shapes found in the Canvas document (D-2). Each entry has an identity, the default name `untitled-N` until user-renamed, a hit rect and a selection state.
- Selecting a browse entry supplies the target for insert/delete. Keep the "insert here / back to Canvas" flow explicit; do not restore the implicit last-dictionary-key target.
- Replace the current "render all definitions at their origins" branch in `src/controllers/render/scene_state.py` with the decided browse layout; keep document selection and edit overlays out of the Library view (L-04).
- Apply the decided D-1 wording to menu items, tooltips, browse labels, `README.md` and shortcuts help; run `tests/test_icons.py`, `tests/test_ui_spacing.py`, `tests/test_panel_control_overlaps.py`, and `tests/test_vocabulary_guard.py`.
- Keep the per-library-item hit rects under the existing `RECT_DOMAINS`/`panel_rects` ownership contract if they live in a panel; otherwise document the new owner in `docs/ARCHITECTURE.md`.
- Add error/empty/duplicate-name feedback paths for import (L-07) as decided in Phase 2.

### Phase 4 — Reuse semantics (gated)

- Only after D-3: define update/detach behaviour for library instances, including what happens to a master deletion and whether instances keep rendering after detach. Do not reuse the symbol command flow unless the decision says so.
- D-4 resolved: Canvas artboards and the Library store are distinct; keep `meta.artboards` separate from Library entries and do not revive the old alias wording.
- Update `docs/GLOSSARY.md` and `docs/RENAME_BACKLOG.md` with the decided semantics before code; add migration/routing tests for any persisted change.

### Phase 5 — Consolidation and sign-off

- Give Library a single owner/coordinator for switching, browse state, and store mutations; reduce the cross-module branches listed in analysis L-10. Keep `docs/ARCHITECTURE.md` as the structure authority.
- Refresh stale comments ("Draw <-> Library", "Draw workspace", "Draw subsection") without touching decided user-facing labels (L-12).
- Close L-11 by ensuring every finding marked P0/P1 has at least one test that would fail if the fix regressed.
- Update `README.md` (behaviour), `docs/ARCHITECTURE.md` (structure), `docs/TEST_STATUS.md` (counts), and this plan's status column. Run structural diagnostics used elsewhere in the project (`tools/complexity_score.py`, `tools/duplicate_functions.py --all`).
- Record domain sign-off, or an explicit deferral with owner/date if supplied.

## 6. Testing and quality gates

Run at every phase; record counts only in `docs/TEST_STATUS.md`:

- `python -m unittest discover -s tests -t .`
- `python -m unittest tests.test_ui_spacing tests.test_panel_control_overlaps tests.test_icons tests.test_vocabulary_guard` for any UI or label change
- `python -m unittest tests.test_document_migration` for any persisted-key or ID change
- Structural diagnostics from `tools/` for consolidation work

New tests required by this plan ( mapped to findings ):

1. Entry-path parity and empty-library routing (L-06).
2. View-only command/input gate (L-03).
3. Explicit insert/delete target with multiple definitions (L-02).
4. Render separation and no document selection overlays in Library (L-04).
5. Import merge and save-to-current-file (L-07).
6. One undo step per library action (strength retention).
7. Save/load round trip of `shape_states` and ID counter (compatibility retention).

## 7. Risks and mitigations

| Risk | Mitigation |
|---|---|
| A UX fix guesses a blocked domain term | Phase 0 decision gates; no new label before glossary/backlog update |
| View-only boundary breaks existing Canvas workflows | Characterization tests first; gate only Library interactions; keep Canvas commands unchanged |
| Explicit target changes which shape gets inserted/deleted | Decide D-2 first; test multi-entry cases; do not silently fall back to "last key" |
| Import/save changes overwrite the wrong file | Keep the decided merge-and-save-to-opened-file contract; test with two mock files |
| Browse layout violates spacing rules | Use `config.MIN_ELEMENT_SPACING`; run spacing/overlap gates per phase |
| Consolidation becomes a large unreviewable change | One phase per PR; coordinator extracted after behaviour is pinned by tests |
| Docs drift (counts or authority) | `docs/TEST_STATUS.md` is the only count authority; this plan links rather than duplicates counts |

## 8. Definition of done

- Library and Canvas are visually and behaviourally distinct: each entry path lands in the same workspace, and an empty Library explains how to create shapes rather than showing document content (L-06).
- Every library insert/delete has an explicit, user-visible target; no command uses dictionary order as an implicit target (L-02).
- No Library interaction mutates Canvas brushpaths or applies Canvas edit overlays; view-only is enforced at the command/input boundary (L-03, L-04).
- Users can browse named library shapes, import with visible results, and save with a clear destination (L-05, L-07).
- Terminology in UI, docs and code comments matches the glossary, or a deliberate labelled exception is recorded (L-01, L-12).
- D-3 is implemented per a recorded decision or explicitly deferred; D-4 is applied by keeping artboards separate from Library entries; no reuse semantics are invented (L-08, L-09).
- Library ownership is documented and behaviour no longer depends on scattered implicit branches (L-10), with coverage for every P0/P1 finding (L-11).
- Full suite and all UI/vocabulary/migration gates green; counts recorded in `docs/TEST_STATUS.md`; phase statuses updated here.
