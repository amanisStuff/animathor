# Ubiquitous Language Implementation Plan

> Status: **implemented with formal domain deferrals (2026-11-29)**. Applied renames, features and compatibility decisions are recorded in `docs/RENAME_BACKLOG.md`; exact test results are recorded in `docs/TEST_STATUS.md`.
> Decision source: `docs/UBIQUITOUS_LANGUAGE_INTERVIEW.md` → `docs/GLOSSARY.md` → `docs/RENAME_BACKLOG.md`.
> Historical development guides such as `docs/SEMANTIC_SPLIT_PLAN.md` are not execution authority; see `docs/GLOSSARY.md#Doc authority`.

## 1. Goal

Make code, UI text and documentation use the paper-drawing vocabulary agreed in the interview, without changing drawing behaviour. The only intended behaviour changes are explicit follow-ups: snap-without-join, snapping-toggle verification, and the non-blocking Bake styles fix.

## 2. Guardrails

1. **Domain expert language wins.** Code names, maths wording and other vector-editor terms never override the glossary.
2. **One canonical term per concept.** Retired words must not appear in new domain, UI, doc or field names.
3. **Blocked terms stay blocked.** Do not invent meanings for `curve`/`component`, the effects family label, fill kinds, cut/gap semantics, `merge`, `snap_kind` values, lifecycle verbs, bake semantics, or reuse concepts.
4. **Rename-only phases are behaviour-neutral.** A phase may change names and labels only; feature work is isolated in its own phase.
5. **Persistence compatibility is mandatory.** Old documents must keep loading while new keys are introduced. See §5.
6. **Renderer exception:** Cairo's `stroke()` is the same word the domain uses for the colour + thickness a brushpath carries, so no terminology exception is needed. `stroke` as a name for the *geometric object* stays banned outside the renderer/SVG allowlist.
7. **UI layout is a test gate.** Any label or control change must keep `tests/test_ui_spacing.py` green; independent UI elements must satisfy the spacing rule in `docs/STYLE_GUIDE.md#Mandatory spacing rule`.
8. **Doc authority split is fixed:** `README.md` = behaviour, `docs/ARCHITECTURE.md` = architecture, `docs/TEST_STATUS.md` = test counts, `SEMANTIC_SPLIT_*` = historical. Do not put counts in `README.md` or architecture claims in the glossary.

## 3. Phase overview

| Phase | Name | Work | Exit gate | Status |
|---|---|---|---|---|
| 0 | Governance and decision gates | Assign owners/dates; resolve or explicitly defer blocked items | Every blocked item has an owner + date or a written deferral | **Deferral recorded.** All B-01–B-13 are formally deferred below; no domain term was guessed. Owners and review dates remain TBD. |
| 1 | Baseline and characterization | Run full suite; add tests for current save/load keys, mode values, labels, join/close/snap behaviour; create `docs/TEST_STATUS.md` | Baseline recorded; characterization tests pass | **Complete.** See `docs/TEST_STATUS.md`. |
| 2 | Documentation first | Apply D-01–D-06 from the backlog under the approved doc split | Docs use glossary terms; no stale authority remains | **Complete.** D-07 sign-off remains pending domain owners. |
| 3 | User-facing labels and tips | Apply R-01, R-06–R-09, R-12, R-13 in views/menu/tooltips/README | UI tests, icon-tip tests and spacing tests pass | **Complete.** |
| 4 | Mode and workspace values | Apply R-01/R-02 internally with aliases where needed | Command dispatch, menu, toolbar and Canvas/Library rendering tests pass | **Complete.** |
| 5 | Core data vocabulary | Apply R-03–R-05 (`stroke`→`brushpath` for the geometry, `brushmark`→`brushpath`, `raw stroke`→`sketch`) and R-14 (`brushpath_color`/`brushpath_width`→`stroke_color`/`stroke_width`) | Old/new persistence round trips pass; `stroke` never names the geometry | **Complete.** Compatibility shim and migration retained. |
| 6 | Geometry and interaction verbs | Apply R-08, R-10, R-11; implement F-01/F-02; verify one undo step | Node-revisit closure, joining/closing and snapping tests pass | **Complete for decided scope.** B-01, B-04, B-09–B-12 deferred. |
| 7 | Effects family and Noise | Apply R-09 and F-07; family label only after B-02 | `type="noise"` migration and sampled-point-offset tests pass | **Complete for decided scope.** B-02 family label deferred. F-03 (Bake styles correctness) and the B-13 UI warning are **applied 2026-11-30** — see `docs/TEST_STATUS.md`. |
| 8 | Shape fill semantics | After B-03, reconcile shape fill vs fill appearance | Fill invariant and pattern/gradient/colour tests pass | **Complete (2026-11-29): `brushpath_has_fill` now includes pattern; full suite green.** |
| 9 | Workspace reuse | After B-07, implement F-06 and Canvas/Library split | Import/empty-library flow tests pass | **Addressed for current scope (2026-11-30): B-07 clarified; F-06 implemented (empty-library routes to Canvas; "Import Library…" merges shape_states from another file into opened/current file). User confirmed Canvas/Library split sufficient (Canvas = document brushpaths; Library = view-only shape states). Deeper reuse details open only if new requirements arise.** |
| 10 | Cleanup and sign-off | Remove temporary aliases; add lint guards; update `docs/TEST_STATUS.md` | Full suite green; glossary/backlog signed off | **Executed with recorded exceptions.** Guard, UI and full-suite gates pass; Ruff is unavailable in this environment; domain sign-off pending. |

