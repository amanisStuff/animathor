# Rename & follow-up backlog

> Derived from `docs/UBIQUITOUS_LANGUAGE_INTERVIEW.md` and `docs/GLOSSARY.md` (2026-11-29).
> **Implementation status (2026-11-29, updated 2026-12-01):** all ready renames and decided design items are applied; B-01 was decided and implemented on 2026-12-01 (R-15/R-16); Library gates D-1/D-2/D-4 were answered on 2026-12-01 (`untitled-N` default entry names; local Library = Canvas shapes; artboards are not the Library); D-3 and the remaining blocked items stay deferred; code and documentation work is complete pending domain-expert sign-off.
> Historical note: no source code was changed during the interview itself. Rule: user-facing paper-drawing vocabulary wins; code/math labels do not override it.
> Execution record: `docs/UBIQUITOUS_LANGUAGE_IMPLEMENTATION_PLAN.md`; test authority: `docs/TEST_STATUS.md`.

## Status legend

- **Applied** — domain decision is settled and implemented.
- **Deferred** — a domain decision is still open; no name was guessed and affected names/literals remain unchanged.
- **Partial** — the decided part is implemented; the rest remains tied to a blocked gate.
- **Not applicable** — conditional work whose precondition was not chosen.
- **Complete** — documentation or verification work is finished.
- **Pending sign-off** — complete, but awaiting the domain expert's decision or approval.

---

## 1. Ready renames

| ID | From | To | Scope / evidence | Notes | Status |
|---|---|---|---|---|---|
| R-01 | `tool_mode="selection"`, "Selection mode" | `tool_mode="edit"`, **Edit mode** | `tool_commands.py:14`, `app_state.py`, `README.md:36,51`, `SHORTCUTS_STATUS.md:30` | Rename the mode value and user-facing name only. Do **not** rename `selection_submode` until the submode naming is settled. | Applied |
| R-02 | workspace value `"draw"` | workspace value `"canvas"` | `tool_commands.py:9–14`, `app_state.py:58,277`, `scene_state.py:24–45`, `views/menu.py` | **Draw** remains a Canvas subsection, not a workspace. Library remains `library`; it stops being a peer of Draw in this sense. Render document in Canvas and the shape store in Library. | Applied |
| R-03 | domain `stroke` **as the geometric object** | **brushpath** | `strokes.py`, selection/state fields, docs, tests | Includes `strokes` → `brushpaths`, `selected_strokes` → `selected_brushpaths`, `active_stroke` → `active_brushpath`, `stroke_mode` → `brushpath_mode`. The appearance fields were renamed in R-03 first and corrected back in R-14 (2026-11-30): `stroke_color` / `stroke_width` name the **stroke** a brushpath carries. | Applied; persistence aliases retained |
| R-04 | `brushmark` | **brushpath** | Q7/Q9 notes; `bezier.py`, docs | `brushmark` was the interim Q7 choice and is superseded. | Applied |
| R-05 | `raw stroke` | **sketch** | `bezier.py:291`, comments/docs | Keep the raw tracked movement distinct from the traced brushpath. | Applied |
| R-06 | "stroke mode" / `stroke_mode` | **brushpath mode** / `brushpath_mode` | Q7 follow-up, style panels, docs | Use **transform mode** for whole-shape styling. `color_target` is retired as a domain concept. | Applied |
| R-07 | Freehand / default `draw_tool="pen"` for freehand | **Brush** | `config.py:380,394`, `README.md:38–39`, `panel_modes.py:102–134`, `tool_commands.py:25–27` | **Pen** stays the precise point/inner-control tool; keep Bezier gating on Pen (`bezier_session.py:14–17`). | Applied |
| R-08 | `anchor` for the user-facing on-curve dot | **node** / **end node** | `README.md:48,53–54`, `interaction.py`, `strokes.py` | Include `is_corner_anchor` → `is_corner_node` and `corner_anchors` → `corner_nodes`. `anchor` no longer names the dot; corner is join provenance. | Applied; sweep completed 2026-11-30 |
| R-09 | `displacement` style name | **Noise** | `waves.py:31,42,58–62`, `waves_extra.py:638–639,844–862`, panel domains | Use `type="noise"`, `default_noise_params`, etc. Authoritative behaviour is sampled point offsets; remove handles-only/anchor-relocation descriptions of this style. | Applied; legacy reads retained |
| R-10 | `merge_connected_strokes` | join-brushpath naming, e.g. `join_brushpaths` | `strokes.py:846` | Verb **joining** is decided; verify the function's exact scope before applying the new name. `merge` must not be reused for this action. | Applied |
| R-11 | `_close_path_if_needed` | closing-brushpath/shape naming, e.g. `close_shape_if_needed` | `strokes.py:809–831` | Verb **closing** is decided. Verify against the node-revisit rule before applying. | Applied |
| R-12 | README "Snap & merge" | **snapping + joining** | `README.md#How it works` | Also restate closed-shape endpoint wording as **closing** ending further joining. | Applied |
| R-13 | user-facing `Apply` | **Bake styles** | `panel_domain_effects.py:256`, `icons.py:64` | There is no Apply button; do not introduce `apply` as user-facing language. | Applied |
| R-14 | `brushpath_color` / `brushpath_width` | **`stroke_color` / `stroke_width`** | Domain correction 2026-11-30: *"brush path and stroke are not interchangable, a brushpath can have a stroke (ie a color and thickness)"*. The colour + thickness belong to the **stroke**, not to the brushpath. Also renames the colour tab "Brushpath" → **"Stroke"**, the width field "Brushpath width" → **"Stroke width"**, the colour-tab runtime value `"brushpath"` → `"stroke"`, and the swatch/field identities. Legacy persisted keys `brushpath_color` / `brushpath_width` stay readable. | Applied; legacy persisted keys retained |
| R-15 | internal `curve` vocabulary (`selection_submode="curve"`, `selected_curve(s)`, `curve_*` helpers, `curve_mode.py`) | **brushpath**-flavoured internal names (submode value `"brushpath"`, `selected_brushpath(s)`, `brushpath_*`, `brushpath_mode.py`) | B-01 decision (2026-12-01): a run of curve **is** a brushpath; `curve` is retired from the domain and the UI. Behaviour-neutral internal rename; the submode label becomes **Brushpath** (brushpath mode). | Applied 2026-12-01 |
| R-16 | storage record names (`document.brushpaths`, the `"components"` key) | **shape** records holding **brushpath** runs (`document.shapes`, `"brushpaths"`) | B-01 decision (2026-12-01): the app record is the **shape**; its runs are **brushpaths**. Renaming the persisted keys changes the saved file format and the ownership of stroke/fill, so it needs a release window (legacy reads + shadow writes). | Deferred — separate refactor, not part of the vocabulary pass |

