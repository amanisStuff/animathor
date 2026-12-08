# Library Workspace — Analysis

> Status: **analysis complete; D-1/D-2/D-4 answered, D-3 deferred; Phase 3 browse slice implemented (2026-12-02)**. This document describes the Library workspace and records which gaps were fixed; it does not override the authoritative docs. Execution plan: `docs/LIBRARY_WORKSPACE_PLAN.md`.
> Decision sources: `docs/GLOSSARY.md` (workspace and reuse terms), `docs/UBIQUITOUS_LANGUAGE_INTERVIEW.md` (Q2/Q8, 2026-11-29/30 clarifications), `docs/RENAME_BACKLOG.md` (B-07), `docs/UBIQUITOUS_LANGUAGE_IMPLEMENTATION_PLAN.md` (Phase 9).
> Doc authority is unchanged: `README.md` = behaviour, `docs/ARCHITECTURE.md` = structure, `docs/TEST_STATUS.md` = test counts.

## 1. Question and scope

"Library workplace" is read here as the app's **Library workspace** — the separate shape store, not the Canvas workspace. This analysis covers its purpose, current implementation, user flows, strengths, and the gaps that need either a domain decision or an implementation change. It does not re-open decided glossary terms.

## 2. Decided baseline

| Aspect | Decision (source) |
|---|---|
| Canvas workspace | Where drawing and editing happen; contains the **Draw** and **Edit** subsections. `draw` is not a workspace value. (`docs/GLOSSARY.md#Canonical terms — workspace and reuse`) |
| Library | A separate store of **shapes** for reuse in workspaces that do not exist yet; **view-only** for shape definitions. Create/edit in Canvas, then add to Library. (`docs/GLOSSARY.md`, `docs/UBIQUITOUS_LANGUAGE_INTERVIEW.md` §Q8 + 2026-11-30 notes) |
| Import | "Import Library…" **merges** `shape_states` from another file into the current library, reassigning IDs; saving writes the merged result to the opened/current file. (2026-11-30 decision) |
| Empty library | Routes the user to the Canvas workspace to create shapes. (B-07 / F-06) |
| Current split | User confirmed the Canvas/Library split is sufficient for now; deeper reuse hierarchy stays open. (`docs/UBIQUITOUS_LANGUAGE_IMPLEMENTATION_PLAN.md`, Phase 9) |
| `shape state` | Developer/internal term, **not** a domain-expert concept; not to be used in user-facing/domain docs as a defined concept. (`docs/GLOSSARY.md`, open terms) |

## 3. Current implementation map

| Concern | Location | What it does today |
|---|---|---|
| Workspace state | `src/controllers/app_state.py` (`workspace="canvas"`), `src/controllers/commands/context.py`, `src/controllers/workspace_controller.py` | `CMD.WORKSPACE` and the top-bar button call one switch helper; an empty store routes back to Canvas with a notice. |
| Top-bar switcher | `src/views/menu.py`, `src/controllers/menu_clicks.py` | Draws a single button labelled `Canvas`/`Library`; click handling delegates to `workspace_controller.toggle_workspace(...)`. |
| Shape-store data | `src/controllers/app_state.py` `AppState.document.shape_states`, `src/controllers/commands/file_commands.py` | `shape_states` are document meta, loaded from saved files; the counter is rebuilt from `shapeN` IDs. |
| Capture / insert / delete | `src/controllers/shape_state_controller.py`, `src/controllers/commands/view_commands.py` | Capture normalizes selected brushpaths to the selection bbox; insert deep-copies a definition as a new instance; delete removes the definition and detaches referencing brushpaths. A missing explicit target produces a notice and no undo step. |
| Library rendering | `src/controllers/render/scene_state.py`, `src/controllers/workspace_controller.py` | Library renders copies of stored definitions translated by their stored origin; document fallback, selection, edit overlays, live sketch and snap point are suppressed. No per-item selection or layout yet (D-2). |
| Input gating | `src/controllers/commands/registry.py`, `src/controllers/mouse_button_down.py`, `src/controllers/menu_pre_dispatch.py`, `src/controllers/event_loop.py` | Document commands are refused in Library; canvas/panel/slider input is gated and reports where editing happens. |
| Persistence / import | `src/controllers/commands/file_commands.py`, `src/controllers/shape_state_controller.py` | Save writes `shape_states` into meta and reports the destination; Import Library merges with fresh IDs and reports added, duplicate, empty or unreadable results. |
| Tests | `tests/test_library_workspace.py`, `tests/test_all_features.py`, `tests/test_command_registry_dispatch.py`, `tests/test_ui_theme.py` | Focused tests pin entry paths, gating, targets, rendering, import/save feedback, undo and persistence; older tests cover helper and menu behaviour. |