Phases 8–9 remain formally deferred; Phase 10 was executed for all decisions available without domain answers. Compatibility aliases are intentionally retained for persistence support and are covered by the vocabulary guard.

**Correction applied 2026-11-30 (domain expert):** *"there is a mistake brush path and stroke are not interchangable, a brushpath can have a stroke (ie a color and thickness)"*. A **brushpath** is the drawn geometry; it carries a **stroke** (colour + thickness). R-14 therefore renames the appearance fields back to `stroke_color` / `stroke_width`, labels the colour tab **"Stroke"**, and keeps `stroke` banned only as a name for the geometry. Recorded in `docs/UBIQUITOUS_LANGUAGE_INTERVIEW.md` §5, `docs/GLOSSARY.md` and `docs/RENAME_BACKLOG.md`.

## 4. Decision gates

These gates come from `docs/RENAME_BACKLOG.md` §2, "Blocked renames". They are prerequisites, not optional commentary.

| Gate | Decision needed | Blocks | Disposition |
|---|---|---|---|
| B-01 | Name for a cubic piece, a whole brushpath and a selectable sub-piece | `selected_curve`, `selected_curves`, Curve mode, Split curve, Phase 6/8 wording | Formally deferred 2026-11-29; owner TBD; review TBD |
| B-02 | Canonical effects family label (intersects brushpath modifiers vs brushpath style model) | `wave_*` namespace, family UI label, module wording, Phase 7 | Formally deferred 2026-11-29; owner TBD; review TBD |
| B-03 | Whether colour, gradient and pattern are shape fill kinds; definition of "has a fill" | `stroke_has_fill`, fill fields, Phase 8 | Formally deferred 2026-11-29; owner TBD; review TBD |
| B-04 | Cut vs razor vs split verb | Cutter names and UI label "Split curve", Phase 6 | Formally deferred 2026-11-29; owner TBD; review TBD |
| B-05 | Gap = total opening or per-side trim; multi-gap rule | `cut_gap / 2.0` in `cutter_commit.py:29`, gap docs | Formally deferred 2026-11-29; owner TBD; review TBD |
| B-06 | Whether the sketch artifact is renamed `Brush` | `sketch` glossary entry and Phase 5 comments/fields | Formally deferred 2026-11-29; owner TBD; review TBD |
| B-07 | Definitions of group/symbol/shape state/artboard and "create a new library" | Partially decided (2026-11-29): group/symbol not used; shape state developer-only; artboard = shape library for now (**superseded by D-4 on 2026-12-01**: they are distinct); “create new library” = go to Canvas to create shapes, save library file to persist else discarded. | Reuse hierarchy, Phase 9 (F-06 clarified) | Partially decided. |
| B-08 | Future meaning of `merge` | Any attempt to reuse `merge`; Phase 6 cleanup | Formally deferred 2026-11-29; owner TBD; review TBD |
| B-09 | Mapping of `snap_kind` values `connect`/`assist` to joining/snapping | `snap_kind` rename and snap-without-join implementation detail, Phase 6 | Formally deferred 2026-11-29; owner TBD; review TBD |
| B-10 | Whether `sketch node` is a distinct term | Glossary wording and Phase 6 UI text | Formally deferred 2026-11-29; owner TBD; review TBD |
| B-11 | Internal topology junction term | Internal graph function/field names, Phase 6 | Formally deferred 2026-11-29; owner TBD; review TBD |
| B-12 | Internal names for finish/commit/bake | Lifecycle helper naming, Phase 6/10 | Formally deferred 2026-11-29; owner TBD; review TBD |
| B-13 | Bake reversibility/destructiveness and correctness scope | **Addressed 2026-11-30:** destructive by user choice, no confirm dialog, warning in the Bake styles tooltip and under the control; the bake reproduces the styled outline (F-03). | Addressed; owner TBD; review TBD |