### Ready rename verification notes

- `stroke` is a canonical domain noun for the colour + thickness a brushpath carries (2026-11-30 correction). The renderer and SVG use the same word with the same meaning, so they are no longer a terminology exception.
- `stroke` as a name for the *geometric object* stays retired (`strokes`, `selected_strokes`, `active_stroke`, `stroke_mode`, "raw stroke").
- `brushpath` is the base unit; `shape` may be one or many connected brushpaths.
- `node` is the draggable on-curve dot; `end node` is cut-created; `corner` records a join, not a sharp angle.
- Renaming `selected_curve` / `selected_curves` is **not** in R-03; see B-01.
- Persistence migration and the vocabulary guard are covered by `tests/test_document_migration.py`, `tests/test_noise_migration.py` and `tests/test_vocabulary_guard.py`.

---

## 2. Style/modifier model (decided 2026-11-29)

Recorded per user decision (see `docs/GLOSSARY.md`):

- **Brushpath modifiers**: ordered list applied in order; input and output are both **brushpaths** (Blender-like). **Bake styles** (destructive, user decides) replaces brushpath data with the applied result.
- **Brushpath style**: expects a **brushpath** and produces a **shape that replicates it** (regular object). **Not stackable**: at most **one brushpath style segment** per component (no list/stack). **Bake styles** (destructive, user decides) produces that replicated shape as a regular object (source/style handling follows the chosen flow).
- **Thickness** is a **brushpath style** (now). No other reclassifications now (Wave/Noise/Repeat unchanged unless later decided).
- **Bake** is destructive by user choice (confirmation/flow details remain open where not specified).

## 3. Blocked renames — formally deferred

All B-01–B-13 below were formally deferred on 2026-11-29 (except the style/modifier model note above). No term was inferred from code conventions, and affected literals/labels remain unchanged.