## 4. Current user flows

1. **Create:** draw/edit shapes in Canvas → select them → **Edit → Save Shape State**. The source brushpaths become masters marked `shape_state_id` / `shape_state_is_master` / `shape_state_instance_id`.
2. **Browse:** switch to Library with the top-bar button. Saved definitions are drawn as canvas content. If the store is empty, the switcher keeps the user in Canvas.
3. **Reuse:** back in Canvas, **Edit → Insert Shape State** adds an instance of the definition identified by a selected instance. With no target, it reports that a Library shape must be selected and makes no change.
4. **Import:** **File → Import Library…** merges definitions from another file into the current library and reports the added count, duplicate names, an empty source or a read error.
5. **Persist:** **Save/Save As** writes the library into the opened/current document's meta and reports success or failure.
6. **Remove:** **Edit → Delete Shape State** deletes the definition identified by a selected instance and detaches every brushpath that referenced it; with no target it reports that and makes no change.

## 5. Strengths

- The concept split is decided and documented: Canvas owns the document; Library owns reusable shapes; Library is view-only. (`docs/GLOSSARY.md`, `docs/UBIQUITOUS_LANGUAGE_INTERVIEW.md`)
- Stored definitions are normalized to a bbox origin, so insertion is a translation rather than a re-fit; deep copies prevent aliasing between definition and instances (`tests/test_all_features.py::TestShapeStateLibrary`).
- Save/import/save-to-current-file semantics are explicit and recorded; import reassigns IDs to avoid collisions.
- Library operations bundle into one undo step per action, consistent with the one-undo-step rule in `docs/GLOSSARY.md`.
- The workspace command uses canonical `canvas`/`library` values, and a vocabulary guard exists for retired terms.

## 6. Findings

The table records the original audit findings; §9 records what has since been closed, advanced, or left gated.

Severity: **P0** = blocks the stated decision or can mutate the wrong data; **P1** = user-facing gap; **P2** = cleanup / coverage.