All B-01–B-13 are explicitly deferred, not resolved: the domain expert has not supplied answers, owners or review dates, and no meaning was guessed from code conventions. Affected literals, labels and storage keys remain unchanged where their gate is open. Rule when a gate reopens: ask the domain expert one observable question, record the answer verbatim in `docs/UBIQUITOUS_LANGUAGE_INTERVIEW.md`, update `docs/GLOSSARY.md` and `docs/RENAME_BACKLOG.md`, then schedule code work. Do not resolve a gate by majority vote or by code convention.

## 5. Persistence and compatibility strategy

Implemented in `src/models/document.py`:

1. The writer emits `version: 3`; readers accept v2, v3 and unversioned legacy lists, and reject unknown versions with `DocumentFormatError`.
2. `_KEY_ALIASES` is the single source of truth for canonical and legacy keys. `_normalize_keys()` converts legacy reads recursively, including top-level brushpaths, brushpath fields and `meta.symbols[*]`; `_with_legacy_keys()` writes a legacy shadow key from the same canonical value.
3. Renamed keys handled there are `strokes`→`brushpaths`, `corner_anchors`→`corner_nodes`, and the appearance keys `brushpath_color`/`brushpath_width`→`stroke_color`/`stroke_width` (a brushpath carries a **stroke**: its colour and thickness — see the 2026-11-30 correction). The intermediate `brushpath_color`/`brushpath_width` names stay readable and are still shadow-written. `hidden_segs` remains unchanged because the glossary does not retire it. Nested legacy symbol definitions go through the same table.
4. Style reads accept `type="displacement"` and canonicalize it to `type="noise"`; writes use `type="noise"`.
5. Brushpaths carry canonical polar `inner_controls` alongside the absolute `segs` compatibility view. Loading treats stored polar controls as authoritative; saving refreshes them from in-memory `segs`. Old geometry with only `segs` is converted on load.
6. Legacy shadow writes and old-key reads are intentionally retained until a release window permits removing them; the vocabulary guard allowlists only this migration code and the renderer/SVG exceptions. Conversion is covered by v2/v3 JSON and XML fixtures, both-key documents, legacy styles, corrupt/unknown versions, and one-undo tests.

Runtime-only literals (`tool_mode="selection"`, workspace `"draw"` and freehand `"pen"`) were changed together with menu, command, state and UI tests; their canonical values are `edit`, `canvas` and `brush`. The Pen discriminator `draw_shape=="pen"` is unchanged.

## 6. Detailed work packages

### Phase 1 — Baseline and characterization