| ID | Blocked area | Why blocked | Affected names | Status |
|---|---|---|---|---|
| B-01 | `curve` / `component` / selectable sub-piece | Was used for a cubic piece, a whole brushpath and a selectable sub-piece. | `selected_curve`, `selected_curves`, "Curve mode", "Split curve", component fields | **Decided 2026-12-01:** `curve` is retired from the domain and the UI; a run of curve **is** a **brushpath**; a cut splits a brushpath into two separate brushpaths (they form one **shape**); the storage record is the shape. Implemented as R-15 (internal names) and R-16 (storage refactor, deferred). |
| B-02 | Effects family label | "stroke styles / effects" was said before the 2026-11-30 brushpath/stroke correction. With **stroke** a live domain term again, the label needs re-confirmation; "Brushpath styles", "Effects" and others remain candidates. | `wave_*` namespace in `app_state.py:127–133` and effect panels; module/UI labels | Deferred; owner TBD; review TBD |
| B-03 | Fill kinds and "has a fill" | Decided (2026-11-29): shape may have solid/gradient/pattern fills; “has a fill” = any visible fill present (not none/invisible/transparent). | `fill_color`, `fill_gradient`, `fill_pattern`, `stroke_has_fill`, shape fill invariant | Decided (actionable for Phase 8). |
| B-04 | Cut / razor / split terminology | The inserted point is an **end node**, but the action name is open. | "Split curve", cutter function names, docs | Deferred; owner TBD; review TBD |
| B-05 | Gap semantics | Total opening vs per-side trim and the multi-gap rule were not answered. | `cut_gap / 2.0` in `cutter_commit.py:29`, gap wording | Deferred; owner TBD; review TBD |
| B-06 | `sketch` artifact vs **Brush** tool | Q3 named the tool Brush but did not confirm renaming the Q1 artifact. | glossary entry for `sketch`, sketch-related fields/comments | Deferred; owner TBD; review TBD |
| B-07 | `group` / `symbol` / `shape state` / `artboard` and "create a new library" | Partially decided (2026-11-29, updated 2026-11-30; D-4 supersession 2026-12-01): group/symbol not used; shape state developer/internal (not domain); artboard = shape library was the earlier temporary wording, now superseded — they are distinct; “create new library” = go to Canvas to create shapes, save to opened file (else discarded). Library workspace is view-only for shape states; “Import Library…” merges into current library. D-1 (2026-12-01): the user-facing default name for an entry is `untitled-N` until the user names it. D-2 (2026-12-01): the local Library contains the shapes found in the Canvas document. D-4 (2026-12-01): an artboard is a Canvas region, not the Library. D-3 remains deferred. | `organization.py`, `view_commands.py`, `scene_state.py`, library commands | Partially decided (F-06/import/view-only clarified; D-1/D-2/D-4 answered). |
| B-08 | `merge` future meaning | Explicitly not joining; no replacement meaning supplied. | Any rename that would reuse `merge` | Deferred; owner TBD; review TBD |
| B-09 | `snap_kind` values `connect` / `assist` | `connect` is retired as ambiguous, but the exact mapping to **joining** / **snapping** is undecided. | `interaction.py:96–108`, snap/join implementation | Deferred; owner TBD; review TBD; both literal values unchanged |
| B-10 | `sketch node` term | Used in Q10 for the node being placed; open whether it is a distinct glossary term. | Snap/join wording and glossary status | Deferred; owner TBD; review TBD |
| B-11 | Internal topology junction | Q9 settled the user-facing **node**, but the internal graph vertex term is open. | Internal graph function/field names | Deferred; owner TBD; review TBD |
| B-12 | `finish` / `commit` / `bake` internal verbs | The one-user-action/one-undo-step rule is decided, but exact internal names are not. | lifecycle helpers, undo-boundary naming | Deferred; owner TBD; review TBD |
| B-13 | Bake reversibility/destructiveness | Partially addressed by style/modifier model (destructive by user choice; modifier bake replaces brushpath, brushpath-style bake produces regular replicated object). UI: no confirmation dialog; show warning on hover or under Bake. Remaining edge cases only. | Bake fix/docs for remaining details | Addressed (2026-11-30): destructive by user choice, no confirm dialog, warning in the Bake styles tooltip and under the control; the bake itself is fixed under F-03. |

---

## 4. Design and feature follow-ups