| ID | Finding | Evidence | Impact | Sev |
|---|---|---|---|---|
| L-01 | **User-facing term conflicts with the glossary.** Menu items say "Save/Insert/Delete Shape State", but `shape state` is recorded as an internal developer term that must not be used as a user-facing domain concept. | `src/views/menu.py:54–56` vs `docs/GLOSSARY.md` open terms; B-07 | Either the glossary needs a decided user-facing term or the UI needs an explicit labelled exception. Guessing a name is not allowed. | P1 |
| L-02 | **No explicit target for insert/delete.** Both commands pick the ID from a selected brushpath, then silently fall back to `list(shape_states.keys())[-1]`. Without a browse/selection affordance, "the last library entry" is arbitrary. | `src/controllers/shape_state_controller.py:55–61`, `src/controllers/commands/view_commands.py:253–263` | Users can insert or delete the wrong shape; dictionary order is an accidental contract. | P0 |
| L-03 | **View-only is only partially enforced.** Mouse-down cancels drawing, but other canvas input and the shape-state menu commands are not workspace-gated; `CMD.WORKSPACE` toggles unconditionally. | `src/controllers/menu_pre_dispatch.py:17–20`, `src/controllers/commands/tool_commands.py:9–11`, `src/controllers/commands/view_commands.py:237–265` | Save/Insert/Delete or edit gestures can mutate the **document** while the user believes they are browsing the Library. | P0 |
| L-04 | **Rendered content and selection state refer to different collections.** Library renders copied definitions, but `render_scene` still passes `ctx.selected_shapes`, `edit_mode` and brushpath-mode settings computed for document indices. | `src/controllers/render/scene_state.py:24–45,80–102` | Selection may highlight the wrong library item or no item; edit overlays described as view-only appear over browse content. | P1 |
| L-05 | **Library has no browse affordance.** All definitions are drawn on top of each other at their stored origins; there is no list, name, thumbnail, or per-item hit rect. | `src/controllers/render/scene_state.py:24–45` | The workspace cannot support the "browse/insert context" promised by the glossary; L-02 follows from this. | P1 |
| L-06 | **Two entry paths disagree on empty-library behaviour.** The top-bar switcher stays in Canvas when the store is empty; `CMD.WORKSPACE` toggles anyway, and rendering then falls back to document brushpaths because `ctx.shape_states` is empty. | `src/controllers/menu_clicks.py:24–35`, `src/controllers/commands/tool_commands.py:9–11`, `src/controllers/render/scene_state.py:24` | "Library" can display the Canvas document with no explanation; users cannot tell which collection they are looking at. | P0 |
| L-07 | **Import is silent and has no result feedback.** Errors are swallowed; a successful merge only reassigns IDs and supplies generic names, with no duplicate detection or user-visible confirmation/count. | `src/controllers/commands/file_commands.py:115–136` | Users cannot tell whether an import worked, what was added, or why nothing appeared; repeated imports can create same-named states. | P1 |
| L-08 | **Master/instance relationship is one-way.** Capture marks sources as masters, but there is no update/detach path for shape states (symbols have one); delete silently detaches instances into plain brushpaths. | `src/controllers/shape_state_controller.py:44–48,95–106`; `src/controllers/commands/view_commands.py:215–233` (symbol equivalent) | Reuse expectations are ambiguous; whether edits should propagate is an open domain question, not a code decision. | P1 |
| L-09 | **Artboard vs Library remains deliberately conflated.** "Artboard = shape library for now" is recorded, while the View menu exposes artboard commands on Canvas and `artboards` is separate document meta. | `docs/GLOSSARY.md` open terms (B-07), `src/views/menu.py:78–81`, `src/controllers/render/scene_state.py:100–101` | Two independently evolving concepts can drift; a future decision could require a data migration. | P2 |
| L-10 | **Library behaviour is spread across five modules.** Switching, gating, rendering, commands, persistence and capture have separate owners; there is no Library domain coordinator. | `menu_clicks.py`, `menu_pre_dispatch.py`, `scene_state.py`, `view_commands.py`, `file_commands.py`, `shape_state_controller.py` | Fixes to L-02/L-03/L-06 require touching several modules; regressions are easy. `docs/ARCHITECTURE.md` does not name a Library owner. | P1 |
| L-11 | **Test coverage is narrow.** Four helper tests cover capture/insert/delete; the switcher has only a draw/hit-rect test and the command only a toggle test. No tests cover empty routing, import merge, view-only gating, render separation, or undo of library actions. | `tests/test_all_features.py:1759–1808`, `tests/test_ui_theme.py:363`, `tests/test_command_registry_dispatch.py:25` | The P0/P1 gaps above are not guarded; a refactor can silently change Library behaviour. | P1 |
| L-12 | **Stale wording in code comments.** Comments still say "Draw <-> Library", "Draw workspace", and "Draw subsection" in places where the canonical pair is Canvas/Library; the switcher button says `Canvas`, not "Canvas workspace". | `src/views/menu.py:130`, `src/controllers/menu_clicks.py:21`, `src/controllers/render/scene_state.py:25` | Reinforces the retired "Draw workspace" model for maintainers. No user-visible label regression in the button itself. | P2 |