- Run `python -m unittest discover -s tests -t .` as the baseline; record the count in `docs/TEST_STATUS.md` (the authority for counts per `docs/GLOSSARY.md#Doc authority`).
- Add characterization tests before renaming:
  - save/load round trips for `src/models/document.py`: `tests/test_all_features.py`, `tests/test_vector_features.py`
  - mode/workspace literals: `tests/test_app_state.py`, `tests/test_typed_controllers.py`, `tests/test_command_registry_dispatch.py`, `tests/test_tool_cycling.py`, `tests/test_submode_cycling.py`
  - user-facing labels and icon tips: `tests/test_icons.py`, `tests/test_panel_domains.py`
  - snapping/closing/joining behaviour: `tests/test_all_features.py`, `tests/test_e2e.py`
  - Noise/displacement style semantics: `tests/test_all_features.py`
- Do not change behaviour in this phase.

### Phase 2 — Documentation first

- Apply D-01–D-06 from `docs/RENAME_BACKLOG.md` §4, "Documentation follow-ups".
- `README.md` becomes the behaviour authority; remove architecture and count claims from it.
- `docs/ARCHITECTURE.md` becomes the structure authority; update mode/workspace vocabulary and stale claims.
- `docs/TEST_STATUS.md` holds the single current test count.
- Mark `docs/SEMANTIC_SPLIT_ANALYSIS.md` and `docs/SEMANTIC_SPLIT_PLAN.md` as historical guides. Do not use their old phase order as the implementation sequence.

### Phase 3 — User-facing labels and tool tips

- Rename visible text only: Edit mode, Brush/Pen, node/end node, Noise, snapping + joining, Bake styles.
- Files: `src/views/icons.py`, `src/views/toolbar.py`, `src/views/menu.py`, `src/views/panel_modes.py`, `src/views/panel_domain_effects.py`, `src/views/panel_domain_selection.py`, `src/views/panel_domain_color.py`, `src/config.py`, `README.md`.
- Keep the effects family label unchanged until B-02 is decided; do not substitute "Wave" as the family.
- Verification: `tests/test_icons.py`, `tests/test_ui_spacing.py`, `tests/test_panel_control_overlaps.py`, full suite.
- Any layout change must use `config.MIN_ELEMENT_SPACING`, per `docs/STYLE_GUIDE.md#Mandatory spacing rule`.

### Phase 4 — Mode and workspace values

- Change `tool_mode="selection"` to `"edit"` (R-01). Leave `selection_submode` alone until B-01/B-11 are decided.
- Change workspace value `"draw"` to `"canvas"` and keep Draw as a Canvas subsection (R-02). Library remains `library` but is no longer the parent of Draw/Edit.
- Files: `src/controllers/commands/tool_commands.py`, `src/controllers/app_state.py`, `src/controllers/commands/context.py`, `src/controllers/menu_clicks.py`, `src/controllers/menu_pre_dispatch.py`, `src/controllers/render/scene_state.py`, `src/views/menu.py`, `src/views/toolbar.py`.
- Verification: command dispatch, tool cycling, submode cycling and scene-rendering tests; full suite.

### Phase 5 — Core data vocabulary

- Rename domain `stroke` **as the geometric object** to `brushpath` across models, state, controllers, docs and tests (R-03), plus `brushmark`→`brushpath` (R-04) and `raw stroke`→`sketch` (R-05).
- Fields: `strokes`, `selected_strokes`, `active_stroke`, `stroke_mode`. The appearance fields keep the word **stroke** (R-14): a brushpath carries a stroke, so `stroke_color` / `stroke_width` are canonical and `brushpath_color` / `brushpath_width` are legacy.
- Do not rename `selected_curve`/`selected_curves`; B-01 is still open.
- Wire every persisted key through the Phase 1 migration harness in the same commits.
- Files include `src/models/strokes.py`, `src/bezier.py`, `src/models/document.py`, `src/controllers/app_state.py`, `src/controllers/commands/context.py`, `src/controllers/app_controller.py`, commit handlers, panel controllers, views and tests.
- Verification: old/new document fixtures, full suite, grep audit with a renderer allowlist.

### Phase 6 — Geometry and interaction verbs