| ID | Type | Item | Source | Status |
|---|---|---|---|---|
| F-01 | Feature | Add a **snap-without-join** option so snapping and joining are visibly distinct. | Q10 | Applied as `join_on_snap` with the **Joining on snap** toggle; `snap_kind` literals unchanged under B-09. |
| F-02 | Fix check | Verify the Snapping ON/OFF control before relying on joining-on-snapping; `BUG_REPORT.md#RESP-01` says it was unresponsive. | Q11 | Applied; typed-sync fields and snap/join tests added. |
| F-03 | Non-blocking bug | Bake styles does not work correctly; file separately, do not treat as an interview blocker. | Q11 | Fixed (2026-11-30): the baked geometry now reproduces the styled outline that was on screen (the fit no longer inherits the tracing point limit), the polar inner controls and per-node widths stay in sync, and the style is removed so the result is permanent geometry. One undo step per bake was already in place. Covered by `tests/test_bake_styles.py`. |
| F-04 | Design/storage | Store inner controls as **angle + length** relative to the owning point instead of absolute `c1`/`c2` points. Convert with `x = origin.x + length × cos(angle)`, `y = origin.y + length × sin(angle)`; smooth joins keep equal lengths and opposite angles. | Q9 | Applied: canonical `inner_controls` records, lazy `segs_of()` sync, old-geometry conversion and save/load precedence tests. Absolute `segs` retained as a compatibility view. |
| F-05 | UI follow-up | If angle/length are exposed as numeric fields, follow `docs/STYLE_GUIDE.md#Draggable numeric fields` (`DragField` / `draw_drag_field()`). | Q9 | Not applicable: no numeric fields were exposed. |
| F-06 | Feature | Library import from another library file; if empty, direct the user to the **Canvas workspace** to create a new library (meaning clarified in B-07). | Q8 | Partially implemented (2026-11-29): empty library routes to Canvas; “Import Library…” imports `shape_states` from another file. |
| F-07 | Implementation | Unify Noise to the sampled-point-offset behaviour; replace competing handles-only and anchor-relocation descriptions/implementations. | Q4 | Applied: sampled offsets are authoritative and legacy `displacement` reads still work. |

---

## 5. Documentation follow-ups (approved split)

| ID | Doc | Correction | Status |
|---|---|---|---|
| D-01 | `README.md` | Behaviour authority. Replace Selection/Freehand/stroke/anchor/Split-curve and "Snap & merge" wording with the canonical terms. Keep user-facing behaviour here, not architecture or test counts. | Complete |
| D-02 | `docs/SHORTCUTS_STATUS.md` | Reconcile "Selection tool", feature-status claims and style-target wording with the glossary; move live behaviour into `README.md` if this file remains a status note. | Complete |
| D-03 | `docs/ARCHITECTURE.md` | Structure authority. Update workspace/mode vocabulary and outdated claims about removed ctx bridges / View importing Controller. | Complete |
| D-04 | `docs/TEST_STATUS.md` | Create as the single authority for current test counts; supersede the 282 / 322 / 363 counts in historical docs. | Complete |
| D-05 | `docs/SEMANTIC_SPLIT_ANALYSIS.md`, `docs/SEMANTIC_SPLIT_PLAN.md` | Mark as historical development guides; stop treating them as current behaviour, architecture or test truth. | Complete |
| D-06 | `BUG_REPORT.md` | Keep as historical bug record; mark stale test count and cross-link the non-blocking bake and snapping-toggle issues. | Complete |
| D-07 | `docs/GLOSSARY.md`, this file | Sign off canonical terms and blocked items; add owners/dates when the domain expert names them. | Pending sign-off; deferrals recorded |

## 6. Open owners and Phase 10 doc closure

- **2026-11-30 (user choice):** B-01–B-13 and B-13 remaining edge cases remain **deferred** (no owners/dates). No domain meanings were guessed.
- **2026-12-01:** B-01 was answered by the domain expert and is now **decided** (see §3 and R-15/R-16). B-02, B-04–B-12 remain **deferred** (no owners/dates); no domain meanings were guessed.
- Phase 10 doc closure steps completed: glossary/backlog/plan/test status refreshed to reflect decisions and confirmations; temporary aliases/shadow writes/old-key reads retained where required by compatibility.
- Domain-expert sign-off is still pending if/when desired; this record reflects the current agreed state (everything deferred by user choice).