## 7. Priority summary

1. **Done: data safety and consistency** — L-02, L-03, L-06. The workspace boundary is real and insert/delete no longer use an implicit target.
2. **In progress: browse/reuse foundations** — L-04 and L-07 are closed; D-1/D-2 are answered, so `untitled-N` naming and Canvas-shape browsing now define the remaining L-01/L-05 work.
3. **Structural hardening** — L-12 is closed and L-10/L-11 are advanced; D-4 resolves L-09 as distinct concepts, while L-08 remains tied to deferred D-3.

## 8. Domain gates

- **D-1 answered (2026-12-01):** *"untitled-n untill they name it themselves"*. A Library entry's default name is `untitled-N`; the user may rename it.
- **D-2 answered (2026-12-01):** *"all the shapes found in the canvas are part of the local library"*. The local Library is the Canvas document's shapes; a browsed/selected shape supplies the insert/delete target.
- **D-3 deferred (2026-12-01):** whether editing a master updates instances, and whether detach exists. (Blocks L-08)
- **D-4 answered (2026-12-01):** *"actually an art board is not the same thing as the library"*. Artboards are Canvas layout regions, not Library entries.

Answers are recorded verbatim in `docs/UBIQUITOUS_LANGUAGE_INTERVIEW.md`; the glossary and backlog were updated before labels or data semantics change.

## 9. Implementation status (2026-12-01)

The non-gated part of `docs/LIBRARY_WORKSPACE_PLAN.md` (Phases 1–2 plus the non-gated consolidation in Phase 5) is implemented:

- **L-06 closed:** `src/controllers/workspace_controller.py` owns switching; the top-bar switcher and `CMD.WORKSPACE` share the same empty-library routing and publish a visible notice.
- **L-03 closed:** `dispatch_command` refuses document commands in Library; mouse-down, ruler/guide input and document-bound sliders are gated; the notice explains where editing happens.
- **L-02 closed:** insert/delete no longer fall back to the last dictionary entry; a missing target produces a notice and no undo step.
- **L-04 closed:** Library renders stored definitions only, with no document selection, edit overlays or live sketch.
- **L-07 closed:** Import Library reports the added count and duplicate names, empty sources and read errors; Save/Save As report success or failure. `merge_library_states(...)` reassigns IDs with collision avoidance while preserving existing entries and names.
- **L-10 advanced:** workspace switching, notices, the view-only allowlist, scene selection and store merging have named owners; `docs/ARCHITECTURE.md` records the contract.
- **L-11 advanced:** `tests/test_library_workspace.py` pins both entry paths, view-only refusal, allowed view commands, explicit targets, scene selection, render separation, import merge/feedback, save/open round trips, counters and one-step undo. Test results are recorded in `docs/TEST_STATUS.md`.
- **L-12 closed:** stale "Draw <-> Library", "Draw workspace" and "Draw subsection" wording was removed from `src/`; no new user-facing term was introduced.
- **D-3 still deferred:** L-08 remains open; D-4 resolves L-09 by keeping artboards distinct, and no master/detach behaviour was invented.
- **Phase 3 implemented for non-gated scope (2026-12-02):** Library panel browse list includes Canvas shapes (stable `library_id`) and stored entries, with visible selection, rename flow, `untitled-N` default on capture, labeled grid rendering with selected highlight, and Insert/Delete wired to browse selection (switch to Canvas before document mutation). Persistence/import/target edge-case tests added. D-3 reuse semantics remain explicitly deferred.

## 10. Conclusion

The Library workspace has a sound documented model and a working persistence core. The safety gaps (wrong collection shown, commands acting on the wrong data, implicit insert/delete targets) are fixed and covered by tests. D-1/D-2 now define the remaining browse/reuse UX: entries start as `untitled-N` and the local Library is the Canvas document's shapes. D-3 stays deferred and D-4 keeps artboards separate; the plan in `docs/LIBRARY_WORKSPACE_PLAN.md` records that sequence.