- Rename user-facing and internal anchor names to node/end node (R-08): `is_corner_anchor`→`is_corner_node`, `corner_anchors`→`corner_nodes`, `set_anchor_smooth`→`set_node_smooth`, and docs.
- Rename `merge_connected_strokes` to a joining name (R-10) and `_close_path_if_needed` to a closing name (R-11) after verifying each function against the node-revisit rule.
- Implement the one-undo-step invariant: snapping and joining may be bundled internally, but one draw/drag/Bake styles action produces one undo step.
- Add F-01 snap-without-join and verify F-02 Snapping ON/OFF before relying on the toggle.
- Keep `snap_kind` literal values unchanged until B-09 is decided; wrap them with domain-named helpers if needed to make the distinction testable.
- Implement F-04 angle + length storage for inner controls with old-geometry conversion; this is a design change, not a text rename. Keep `handle_rotate`/`handle_length` Wave parameters separate.
- Verification: `tests/test_all_features.py`, `tests/test_e2e.py`, `tests/test_vector_features.py`, `tests/test_app_state.py`; new tests for node-revisit closure, open node vs closed shape, one undo step, and smooth/corner rule.

### Phase 7 — Effects family and Noise

- Rename the style type `displacement` to `noise` and align defaults/helpers (R-09). Read both old and new style types.
- Unify the implementation to sampled-point offsets (F-07); remove handles-only and anchor-relocation descriptions of Noise from code comments and docs.
- Choose the family label only after B-02; then rename the `wave_*` namespace, panels and module wording.
- Keep Wave as a member, not the umbrella.
- Bake semantics (modifier: brushpath→brushpath replaces brushpath; brushpath style: brushpath→regular replicated object) are recorded as destructive-by-user-choice. F-03 (bake correctness) and the B-13 UI warning are implemented as of 2026-11-30: the baked geometry reproduces the sampled styled outline, and the destructive action is announced in the Bake styles tooltip and under the control (no confirmation dialog, by user choice).
- Verification: style-stack tests, serialization fixtures with both type values, panel tests, full suite.

### Phase 8 — Shape fill semantics

- Requires B-03.
- Separate the bucket-fill operation from the `shape` object in code and docs.
- Define one fill invariant covering colour, gradient and pattern; fix the current mismatch where pattern-only fills render but `stroke_has_fill` reports false.
- Do not introduce new field names until the fill kinds are decided.
- Verification: fill/pattern/gradient tests and geometry fidelity tests.

### Phase 9 — Workspace reuse

- Requires B-07 for group/symbol/shape state/artboard and "create a new library".
- Implement the Canvas/Library split from R-02 fully: Canvas renders the document; Library renders the shape store.
- Implement F-06: Library import from another file and empty-library routing to Canvas. Interpret "new library" only after B-07.
- Do not map group/symbol/shape state/artboard onto Library storage without a decision.
- Verification: menu/file command tests, scene-state tests, save/load meta tests.

### Phase 10 — Cleanup and sign-off

- Retain temporary aliases, shadow writes and old-key reads while compatibility is required; remove them only in a later release window after old/new round-trip tests are green.
- Add a vocabulary guard test: forbidden domain terms may appear only in an explicit allowlist (Cairo renderer calls, historical docs, quoted interview history, migration code for old keys).
- Refresh `docs/GLOSSARY.md`, `docs/RENAME_BACKLOG.md` and `docs/TEST_STATUS.md`.
- Full suite and lint gates pass (Ruff unavailable in this environment). Domain-expert sign-off remains pending; on 2026-11-30 the user chose to keep all deferred gates (B-01–B-13, B-13 edge cases) deferred with no owners/dates (Phase 10 doc closure).

## 7. Testing and quality gates

Run these at every phase; record counts only in `docs/TEST_STATUS.md`:

- `python -m unittest discover -s tests -t .`
- Ruff checks from `pyproject.toml`
- `tests/test_ui_spacing.py` and `tests/test_panel_control_overlaps.py` for any UI change
- `tests/test_icons.py` when button tips or icons change
- `tools/complexity_score.py` and `tools/duplicate_functions.py` / `tests/test_duplicate_functions.py` for structural changes

New tests required by this plan:

1. v2/v3 document round trips, including nested `meta.symbols[*].strokes` and `_SET_FIELDS` equivalents.
2. `type="displacement"` and `type="noise"` style compatibility.
3. One undo step for drawing/dragging and Bake styles.
4. `closed` by node revisit vs endpoint proximity.
5. joining leaves a node open; closing ends further joining.
6. snapping moves the sketch node; snap-without-join does not connect.
7. smooth inner controls vs corner provenance; angle + length conversion.

Final verification was recorded in `docs/TEST_STATUS.md`. The full suite, UI spacing/overlap, icon, vocabulary-guard, migration/Noise/snap/undo and duplicate-function tests pass. Ruff cannot be run because it is not installed in this environment; `tools/complexity_score.py` and `tools/duplicate_functions.py --all` completed successfully as structural diagnostics.

## 8. Risks and mitigations

| Risk | Mitigation |
|---|---|
| Mass rename breaks old documents | Dual-read/shadow-write migration plus old/new fixtures before key renames |
| `stroke` leaks back from Cairo naming | Renderer-only allowlist and vocabulary guard test |
| Behaviour changes accidentally during rename | Rename-only phases; feature work isolated in Phases 6/7/9 |
| UI layout breaks when labels change | Spacing/overlap tests and `config.MIN_ELEMENT_SPACING` |
| Blocked terms get guessed | Decision gates with owners/dates; no code for blocked names |
| Large unreviewable PRs | One PR per phase, each with its own test gate |
| Test counts drift across docs | `docs/TEST_STATUS.md` is the only count authority |

## 9. Remaining domain actions

1. Assign owners and review dates for B-01–B-13. No domain meaning was guessed in their absence.
2. Prioritise the gates that unlock deferred code: B-03 (Phase 8) and B-07/F-06 (Phase 9); B-01, B-02, B-05, B-09 and B-13 remain open for later cleanup.
3. Obtain domain-expert sign-off for `docs/GLOSSARY.md`, `docs/RENAME_BACKLOG.md` and this implementation record.

## 10. Definition of done — final status

- All canonical glossary terms for decided concepts are used in domain code, UI text and the authoritative docs. Open concepts retain their existing names and are not guessed.
- Retired aliases are gone from domain code and authoritative docs except the explicit renderer/SVG, historical-doc, quoted-history and migration allowlists; compatibility shims and shadow keys remain for persistence support.
- **Brushpath and stroke are distinct (2026-11-30):** the geometry is always a **brushpath**; the colour + thickness it carries are its **stroke** (`stroke_color`, `stroke_width`). `stroke` is never used for the geometry, and `brushpath_color`/`brushpath_width` survive only as legacy persisted keys.
- **The on-curve dot is a node (2026-11-30):** the `anchor` → **node** sweep is complete in domain code, UI text and tests. Only the non-domain identifiers `shape_menu_anchor`, `bbox_handle_anchor_local` and the legacy persisted key `corner_anchors` keep the word, and the joining action no longer uses "merge".
- Every blocked item B-01–B-13 is formally deferred in §4 and `docs/RENAME_BACKLOG.md`; owners and review dates are still TBD because none were supplied.
- Old and new documents round-trip correctly, including legacy keys, nested symbol definitions, polar inner controls and both style type values.
- One user action produces one undo step for drawing, dragging and Bake styles.
- **Bake styles is correct and warns before it destroys (2026-11-30):** the baked geometry reproduces the styled outline that was on screen (the fit no longer inherits the tracing point limit), the polar inner controls, component segments and per-node widths stay in sync, and the destructive action is announced in the tooltip and under the control — no confirmation dialog, by user choice. Covered by `tests/test_bake_styles.py`.
- Full suite, UI spacing/overlap, icon and vocabulary-guard checks pass. Ruff is unavailable in this environment and is recorded as such in `docs/TEST_STATUS.md`.
- Code and documentation work is complete; final domain-expert sign-off remains pending the deferred decisions.
