# Ubiquitous Language Interview — setup & guide

> Interview setup plus a live decision log. Questions are in §2; recorded answers are in §4.
> Evidence was gathered from the working tree on 2026-11-29; paths are relative to the repo root.
> Goal of the session: agree on one meaning per domain term, then use that glossary to drive renames and doc fixes.

## 0. Copy/paste meeting invite

**Title:** Ubiquitous language interview — animathor domain terms
**Duration:** 60 minutes (30-minute version: questions Q1–Q6 only)
**Attendees:** domain expert (product/owner), one maintainer who knows the drawing engine, one scribe
**Pre-read (15 min):** `README.md`, `docs/ARCHITECTURE.md`, this document's §1 (evidence pack)
**Desired outcome:** a signed-off glossary seed (§4) with an owner for every open item; no code changes in the meeting.

**Agenda**

| Min | Item |
|---:|---|
| 0–5 | Framing: we are defining meanings, not designing classes. "I don't know" is a valid answer and becomes an open item. |
| 5–35 | P0 questions Q1–Q7 (core drawing/appearance/selection vocabulary) |
| 35–50 | P1 questions Q8–Q12 (reuse, geometry verbs, lifecycle, docs authority) |
| 50–60 | Read decisions back, assign owners, schedule the rename/doc follow-up |

**How to run it:** ask the domain-language question first ("What do you call the thing you click?"), *then* show the code evidence. Force a single canonical noun per concept; write down retired synonyms explicitly. Do not resolve a term by majority vote — the domain expert's answer wins, and technical objections become follow-up tasks.

---

## 1. Where the ambiguity manifests (evidence pack)

Priority: **P0** = blocks a usable glossary; **P1** = blocks bounded-context boundaries; **P2** = cleanup after the domain decisions.

| ID | Term / area | Competing meanings in this repo | Priority |
|---|---|---|---|
| A1 | `stroke` / `curve` / `component` / `segment` / `path` | One drawn object vs. one cubic segment vs. a selectable sub-piece vs. a synthetic whole-stroke fallback vs. a razor swipe path | P0 |
| A2 | mode: "Edit" / "Selection" / "Draw" | README's "Edit mode" = code's `tool_mode == "selection"`; `workspace == "draw"` is an unrelated Draw/Library switch | P0 |
| A3 | `Pen` | Default draw tool (`draw_tool="pen"`), a bottom-bar shape (`draw_shape="pen"`), and the Bezier pen (both conditions at once) | P0 |
| A4 | `wave` / `displacement` / `repeat` / `thickness` | `wave` = whole distortion family *and* one member; `displacement` = anchor-offset effect in one path, handles-only in another, sampled-points offset in a third | P0 |
| A5 | `fill` | Geometric bucket-fill *operation*; stroke *appearance attribute* (color/gradient/pattern); "has fill" ignores pattern-only fills | P0 |
| A6 | `split` / `cut` / `razor` / `gap` / `node` | Split = insert an anchor and start a component (still one stroke); split = detach pieces; `gap` = total visible gap to users, per-side trim in the model | P0 |
| A7 | `target` | `color_target` is a UI tab, `comp_style_target`/`point_style_target` are style-write destinations; two panel domains guard the same click differently | P0 |
| A8 | `group` / `symbol` / `shape state` / `artboard` / `workspace` / `library` | Four unrelated containment/context mechanisms plus a UI workspace, none with a shared hierarchy | P1 |
| A9 | `point` / `node` / `anchor` / `handle` / `corner` | Bézier vertex vs. topology-graph vertex; "corner" = join provenance in one module, sharp turn angle in another | P1 |
| A10 | `merge` / `close` / `join` / `snap` | Fuse top-level strokes, fuse components, close endpoints, snap to grid/guides/endpoints — all called some form of "join" | P1 |
| A11 | `commit` / `apply` / `bake` / `finish` / `close` / `undo point` | Gesture end vs. document mutation vs. undo boundary vs. destructive materialization vs. deleting a Bezier anchor | P1 |
| A12 | Which document is authoritative? | Docs declare features absent/removed that exist, and three different test counts; architecture claims and live code disagree | P1 |
| A13 | `handled`, `Eyedropper`, `Undo`, `Clear` | One "handled" result has three return conventions; a "tool" that is a one-shot flag; undo means two different operations | P2 |

### A1 — Geometry hierarchy

- `README.md:48`: "two separate curves (components of the same stroke)".
- `src/models/interaction.py:358–361`: "With no gap the stroke stays one connected path: the crossing simply becomes a new anchor".
- `src/models/interaction.py:364–370`: `_insert_cut_nodes` — "Split a stroke at every cut into separately selectable curve components … The stroke itself stays one object".
- `src/controllers/selection/curve_mode.py:12`: "Curve mode: select/edit curves (components) only".
- `src/controllers/app_state.py:49–50`: separate `selected_curve` and `selected_curves` fields, both in `SelectionState`.
- `src/models/strokes.py:170–176`: components hold their own seg copies, which must be re-synced from `stroke["segs"]`; so the same geometry has two representations.
- `src/models/interaction.py:715`: `cut_strokes_with_path(strokes, path, ...)` — "path" here is a razor swipe, not the stroke path.

### A2 — Mode names

- `README.md:36`: "tools to switch between **Draw** and **Edit** modes"; `README.md:51`: "### Edit mode".
- `docs/SHORTCUTS_STATUS.md:30`: "`V` switches to **Selection** tool".
- `src/controllers/commands/tool_commands.py:14`: `ctx.tool_mode = "selection"`; `:26`: `ctx.tool_mode = "draw"; ctx.draw_tool = "pen"`.
- `src/controllers/commands/tool_commands.py:9–11`: `workspace` toggles between `"draw"` and `"library"` — the same literal `"draw"` means something else.
- `src/controllers/app_state.py:58,277`: `ToolState.tool_mode = "draw"` and `workspace: str = "draw"` live in different state groups.

### A3 — Three kinds of "Pen"

- `src/config.py:380`: `("pen", "Pen")` in `DRAW_SHAPES`; `:394`: `("text", "Text")` in `BOTTOM_TOOLS`.
- `src/controllers/commands/tool_commands.py:25–26`: `TOOL_PEN` sets only `draw_tool = "pen"`.
- `src/controllers/drag/bezier_session.py:14–17`: Bezier pen requires `draw_tool == "pen"` **and** `draw_shape == "pen"`.
- `README.md:39`: panel "Pen / Eraser / Fill / Split curve" grid — no distinction between tool and shape.

### A4 — Distortion family

- `src/models/waves.py:31`: `DISTORTION_STYLE_TYPES = {"wave", "displacement", "repeat", "thickness"}` — `wave` is both the set and a member at `:42`.
- `src/models/waves.py:58–62`: `default_displacement_params` promises anchor offsets plus handle rotation/length.
- `src/models/waves_extra.py:638–639`: "Displacement affects handles, not anchor positions" / `new_anchor = base_pt`.
- `src/models/waves_extra.py:844,862`: `_apply_displacement_style` offsets sampled points (`pt[0] + dx * edge_w`).
- `src/models/strokes.py:928`: `_stroke_has_wave` is used as a proxy for "has any distortion style".
- UI/state inherits the ambiguity: `UiCacheState.wave_*` fields (`src/controllers/app_state.py:127–133`) are reused for all four styles, and `repeat_pick_target` drives thickness picks too (`src/controllers/selection/curve_mode.py:27–29`).

### A5 — Fill

- `src/models/fill.py:1–7`: "geometric bucket fill that creates a vector shape for an enclosed region" — an operation.
- `src/models/geometry.py:299–302`: `stroke_has_fill` checks `fill_color` or `fill_gradient` only.
- `src/models/pattern.py:40–44,81`: `fill_pattern` is a third representation, set by `set_pattern_fill`.
- `src/views/canvas_extra3.py:295`: render precedence is `pattern > gradient > color`.
- Result: a pattern-only stroke can render as filled while `stroke_has_fill(stroke)` says `False`.

### A6 — Cut and gap

- `src/controllers/app_controller.py:118`: `cut_gap = 0  # … (canvas px, total)`; README:48 says "0–20 px".
- `src/controllers/commit/cutter_commit.py:29`: `gap=drag.cut_gap / 2.0` — the model gets a per-side trim.
- `src/models/interaction.py:358–361`: with gap 0 the stroke stays connected; with a gap "the pieces are separate".
- `src/models/interaction.py`: `_insert_cut_nodes` (`:364`) vs. `_split_stroke_at_cuts` (`:546`) vs. `cut_strokes_with_path` (`:715`) — three functions with three meanings of "split".

### A7 — Target

- `src/controllers/app_state.py:150`: `color_target: str = "stroke"` (a tab selection).
- `src/controllers/panel/color_target.py:11–13`: allows transform submode **or** curve submode with a selected curve.
- `src/controllers/panel/gradient_panel.py:21–31`: requires `selection_submode == "transform"`, then checks for `== "curve"` at `:24` — unreachable.
- `docs/SHORTCUTS_STATUS.md:36`: eyedropper applies style to "the selected curve/component when in Curve submode" — a third target scope.

### A8 — Reuse and containment

- `src/controllers/app_state.py:30–33`: `shape_states`, `artboards`, `active_artboard`, `symbols` all in `DocumentState`; `:277`: `workspace`.
- `src/controllers/render/scene_state.py:24–45`: `workspace == "library"` renders `shape_states`, not `symbols`.
- `src/controllers/commands/view_commands.py:97–118`: symbols have masters/instances; `src/models/organization.py:63–68`: groups are explicitly "purely a selection/editing convenience".
- No doc defines Library, symbol, shape state, or artboard; `README.md:35` mentions only a "File" menu.

### A9 — Vertices

- `src/models/interaction.py:759`: `hit_test_point` tests `p0/c1/c2/p3` slots.
- `src/models/strokes.py:22–24,488`: `corner_anchors` records where strokes were joined.
- `src/models/boolean.py:341`: `_sharp_corner_indices` defines a corner by turn angle ≥ 25°.
- `src/models/fill.py:3–7`: planar-graph "vertices at the crossing points" are also called nodes elsewhere.

### A10–A12 (compact)

- `src/models/strokes.py:809` `_close_path_if_needed`, `:846` `merge_connected_strokes`, `:938` `join_components_in_stroke`; `src/models/interaction.py:96–108` `snap_kind` returns `"connect"` or `"assist"`.
- `docs/SHORTCUTS_STATUS.md:23,35,54–55` say grouping, Text, rulers and guides are not implemented; `src/controllers/commands/edit_commands.py:38,46`, `tool_commands.py:45` and `src/controllers/input/shortcut_keys.py:75–82` implement them.
- `docs/ARCHITECTURE.md:41–42` and `docs/SEMANTIC_SPLIT_PLAN.md:69–71` say ctx bags/bridges were removed; `src/controllers/event_loop.py:53` and `src/controllers/app_frame_controller.py:19` still use them.
- Test counts: `docs/SEMANTIC_SPLIT_ANALYSIS.md:517` (282), `docs/SEMANTIC_SPLIT_PLAN.md:117` (322), `BUG_REPORT.md:776` (363).
- `docs/ARCHITECTURE.md:33–36` says View never imports Controller; `src/views/panel_domain_color.py:10` imports `controllers.coordinates.clamp`.

---

## 2. Interview script

Record answers in the §4 template. For every question: **Ask → Show → Choose → Record**.

### Q1. "When I point at a drawn object and pick part of it, what is that part called?" (A1) — 8 min

- **Ask:** Is the thing you select in Curve mode a *curve*, a *component*, or a piece of a *stroke*? If I cut a curve with no gap, do I now have one object or two? What does "path" mean to you?
- **Show:** README:48 against `interaction.py:358–370`; `curve_mode.py:12`.
- **Choose:** (a) Stroke is the only document object; component/curve are views of its segments. (b) Components are first-class objects. (c) Something else.
- **Record:** canonical noun for each level; alias list to retire; which `selected_*` field means "active" vs "all selected".
- **Follow-up:** Should `seg_idx` survive as a legacy alias? Who owns component seg sync (`strokes.py:170`)?

### Q2. "What mode am I in when I'm editing points?" (A2) — 4 min

- **Ask:** Is "Edit mode" a user-facing concept or just shorthand for Selection? Is switching to Library a mode change or a different workspace?
- **Show:** README:36,51; SHORTCUTS_STATUS.md:30; `tool_commands.py:9–14`.
- **Choose:** (a) One mode axis with a public name; (b) mode + workspace are genuinely separate axes (recommended to state explicitly).
- **Record:** public names and the exact string values allowed in `tool_mode` and `workspace`.

### Q3. "Which Pen did I just click?" (A3) — 3 min

- **Ask:** Freehand pen, Bezier pen, and default drawing tool — are these one tool with settings or different tools?
- **Show:** `config.py:380`; `tool_commands.py:25–26`; `bezier_session.py:14–17`.
- **Record:** canonical tool name, canonical shape name, and the rule for when Bezier semantics apply.

### Q4. "Is a wave a thing, or a family of things?" (A4) — 6 min

- **Ask:** Are Wave, Displacement, Repeat and Thickness four effects in one family? What does "Displacement" do to a curve — move its points, rotate its handles, or reshape the sampled outline? Does the effect change the stored curve?
- **Show:** `waves.py:31,42,58–62`; `waves_extra.py:638–639,844,862`; `waves_extra.py:998` (`sample_distorted_component`) and `:1149` (`bake_component_distortion`).
- **Choose:** family name; member names; whether "displacement" has one authoritative algorithm.
- **Record:** family term, member terms, base vs. display vs. baked geometry vocabulary.

### Q5. "When is a shape 'filled'?" (A5) — 5 min

- **Ask:** Is the bucket fill a separate object or an appearance of the stroke? Do solid color, gradient and pattern fill mean the same kind of thing? What should "has a fill" include?
- **Show:** `fill.py:1–7`; `geometry.py:299–302`; `canvas_extra3.py:295`.
- **Record:** fill invariant (which fields may coexist and in what precedence), and separate names for the fill *operation* and fill *appearance*.

### Q6. "What does a razor cut actually do?" (A6) — 6 min

- **Ask:** After a zero-gap cut, can I still treat the result as one stroke? What exactly does the Gap number mean — the total opening, or the trim on each side? Is the crossing point an anchor, a node, or both?
- **Show:** `interaction.py:358–370`; `app_controller.py:118`; `cutter_commit.py:29`.
- **Record:** one definition of split/cut conditioned on gap; unit and scope of Gap; name of the crossing vertex.

### Q7. "When I click a color, what am I coloring?" (A7) — 5 min

- **Ask:** In Curve and Nodes submode, does the color apply to the stroke, the selected component, or the selected point? Is "Fill tab" a target or a UI location?
- **Show:** `app_state.py:150`; `color_target.py:11–13`; `gradient_panel.py:21–31`.
- **Record:** one name for the style-write destination; decide whether the gradient panel's Curve branch is a bug or an intentional gap.

### Q8. "What is the difference between a group, a symbol, a shape state and an artboard?" (A8) — 4 min

- **Ask:** Is Library a document view, an asset store, or both? Which of these objects can be reused, nested, exported, or instanced?
- **Show:** `app_state.py:30–33,277`; `scene_state.py:24–45`; `view_commands.py:97–118`; `organization.py:63–68`.
- **Record:** definitions and a containment diagram; which belong to one bounded context and which do not.

### Q9. "What is the vertex I drag called?" (A9) — 3 min

- **Ask:** Anchor, node, point — one thing or several? Is a "corner" a corner because it was joined, or because it looks sharp?
- **Show:** `interaction.py:759`; `strokes.py:488`; `boolean.py:341`.
- **Record:** separate terms for Bézier vertex, graph vertex, handle, and corner; rule for join-history vs geometric sharpness.

### Q10. "Which verb did I just perform?" (A10) — 3 min

- **Ask:** Do you distinguish fuse two strokes, fuse two parts of one stroke, close a path, and snap to an endpoint/grid? Which word belongs to each?
- **Show:** `strokes.py:809,846,938`; `interaction.py:96–108`.
- **Record:** verb table with retired synonyms.

### Q11. "What does finishing an action mean?" (A11) — 3 min

- **Ask:** Which of commit, apply, bake, finish, close and undo-point create an undo step? Is baking reversible?
- **Show:** `src/controllers/mouse_button_up.py:22–42`; `src/controllers/commit/bezier_pen_commit.py:8–19`; `src/controllers/panel/effects_wave_apply.py`; `waves_extra.py:1149`.
- **Record:** lifecycle vocabulary: gesture start → preview → commit → undo boundary; which verbs are forbidden outside that lifecycle.

### Q12. "Which description of the app is true?" (A12) — 4 min

- **Ask:** When README, SHORTCUTS_STATUS, the analysis doc and the plan disagree, which one is the source of truth for behavior? For architecture? For test counts?
- **Show:** the four pairs in A12 above.
- **Record:** doc authority order and a single owner for corrections; mark stale sections for rewrite (not for debate term-by-term).

### P2 — decide in follow-up, not in the room

- Panel "handled" return convention: `dispatch.py:3–7,39–47` describes `'continue'`/`None`/`'handled'`, while typed handlers return booleans and `color_panel.py:8` returns a string. Pick one contract before renaming domains.
- Eyedropper is a one-shot flag (`tool_commands.py:17–20`) but is documented and titled as a tool (`views/panel.py:74–80`).
- `Undo` means global history for most of the UI but "remove last anchor" in Bezier mode (`views/panel_modes.py:140`); `Clear` means different things in style/effect/reference sections.

---

## 3. Provisional bounded contexts (validate, don't prescribe)

| Candidate context | Owns | Candidate aggregate root | Terms that must be unambiguous inside it |
|---|---|---|---|
| Geometry & drawing | brushpaths, shapes composed of connected brushpaths (single-brushpath shapes included), components, segments, nodes, fitting, cutting, merging | Brushpath / Shape | brushpath, shape, component, segment, path, node, end node, corner, gap |
| Appearance & effects | brushpath/shape appearance, gradients, patterns, style/effect stack (family label open) | Shape appearance (style state) | fill, brushpath color, style/effects family label open, Wave/Noise/Repeat/Thickness, base vs display vs baked geometry |
| Interaction & selection | modes (Draw/Edit, transform/brushpath), tools (Brush/Pen), selection sets, targets, drag sessions | Active interaction | mode, tool, submode, target scope (shape vs brushpath), selection, commit, handled |
| Workspace & reuse | Canvas workspace (Draw/Edit subsections) and Library shape store for not-yet-created workspaces; import shapes from another library; shape states, symbols, artboards and groups pending validation | Canvas / Library | workspace, canvas, library, draw subsection, Edit mode, shape state, symbol, artboard, group |
| Persistence & exchange | document save/open, export, SVG import | Document | document, export format, source vs generated geometry |

Cross-context rules to confirm: Geometry must not own appearance verbs (`fill`, `bake`); Interaction must not define what a `brushpath` is; Persistence must not introduce new names for the same objects. `stroke` is reserved for Cairo's outline operation in the renderer only. Per Q2 as corrected by Q8, Draw/Edit are subsections of the Canvas workspace, not workspaces, while Library is a separate shape store — `draw` must not be used as both a workspace and a subsection name. Note that `group` is currently a selection convenience (`organization.py:63–68`) — placing it in Workspace & reuse requires an explicit decision.

---

## 4. Decision record (live)

Rows are filled in as the interview is answered. `Status` = `Decided`, `Open (owner + date)`, or `Deferred`.

| ID | Question | Decision (domain language) | Canonical term | Retire / alias | Owner | Status | Code or doc follow-up |
|---|---|---|---|---|---|---|---|
| Q1 | What is a selectable piece? | The tracked pointer movement **before tracing** is a *sketch*. The collection of points produced **by tracing** the sketch is a *brushpath* (originally answered as "stroke"; renamed to `brushmark` in Q7, then superseded by `brushpath` as the more intuitive name). The program is modelling the feel of drawing on paper; this is deliberately different from other vector programs. `curve` has been used interchangeably with `stroke` so far. | **sketch**, **brushpath** | `stroke` → `brushpath` (via Q7's `brushmark`, superseded by the later `brushpath` rename; Cairo collision); `curve` — ambiguous, disposition still open; `raw stroke` in the model should become `sketch` | domain expert (answer recorded 2026-11-29) | **Decided** for sketch/brushpath; **Open** for curve/component | Glossary entries for sketch and brushpath; rename `raw stroke` → `sketch` in `bezier.py:291` and comments; decide whether `curve` is retired everywhere or reserved for a cubic segment; resolve what a selectable piece is called (component vs curve) |
| Q2 | Mode vs workspace | "**Edit mode**" is the preferred name for the non-drawing state. Workspaces and modes are different axes. Q8 corrects the earlier answer: **Canvas workspace** contains the **Draw** and **Edit** subsections; **Library** is a separate store of shapes for other workspaces, not a container for Draw/Edit. | **workspaces = Canvas, Library**; **Canvas subsections = Draw, Edit (Edit mode)** | `selection` / "Selection mode" → `Edit mode`; "Library is the only workspace" and "Draw workspace" retired; `draw` is not a workspace name | domain expert (answers recorded 2026-11-29; corrected by Q8) | **Decided**; open items moved to Q8 (Library contents, group/symbol/artboard, "new library" meaning) | Rename `tool_mode="selection"` to `edit`; stop using `"draw"` for both workspace and subsection; distinguish `workspace="canvas"` from `workspace="library"`; update `views/menu.py`, `tool_commands.py:9–14`, `README.md:36,51`, `SHORTCUTS_STATUS.md:30`. `scene_state.py:24–45` must render the document in Canvas and the shape store in Library, not branch on a single workspace. |
| Q3 | Pen | The freehand/sketching tool should be called the **Brush**; the **Pen** keeps its name and remains the precise point/handle tool. Literal answer: *"the sketch should be called the brush and the pen stays as it is"*. | **Brush** (freehand), **Pen** (precise Bezier placement) | "Freehand", `draw_shape="freehand"` and the default `draw_tool="pen"` usage for brush-like drawing → `brush`; `Pen` retained only for Bezier point/handle placement | domain expert (answer recorded 2026-11-29) | **Decided** for tool names; **Open** for whether the Q1 *sketch* artifact is itself renamed `brush` | Rename the sketching tool in `config.py:380,394`, `README.md:38–39`, `panel_modes.py:102–134`, `tool_commands.py:25–27`; keep Bezier-pen gating (`bezier_session.py:14–17`) on `Pen`. Clarify whether the Q1 glossary entry `sketch` becomes `brush` or stays. |
| Q4 | Wave family / displacement | **Wave is not the family** — the family is *stroke styles / effects*; Wave is one member style. **Displacement is renamed Noise**: procedural noise applied to the points of a stroke, like Blender's Displace modifier driven by a Noise texture. Authoritative mechanism: per-point offsets on sampled geometry (`waves_extra.py:844–862`), not anchor relocation (`waves.py:58–62`) or handles-only movement (`waves_extra.py:638–639`). | **family label open** (originally "stroke styles / effects"; candidates: brushpath styles / effects, Effects); members **Wave, Noise, Repeat, Thickness** | `wave` as family name; `displacement` → `noise`; `wave_*` as a family-wide namespace | domain expert (recorded 2026-11-29) | **Decided** that Noise is the member name; **Open** on one canonical family label ("Stroke styles" vs "Effects") and on baked vs. non-destructive semantics | Rename `DISTORTION_STYLE_TYPES` family wording and `type="displacement"` → `type="noise"` in `waves.py`/`waves_extra.py`/panel domains; stop using `wave` as the umbrella in `strokes.py:928` and `app_state.py:127–133`; document base vs display vs baked geometry. |
| Q5 | Fill | Correction to my earlier reading: the bucket-fill result is a **shape**. **All shapes are composed of connected brushpaths**; a shape made from only one brushpath is still called a shape (term updated in Q7, then to `brushpath` in Q9). It is not merely an appearance applied to the clicked brushpath. | **shape**; the *operation* is bucket fill | "fill object" (my provisional, withdrawn); "filled stroke" as the name of the bucket result | domain expert (recorded 2026-11-29) | **Decided** on object vs appearance and on the name `shape`; **Open** on which fill kinds it may have | Code currently appends a stroke-like object with transparent outline and fill colour (`tools/draw_mode.py:33–49`, `models/fill.py:533`) — make the representation match the `shape` term; reconcile with the existing shape tools/fitting (`geometry.py:874`, `README.md:43`). Decide whether solid/gradient/pattern fills are kinds of shape fill. |
| Q6 | Cut / gap | **Gap = 0 keeps the pieces connected**: the razor inserts an **end node** and starts a **new brushpath**, but the connected brushpaths still form one shape. A **greater gap breaks the shape only if there is no other gap already in place** (literal answer recorded below; precise rule still to confirm). | **end node** = node created at a cut and ending a new brushpath; **gap** = visible separation that can break a shape, distinct from the cut | "anchor" for the inserted point; "split curve" as a synonym for "cut with gap > 0"; `cut`/`razor` naming still open | domain expert (recorded 2026-11-29; clarified in Q9) | **Decided** that gap 0 = connected and that the inserted node is an end node creating a new brushpath; **Open** on the exact multi-gap rule, total-vs-per-side gap, and cut/razor terms | Verify `cutter_commit.py:29` (`cut_gap / 2.0`) against the domain rule for "total vs per-side" — not answered yet; document that gap 0 inserts end nodes and new brushpaths without disconnecting the shape (`interaction.py:358–370`). |
| Q7 | Style target | Colour applies to the **whole shape in transform mode**, and to one **brushpath in brushpath mode**. Edit mode therefore contains at least transform mode and brushpath mode. `stroke` is retired as the name for the *geometry*; amended 2026-11-30: **stroke** is the colour + thickness a brushpath carries. | **shape** (transform mode target), **brushpath** (brushpath-mode target) | `stroke` → `brushpath` everywhere in domain/fields (via Q7's `brushmark`, superseded by `brushpath` in Q9); "stroke mode" → "brushpath mode"; `color_target` as a concept; `comp_style_target`/`point_style_target` restated in new vocabulary | domain expert (recorded 2026-11-29; term superseded in Q9) | **Decided** — target scope; base-unit term superseded by `brushpath` | Rename `strokes`→`brushpaths`, `selected_strokes`→`selected_brushpaths`, `stroke_color`→`brushpath_color`, `stroke_width`→`brushpath_width`, `active_stroke`→`active_brushpath`, `stroke_mode`→`brushpath_mode`; map these to `selection_submode`; keep Cairo's `stroke()` in the renderer only. |
| Q8 | Reuse / containment | **Library** stores **shapes** for use in other workspaces that do not exist yet. It can import shapes from another library file, or direct the user to the **Canvas workspace** (Edit/Draw) to create a new library. Q8 supersedes Q2: **Edit and Draw are subsections of the Canvas workspace**; Library is a separate shape store. | **Canvas workspace** (subsections **Draw**, **Edit**), **Library** (shape store for other workspaces) | "Library is the only workspace" (superseded); Draw/Library as peer workspaces; "Library workspace containing Draw/Edit" | domain expert (recorded 2026-11-29) | **Decided** on workspace split and Library purpose; **Open** on group/symbol/shape state/artboard definitions and on what "create a new library" means | Split `workspace` values into `canvas`/`library`; treat `draw` as a Canvas subsection, not a workspace; update `views/menu.py`, `tool_commands.py`, `app_state.py`, `scene_state.py:24–45`; implement shape import and empty-library routing to Canvas. |
| Q9 | Vertex vocabulary | A **corner** is a corner because **two pieces are joined there** (join provenance), not because the turn looks sharp. A corner has **two inner controls**, one belonging to each joined brushpath. Inner controls should be **actually stored as angle + length** relative to their owning point (expert's answer: "actual store"), i.e. a trigonometry/polar representation, not merely a rename. The draggable on-curve dot is a **node** (expert's answer: "node"). The razor-inserted dot is also a node — an **end node**, because it creates a new brushpath. `brushmark` is superseded by **brushpath** as the more intuitive name. **There is no sharp-looking bend that is not a join**: all inner nodes are smooth/symmetrical, so making a node sharp means **splitting the brushpath at that point**, producing a corner/end node with two brushpaths. The internal graph vertex term is still open. | **node** = draggable on-curve dot; **end node** = node created at a cut, ending a new brushpath; **corner** = join of two brushpaths (provenance); **angle + length** = stored inner-control representation; **brushpath** = base unit (supersedes `brushmark`) | `anchor` and generic `point` retired as user-facing names for the on-curve dot; `brushmark` retired in favour of `brushpath`; geometric-sharpness meaning of `corner` rejected; no separate `sharp turn` noun; "point handle" and absolute `c1`/`c2` point storage retired | domain expert (recorded 2026-11-29) | **Decided** on corner rule, two-per-corner membership, angle+length storage, `node` as the draggable dot, `end node` for cut-created nodes, and `brushpath` as the base-unit term; **Open** only on the internal graph vertex term | Follow-up design task: replace absolute `c1`/`c2` points (`interaction.py:763`, `bezier.py:240–248`) with angle + length relative to each owning point; convert with `x = origin.x + length × cos(angle)`, `y = origin.y + length × sin(angle)`; smooth joins keep equal lengths and opposite angles. Rename `is_corner_anchor` → `is_corner_node`, README's `anchor` wording (`README.md:53–54`) → `node`, and qualify the razor dot in `README.md:48` as an **end node**. Replace `brushmark` wording/fields with `brushpath` everywhere. Retire `_sharp_corner_indices`/`geometric corners` as domain naming (`boolean.py:341–362`, `boolean.py:365–370`); a detected sharp angle means the node was split into a corner/end node with two brushpaths, not a separate "sharp turn" kind. `docs/SEMANTIC_SPLIT_ANALYSIS.md#Suggested Target Layout` already uses `selection/nodes.py` and `drag/node_drag.py`, which aligns. No code changed during the interview. |
| Q10 | Geometry verbs | A **shape is closed** when walking through its nodes brings you back to a **node you have already visited**. **Joining** = two brushpaths meet at an end node that stays open for further joining. **Closing** = the action that produces a closed shape; after it, the node is no longer open for further joining. Landing on an existing node is a type of **snapping**; to make the distinction real, the expert wants an option to snap the **sketch node** to the target node's location **without joining** them. `merge` is unassigned. | **closed** = node traversal revisits a node; **open** = it does not; **joining** = connect at a node that stays open; **closing** = end a node's availability for further joining; **snapping** = positional alignment (may be bundled with joining) | `merge` retired as the name for joining two brushpaths (future meaning open); `connect` in `snap_kind` retired as ambiguous; `joining` retired as the name for producing a closed shape | domain expert (recorded 2026-11-29) | **Decided** on `closed`, `joining`, `closing`, and snapping semantics; **Open** on what `merge` should name, the exact `connect`/`assist` mapping, and whether "sketch node" is a new glossary term | Reconcile `_close_path_if_needed` (`strokes.py:809–831`) with **closing** and `merge_connected_strokes` (`strokes.py:846`) with **joining**. Split `snap_kind` (`interaction.py:96–108`) into **snapping** (position only) vs **joining** (connect). File feature follow-up: snap-without-join option. Align README's "merged/closed corners" wording with **joined nodes** / **closed nodes**. No code changed. |
| Q11 | Lifecycle verbs | One mouse release is **one finished action / one undo step**, even when two modifications are applied internally; to the end user it feels like only one. The two internal changes are **snapping** (moving the sketch node) and **joining** (connecting it) — the user only sees them separately when joining-on-snapping is turned off. There is no user-facing **Apply** button; the style control is **Bake styles** (`panel_domain_effects.py:256`, tooltip in `icons.py:64`). The final rule is **one user action → one undo step**, and it covers **Bake styles** too. Baking is currently not working correctly, but the expert says it is not essential right now; recorded as a non-blocking known issue. | one user action → one undo step; **snapping** + **joining** are the two bundled internal changes | `apply` is not a user-facing term here; `commit` / `bake` not yet mapped; `close` in the Bézier-pen sense is the separate geometry action from Q10 | domain expert (recorded 2026-11-29) | **Decided** — one user action = one undo step (including Bake styles), with snapping+joining as bundled internal changes; **Open** on bake correctness/reversibility and exact verb names | Map mouse-up dispatch (`mouse_button_up.py:22–42`) and Bézier-pen finish (`bezier_pen_commit.py:8–19`) to one undo boundary. Align `README.md#How it works` "Snap & merge" wording with **snapping** + **joining**, and its closed-shape wording with **closing**. Inspect the style-effect panel (`panel_domain_effects.py:256`) and bake (`waves_extra.py:1149`) before assigning verbs. File the bake malfunction as a separate, non-blocking issue; do not fix during the interview. No code changed. |
| Q12 | Doc authority | `SEMANTIC_SPLIT_ANALYSIS.md` and `SEMANTIC_SPLIT_PLAN.md` are guides/records for **previous development steps**, not live truth. Expert prefers **separate docs per concern** and approved the proposed split with "okay". | `README.md` = user-facing behavior; `docs/ARCHITECTURE.md` = architecture/structure; `docs/TEST_STATUS.md` = test counts; `SEMANTIC_SPLIT_*` = historical | treating the semantic-split files as current behavior/architecture/test truth; one undifferentiated authority | domain expert (approval recorded 2026-11-29) | **Decided** on the doc split; owner for corrections still to be named | Follow-up: create `docs/TEST_STATUS.md`, mark `SEMANTIC_SPLIT_*` historical, and schedule stale-section rewrites in `README.md` / `SHORTCUTS_STATUS.md` / `ARCHITECTURE.md`. No source-code changes in this interview. |

### Q1 notes — sketch vs stroke (recorded 2026-11-29)

Domain expert's wording: *"unlike other vector programs, this program is trying to replicate the feel of drawing on paper. The user's tracked movement pre tracing is a sketch. The collection of points we generate by tracing the sketch is called a stroke (although stroke and curve have been used interchangeably so far)."*

- **Boundary:** the sketch is the raw tracked gesture; tracing converts it into a brushpath (originally called a "stroke"). `current_points` and the "raw stroke" described in `src/bezier.py:291` belong to the sketch side of that boundary.
- **Rationale to preserve in the glossary:** the vocabulary is paper-drawing metaphor, not generic vector-tool vocabulary. Do not silently re-import terms from other vector editors.
- **Still open (recorded as follow-up, not guessed):** whether `curve` is retired entirely or reserved for a single cubic segment; what the selectable sub-piece of a stroke is called (the original `component` vs `curve` conflict); whether the UI label "Split curve" and "Curve mode" change with the decision.
- **Amended by Q3:** the tool used to produce a sketch is named **Brush**; whether the artifact itself is renamed is left open in the Q3 notes. Do not overwrite this row until that is confirmed.
- **Amended by Q5:** a **shape** is composed of connected brushpaths, and a single brushpath is also a shape. This answers part of "what is a selectable piece?" but not the component-vs-curve name for a sub-piece of a brushpath.
- **Amended by Q7:** the base unit was named **brushmark**; `stroke` was retired in domain language and field names. The Q1 wording is kept verbatim as history.
- **Amended by Q9:** **brushpath** supersedes `brushmark` because the expert finds it more intuitive. The Q7 choice is preserved in the Q7 notes as history.
- **Amended (2026-11-30):** the traced geometry is a **brushpath** and it *carries* a **stroke** (colour + thickness). `stroke` and `brushpath` are not interchangeable; see §5 "Brushpath vs stroke — correction".

### Q2 notes — mode vs workspace (recorded 2026-11-29)

Domain expert's wording: *"edit mode is best; the draw and library are workspaces while edit/draw are subsections of the draw workspace... this is another error, actually... make the library the only workspace for now. and put the draw edit subsections in it."*

- **Hierarchy as first recorded:** one workspace (Library) → subsections Draw and Edit. `draw` is no longer both a workspace name and a mode name.
- **Amended by Q8 (superseding correction):** **Canvas workspace** contains the Draw and Edit subsections; **Library** is a separate store of shapes for other workspaces. The "Library is the only workspace" reading is replaced, not merely clarified.
- **Why it matters:** the current code uses `"draw"` for both `workspace` and `tool_mode` (`app_state.py:58,277`), and the Library branch renders saved `shape_states` instead of the document (`scene_state.py:24–45`). Rendering and input routing must now distinguish Canvas (document + subsection) from Library (shape store).
- **Open items now owned by Q8:** what "create a new library" means and how group/symbol/shape state/artboard fit; deliberately not guessed here.

### Q3 notes — Brush vs Pen (recorded 2026-11-29)

Domain expert's wording: *"the sketch should be called the brush and the pen stays as it is"*.

- **Recorded reading:** "Brush" names the tool used to sketch freely; "Pen" stays as the tool that places precise points/handles. This matches the paper metaphor from Q1.
- **Open, deliberately not collapsed:** the word "sketch" was used in Q1 for the *tracked movement before tracing*. It is unclear whether Q3 renames that artifact to "brush" too, or only renames the tool that produces it. The glossary draft should keep **sketch** (artifact) and **Brush** (tool) separate until confirmed.
- **Code impact:** `draw_tool="pen"` is currently the default for freehand drawing (`tool_commands.py:25–27`), while Bezier pen requires both `draw_tool="pen"` and `draw_shape="pen"` (`bezier_session.py:14–17`). Renaming one without the other will make that gate even more confusing; treat as a rename task, not a rename done during the interview.

### Q4 notes — stroke styles / Noise (recorded 2026-11-29)

Domain expert's wording: *"wave is not the family, the family is stroke styles/effects; the displace is like a noise for the points of the stroke it works much like the displacement modifier in blender does if you use a noise texture; call it noise instead that would be clearer"*.

- **Family:** `wave` is demoted from family name to one member. Family label given as "stroke styles / effects" — pick one canonical label in the glossary before renaming modules.
- **Naming caution after Q7/Q9:** `stroke` is retired as a domain noun; the family label needs reconfirmation as **brushpath styles / effects** or simply **effects**. Left open rather than silently renamed.
- **Authoritative Noise semantics:** a procedural-noise offset applied to stroke *points*, analogous to Blender's Displace modifier with a Noise texture. This resolves the three competing code descriptions in favour of the sampled-point implementation (`waves_extra.py:844–862`).
- **Non-destructive by default:** the Blender-modifier analogy implies the underlying stroke is preserved and the effect is applied as a style; the existing bake path (`waves_extra.py:1149`) needs an explicit decision on whether it stays as a destructive operation.
- **Naming follow-up:** the `wave_*` state/rect namespace (`app_state.py:127–133`, `panel_domain_effects.py`, `panel_domain_style_effects.py`) currently covers all four styles; it should be renamed to the family term, with `Wave` reserved for the sine-style member.

### Q5 notes — shape (recorded 2026-11-29)

Domain expert's wording: *"that's a misunderstanding. all shapes are composed of connected strokes. here it would be called a shape and so will the shapes composed of only one stroke."*

- **Correction recorded:** my provisional term "fill object" was wrong. The bucket-fill result is a **shape**, and `shape` also covers a shape composed of a single brushpath. This is a hierarchy, not a synonym: brushpaths are the components; shapes are what they compose.
- **Matches current behavior:** `tools/draw_mode.py:33–49` computes region geometry with `bucket_fill_to_beziers` and appends a new object with transparent outline and fill colour; `models/fill.py:1–7` describes the operation as creating a vector shape for an enclosed region. The representation just needs to be named consistently.
- **Still open (asked, not yet answered):** whether solid colour, gradient and pattern are kinds of shape fill, and what "has a fill" means now that `geometry.py:299–302` ignores pattern fills.
- **Glossary caution:** keep the *operation* (bucket fill) distinct from the *object* (`shape`). The stroke-level `fill_color`/`fill_gradient`/`fill_pattern` fields still exist in code; their relationship to shape fill needs an explicit decision.
- **Later clarification (recorded 2026-11-29):** the earlier "stroke fill" confusion was caused by Cairo using *stroke* to mean the outline style of an object. Keep the domain term **brushpath** (traced points / connected component; renamed from `stroke` via Q7's `brushmark`, then to `brushpath` in Q9) strictly separate from the renderer's **outline/stroke style**. This belongs in the glossary as a "not this" note.

### Q6 notes — cut and gap (recorded 2026-11-29)

Domain expert's wording: *"0 gap keeps them connected; a greater gap only breaks the shape if there's no other gap in place."*

Q9 clarification, recorded verbatim: *"it's also a node an end node since it creates a new brushmark"* — with `brushmark` superseded by **brushpath** in the same answer.

- **Recorded:** a zero-gap razor cut inserts an **end node** and creates a new brushpath; the connected brushpaths still form one shape. A positive gap is the thing that can break a shape apart.
- **Term resolved by Q9:** the crossing point is a **node**, specifically an **end node** because it ends/starts a brushpath. "Anchor" is retired for this point (`README.md:48` already said `node`).
- **Sharpness clarified in Q9:** all inner nodes are smooth/symmetrical; making one sharp **splits the brushpath at that node** into a corner/end node with two brushpaths. There is no separate "sharp turn" concept.
- **Q10 cross-reference:** a node created by a cut stays available for further **joining**; **closing** is the distinct action that ends that availability. This is why gap 0 keeps the pieces connected rather than closing them.
- **Open (recorded literally, not reinterpreted):** "only breaks the shape if there's no other gap in place" — does a second gap get applied but leave an already-broken shape unchanged, or does it have no effect at all? Needs one confirmation before we encode it as a rule.
- **Not answered yet:** whether Gap means total opening or per-side trim. Code halves the UI value in `cutter_commit.py:29`; do not reconcile that until the expert answers.
- **Terminology still open:** cut vs razor vs split (the crossing-point name is settled as end node).

### Q7 notes — style target & the `stroke` rename (recorded 2026-11-29)

Domain expert's wording: *"the whole shape if we're in the transform mode and the stroke if we are in stroke mode. however dont think we should keep using 'stroke' as our term, field conventions, any suggestions?"*

- **Target rule recorded:** transform mode → whole shape; stroke mode → one stroke. This makes `color_target` a *scope* decision, not a UI tab.
- **Rename request:** replace `stroke` as the domain noun and in field names (`strokes`, `selected_strokes`, `stroke_color`, `stroke_width`, `active_stroke`, `stroke_mode`, …) because Cairo's `stroke()` means painting an outline. Cairo's API word can stay in the renderer; the domain must not depend on it.
- **Superseded in part (2026-11-30):** the request applied to the *geometry* names only. **stroke** is a real domain noun for the colour + thickness a brushpath carries; `stroke_color` / `stroke_width` are therefore correct names, not retired ones. The geometry names (`strokes`, `selected_strokes`, `active_stroke`, `stroke_mode`) stay retired. See §5 "Brushpath vs stroke — correction".

**Constraints added by the expert (2026-11-29):** *"we better not use a word that can be misread as a verb"* and *"it would be better if it's a name related to art."* The replacement must be a **noun-first, art-related** word. This rules out **Trace** (to trace) and **Mark** (to mark). It applies to the new base-unit term; `sketch` is already in the glossary and is not being reopened here.

**Q7 choice (superseded in Q9): Brushmark.** Expert's confirmation at the time: *"brushmark is good"*. **Current canonical term: Brushpath** — the expert later said it is more intuitive. Glossary seed: a **brushpath** is the traced result of a sketch; connected brushpaths compose a shape, and a single brushpath is also a shape.

| Candidate | Why it fits | Cost / risk |
|---|---|---|
| **Brushpath** ✅ current (supersedes **Brushmark**, Q7) | Countable art noun, tied to the Brush tool from Q3; "a shape is composed of connected brushpaths". Cannot be read as a verb, contains no `stroke`, and is unused in the codebase. Fields: `brushpaths`, `selected_brushpath`, `brushpath_color`, `brushpath_width`, `brushpath_mode`. | Compound word needs one glossary sentence; slightly informal. |
| **Element** | Grounded in the standard art phrase "elements of art"; noun-only, safe in field names (`elements`, `element_color`, `element_mode`). | Generic unless the glossary cites the art-theory meaning. |
| **Motif** | A decorative art/design unit; noun-only, fits "connected motifs compose a shape". | Collides conceptually with the existing Repeat/pattern style feature. |
| **Inkline** | Invented compound noun: a line of ink laid down by the Brush; art-related and verb-safe. | Invented term, needs explicit definition. |
| ~~Strand~~ | Noun-first and unused, but not art-related. | Set aside under the new art constraint. |
| ~~Trace~~ | Best fit to the Q1 pipeline, but **rejected**: reads as a verb ("to trace"). | Rejected by expert. |
| ~~Mark~~ | Art-related, but also reads as a verb ("to mark"). | Rejected by the verb constraint. |
| ~~Stroke path / traced stroke~~ | Minimal diff, keeps qualified field names. | Does not solve the Cairo collision; expert asked to drop the bare term. |

Rename follow-up (no code changed yet): "stroke mode" becomes **brushpath mode**; `stroke_color` becomes `brushpath_color` (colour of one base unit). Cairo's outline style keeps its own renderer-level naming.

### Q8 notes — Canvas, Library and reuse (recorded 2026-11-29)

Domain expert's wording: *"the library stores shapes to be used in other workspaces (not yet created); it allows you to import shapes from another library file or directs you to the canvas (edit/draw) to create a new library; actually...make edit/draw part of a canvas workspace."*

- **Corrected hierarchy:** **Canvas workspace** → Draw and Edit subsections. **Library** is a separate shape store for other workspaces, not the parent of Draw/Edit. This supersedes the Q2 answer that Library was the only workspace.
- **Library purpose recorded:** it stores **shapes** for reuse in workspaces that do not exist yet; it can import shapes from another library file; it can direct the user to the Canvas (Edit/Draw) to create a new library. The phrase "create a new library" is kept literally — open whether that means drawing shapes in Canvas and then saving/importing them, or an explicit Library-creation command.
- **Not answered from the original Q8:** how **group**, **symbol**, **shape state** and **artboard** differ, and which can be reused, instanced, nested or exported. Keep these as open P1 items; do not map them onto Library storage without a decision.
- **Code follow-up:** current `workspace` literals and the Library render branch (`scene_state.py:24–45`) still encode the old model. No code changed during the interview.
- **Glossary caution:** `canvas` is the workspace where drawing/editing happens; `library` is the shape store for reuse across workspaces. `shape` here means the Q5 object composed of connected brushpaths.

### Q9 notes — corner provenance & Bézier vocabulary (recorded 2026-11-29)

Domain expert's wording: *"a corner is a corner because two pieces are joined there. tbh i'm not too well informed about a bezier vertix or the technical/mathmatical side of a bezier curve i'm only using the vocabulary i have from using it as an end user. can you inform me more"*

Follow-up wording: *"instead of point handles i think an angle and length would be better for the inner dots; the corner points have two each belonging to a different brushmark."* (`brushmark` later renamed to `brushpath`.)

Latest wording: *"i think this would be considered a trigonometry based approach, right?"*

Scope answer: *"actual store"* — meaning option **(c)**: the app should actually store inner controls as angle + length.

Dot-name answer: *"node"* — for the draggable on-curve dot.

Node/rename answer, recorded verbatim: *"it's also a node an end node since it creates a new brushmark also we need to change brushmark to brushpath since that's a more intuative name"*

Final wording, recorded verbatim: *"no there is no sharp looking bend that is not a join all inner nodes are smooth/symetrical so by turning a node sharp you actually are spliting the brushpath at that point"*

- **Follow-up recorded:** a corner has **two inner controls**, one belonging to each joined brushpath. Expert proposes **angle** and **length** as a better description of an inner dot than "point handle".
- **Scope decided:** option **(c)** — "actual store". Inner controls are stored as **angle + length** relative to their owning point, not as absolute `c1`/`c2` points. The trigonometry framing was confirmed; this is a storage-representation decision for the rename/design backlog, not a change made during the interview.
- **On-curve dot decided:** **node**. `anchor` and generic `point` are retired as user-facing names for that dot. `README.md:48` already uses `node` for a razor crossing; `README.md:53–54` still says `anchor` and must be aligned. `docs/SEMANTIC_SPLIT_ANALYSIS.md#Suggested Target Layout` already proposes `selection/nodes.py` and `drag/node_drag.py`, so the candidate module names agree with the chosen term.
- **Razor dot decided:** also a **node**, specifically an **end node**, because the cut creates a new brushpath. This does not contradict Q6: with gap 0 the new brushpaths remain connected pieces of one shape. Qualify the `README.md:48` wording as `end node`.
- **Base-unit rename decided:** **brushpath** supersedes Q7's `brushmark` because the expert finds it more intuitive. Apply it to glossary entries, field names and docs; the Q7 choice is preserved above as history.
- **Sharpness resolved:** there is no independent "sharp" state. Inner nodes are smooth/symmetrical; making a node sharp **splits the brushpath at that node**, so it becomes a corner/end node with two brushpaths. The proposed term **sharp turn** is withdrawn.
- **Caution:** `handle_rotate` / `handle_length` already appear as Wave parameters (`numeric_field_edit.py:32–36`); those are unrelated to Bézier inner controls and must not be silently merged.
- **Possible later UI (not decided):** if angle/length are exposed as numeric fields, `docs/STYLE_GUIDE.md#Draggable numeric fields` requires `DragField` / `draw_drag_field()` scrub behavior; that is separate from the storage decision and is not being changed now.

- **Decided:** **corner** = join provenance. Current `strokes.py:488–504` already implements this: joins where two brushpaths were merged/closed get independent handles; smooth internal joins get mirrored handles. `README.md#Draw mode (excerpt at lines 53–54)` describes the same rule in end-user language.
- **Conflict resolved:** `boolean.py:341–362` uses `_sharp_corner_indices` for a geometric turn angle, and `boolean.py:365–370` calls those "geometric corners". Under this decision a detected sharp angle means the node was split into a corner/end node with two brushpaths; it is not a separate domain kind. Do not introduce a "sharp turn" term.
- **Still open:** whether the internal topology junction is also called `node`. The on-curve dot name, razor-inserted dot name, inner-control representation, base-unit name and sharpness rule are no longer open. The expert's end-user vocabulary is authoritative; maths terms are explanatory only.
- **Explanation supplied (seed for the glossary draft):** a cubic Bézier piece stores four points — `p0`, `c1`, `c2`, `p3` (`interaction.py:763`): two on-curve ends and two off-curve "magnets" that bend the line. Connected pieces share an on-curve point; mirrored handles read as smooth, independent handles read as a corner under the rule above. One brushpath can contain several such pieces (`bezier.py:226–249`).
- **Terminology caution:** `curve` is still ambiguous (Q1) — sometimes one cubic piece, sometimes a whole brushpath. Do not settle it here without the expert.

### Q10 notes — closed shapes and verb confusion (recorded 2026-11-29)

Domain expert's wording: *"i honestly dont get it... a shape would be closed if when we iterate it's nodes we come across a node twice"*

Verb answer: *"joining, i feel that merge is better fit fore something else but idk what exactly"*

Short follow-up, recorded literally: *"a closed shape"* — confirmed as the **result**; the verb for producing it is **closing**.

Closing/joining answer, recorded verbatim: *"that would be called closing, joining leaves nodes open for further joining closing doesn't"*

Snapping answer, recorded verbatim: *"it is a type of snapping but to distinguish between joining and snaping we should add the option to snap the sketch node to the target node's location without joining them for there to be a real distinction"*

- **Recorded:** **closed** = walking through the shape's nodes brings you back to a node already visited. This is a topology rule, not a visual-angle rule, and it uses the `node` term settled in Q9.
- **Verb decided (two brushpaths):** **joining**. `merge` is explicitly not the word for this action. The expert suspects `merge` fits a different action but cannot name it yet, so it is left unassigned rather than forced into the glossary.
- **Verb decided (producing a closed shape):** **closing**. The distinction is recorded literally: joining leaves nodes open for further joining; closing does not. So `closed` is the state, `closing` is the action that ends it, and `joining` is for connections that remain open to more joining.
- **Snapping decided:** landing on an existing node is a type of **snapping**. To make the distinction real, the expert wants an option that moves the **sketch node** onto the target node's location **without joining**. Snapping = position only; joining = connection with the node still open; closing = connection that ends further joining.
- **Feature follow-up:** add a snap-without-join option. This is a backlog item, not a change made during the interview.
- **Why Q10 was confusing:** the question asked for code-style verbs (`merge`, `join`, `fuse`, `snap`) that the expert does not use day to day. Re-ask using observable drawing actions, one at a time.
- **Conflict to reconcile:** `strokes.py:809–831` calls `_close_path_if_needed` when two endpoints are near each other and marks the closure as a corner. The expert's rule is about revisiting a node while walking the shape; these may describe the same result but are not yet the same definition.
- **Clarification supplied:** the closure rule is the **general case** for any shape, not only one brushpath closing onto itself. A single brushpath whose ends meet is one instance; several brushpaths joined into a ring are another.
- **Still open:** (1) what `merge` should name, if anything, (2) the exact mapping of `snap_kind`'s `connect`/`assist` values to **joining**/**snapping**, and (3) whether "sketch node" is a new glossary term or just the node currently being placed. Do not guess.

### Q11 notes — finishing an action (recorded 2026-11-29)

Domain expert's wording: *"one although we're applying two modification to the end user it feels like only one"*

Clarification: *"internal in a way. i wouldn't see it unless i turn off the joining on snapping"*

Follow-up question: *"what apply?"* — the interviewer's word was wrong. There is no user-facing Apply button; the relevant control is **Bake styles** (`panel_domain_effects.py:256`, tooltip `icons.py:64`).

Final answer: *"one user action -> one step (bake isnt working correctly btw but it's not so essential right now)"*

- **Recorded:** releasing after a draw/drag gesture is **one undo step**. Even if two modifications happen internally, the end-user experience is one action.
- **Clarified:** the two internal modifications are **snapping** (moving the sketch node onto the target) and **joining** (connecting it). With joining-on-snapping enabled they are bundled into one felt action; turning joining off makes the separation visible. This links Q10's snap-without-join option to the lifecycle rule.
- **Lifecycle rule decided:** **one user action → one undo step**, for drawing/dragging and **Bake styles** alike. The bake malfunction is acknowledged but explicitly non-essential right now; keep it as a separate non-blocking issue, not an interview blocker.
- **Doc alignment:** `README.md#How it works` currently describes "Snap & merge" and says closed-shape endpoints stop being offered as snap targets; restate as **snapping** + **joining**, with **closing** ending further joining.
- **Implementation caution (historical):** `BUG_REPORT.md#RESP-01` records the Snapping ON/OFF control as unresponsive; verify the toggle before relying on a joining-on-snapping option.
- **Still open:** whether baking is reversible/destructive, and where `finish` / `commit` / `bake` belong. `apply` is dropped as a user-facing term in this app.
- **Code context:** mouse-up dispatch (`mouse_button_up.py:22–42`), Bézier-pen finish (`bezier_pen_commit.py:8–19`), the style-effect panel (`panel_domain_effects.py:256`), and bake (`waves_extra.py:1149`). No code changed.

### Q12 notes — doc authority (recorded 2026-11-29)

Domain expert's wording: *"the sematic split files guids for previous development steps but honestly i dont know i think deferent docs for each of those conserns would be better moving forward..."*

- **Recorded:** `SEMANTIC_SPLIT_ANALYSIS.md` and `SEMANTIC_SPLIT_PLAN.md` are guides/records for previous development steps, not a live description of the app.
- **Initial uncertainty:** the expert did not know which current document wins for behavior, architecture and test counts; this was resolved by the split approval below.
- **Preference recorded and approved:** separate documents per concern going forward. Approved mapping: `README.md` → user-facing behavior, `docs/ARCHITECTURE.md` → architecture/structure, `docs/TEST_STATUS.md` → test counts; `SEMANTIC_SPLIT_*` → historical. Expert's approval: *"okay"*.
- **Still open:** owner for doc corrections; stale-section rewrites are scheduled as follow-up work, not done during the interview.

---

## 5. Recorded decisions (addendum, 2026-11-29)

### B-03 (fill semantics)
- A **shape** may have any of: **solid colour, gradient, pattern** as fills (allowed).
- **“Has a fill”** means there is some **visible** fill present (any of solid/gradient/pattern that is not none/invisible/transparent); it is false only when there is no visible fill. Tracking/storage mechanism is an implementation detail; the invariant is the meaning above.

### B-07 (reuse / containment)
- **(a) group:** not used.
- **(b) symbol:** not used.
- **(c) shape state:** used by developers, but not a domain-expert concept (out of scope for domain glossary decisions).
- **(d) artboard vs shape library:** treated as the same concept for now (“shape library and artboard seems to be the same thing so far”).
- **(e) “create a new library”:** creating/saving a library file means saving the library you created; otherwise it is discarded when the app closes. “Create a new library” flow: go to **Canvas** to create shapes to add to the library (no separate library project/file is created by that action alone except by saving). Saving saves the current document/library state to the **opened file** (not to an imported source file).

### Library workspace editing (2026-11-30)
- **Library workspace is view-only** for shape states: users browse/view saved library shapes there; they do **not** directly edit shape state definitions in Library. To create/edit content, go to **Canvas** and add shapes to the library as designed.

### Import Library behavior (2026-11-30)
- **“Import Library…” merges** `shape_states` from the chosen file into the current document’s library (IDs reassigned to avoid collisions). It does **not** replace the current library by default. Saving after import writes the merged result to the **opened/current file** (not back to the imported source file).

### Confirmations (2026-11-30)
- User confirmed: keep **B-01, B-02, B-04–B-06, B-08–B-12** deferred (no owners/dates). 
- User confirmed: keep **B-13** remaining edge-case/UI confirmation details deferred.
- User confirmed: current **Canvas/Library split** behavior is sufficient — Canvas shows document brushpaths; Library is view-only for shape states (shows `shape_states` when present, otherwise routes to Canvas), and “Import Library…” merges into the opened/current file.

### B-13 (Bake styles UI confirmation)
- **Bake styles** remains destructive by user choice (per earlier decision). **No confirmation dialog** should be shown (would be annoying). Instead, show a **warning on hover or under Bake** (UI detail to implement when addressed).
- **Implemented 2026-11-30:** no confirm dialog; the warning is shown both on hover (the "Bake styles" tooltip reads *"Bake styles - destructive: the styled result replaces the brushpath"*) and as a **"Warning: destructive"** caption directly under the Bake styles control. The bake itself was fixed under F-03 (the baked geometry now reproduces the styled outline). Covered by `tests/test_bake_styles.py`.

### `anchor` → **node** sweep (2026-11-30)
- The Q9 decision (the draggable on-curve dot is a **node**; `anchor` is retired) was still leaking through code identifiers, comments and UI text. The sweep was applied on 2026-11-30:
  - **Code:** `add_anchor_at` → `add_node_at`, `delete_anchor` → `delete_node`, `_anchor_handle_slots` → `_node_handle_slots`, `_mirror_anchor` → `_mirror_node`, `marker_anchors` → `marker_nodes`, `add_anchor` → `add_node`, `_bezier_pen_add_anchor` → `_bezier_pen_add_node`, and the Bezier-pen runtime key `"anchors"` → `"nodes"` (`ctx.nodes`).
  - **UI:** the tracing-density control reads **"Nodes / curve"** (slider **"Nodes"**, toggle **"Boost nodes"**, tooltip **"Boost Node Limit"**, tracing tooltip **"Tracing: Fit (fewest nodes)"**); "Backspace: undo point." → "Backspace: undo last node.".
  - **Retired user-facing words:** "Select multiple curves and use Join to merge." → "Select multiple curves, then use Join."; "Apply to" → "Affects"; "Release mouse to apply." → "Release mouse to replace the brushpath."; "disabled - click ON to apply" → "disabled - click ON to enable"; "Enter: finish open path." → "Enter: complete the path."; "Esc to finish" → "Esc to end"; "nodes/handles unchanged" → "nodes/inner controls stay."; "drag nodes and handles" → "drag nodes and inner controls".
  - **Non-domain `anchor` identifiers kept (allowlisted):** `shape_menu_anchor` (UI menu anchor), `bbox_handle_anchor_local` (opposite fixed point of a scale handle) and the legacy persisted key `corner_anchors` (read for migration).
  - "sampled points" is kept: it is the decided wording for the Noise model (sampled-point offsets), and a star's "Points" means its tips.
- Guard: `tests/test_vocabulary_guard.py` now bans `anchor` in domain code and tests (with the allowlist above) and bans `merge` / `apply` / `anchor` / `finish` / `commit` / `point handle` / `nodes and handles` / `point limit` / "points / curve" in user-facing strings.
- **README** (behaviour authority) was aligned too: "Nodes / curve", "nodes per curve", "move a node along the curve", and the terminology note now says that "anchor" and "Selection" are no longer on screen.

### B-01 (`curve` / `component` / the selectable sub-piece) — decided 2026-12-01

The domain expert was interviewed on the deferred B-01 area. Their answers, recorded verbatim:

> "the turm 'curve' needs to go from the ui, and i dont see why we shouldn't call them inner/end nodes"

> "i dont think l understand what you mean by piece... are you taking about the node or the curve between two nodes??"

> "the piece is infact reffered to as a 'curve', the run is infact the brushpath and the ui which uses curve and brushpath interchangably is outdated"

> "when i razor cut the brushpath is split into two seprate brushpaths..."

> "Nothing - they form a shape"

**Decisions:**

1. **`curve` is retired from the domain and the UI.** The UI was using "curve" and "brushpath" interchangeably; that is outdated.
2. **A run of curve IS a brushpath.** What the code calls a "component" (a continuous run of curve with its own nodes) is a **brushpath** in the domain. A single cubic stays maths wording ("segment").
3. **A cut splits a brushpath into two separate brushpaths.** With **Gap 0** they stay connected (they share the end node); with a positive gap the shape breaks apart.
4. **The two halves share nothing.** They are two brushpaths that together form one **shape**. The app happens to store them together; that grouping is an implementation detail, not a domain concept.

**Consequences for the model (now agreed):**

- **brushpath** = one run of curve: its own nodes, inner controls and **stroke** (colour + thickness).
- **shape** = what connected brushpaths compose; it carries the **shape fill**. A shape made from one brushpath is still a shape (the glossary already says this).
- The two style scopes already in the glossary now line up exactly: **transform mode** styles the whole **shape**, **brushpath mode** styles one **brushpath**. The Edit submode labelled "Curve" is therefore **brushpath mode**.
- The code's storage record (one record holding one or more runs) is the **shape**; its runs are **brushpaths**. The storage layer keeps its old names for now (`document.brushpaths`, the `"components"` key) because renaming it changes the saved file format and the ownership of stroke/fill — that refactor is tracked separately (R-15/R-16 in `docs/RENAME_BACKLOG.md`) and is not part of this vocabulary pass.

### Brushpath vs stroke — correction (2026-11-30)
Domain expert's wording, recorded verbatim:

> "there is a mistake brush path and stroke are not interchangable, a brushpath can have a stroke (ie a color and thickness )"

- **Correction:** the 2026-11-29 rename treated `stroke` and `brushpath` as interchangeable and retired `stroke` as a domain noun. That was wrong. They are **two different things**:
  - **brushpath** — the traced geometry (the drawn line itself).
  - **stroke** — the **colour and thickness** a brushpath carries.
- A brushpath therefore *has* a stroke; the stroke is not the brushpath. The two terms are never synonyms.
- **Consequence:** the colour/thickness fields are named after the stroke, not after the brushpath: `stroke_color`, `stroke_width`. The intermediate `brushpath_color` / `brushpath_width` names are wrong and are retired (they stay readable as legacy persisted keys).
- **Consequence:** `stroke` is no longer reserved for the renderer. Cairo's `stroke()` is the same idea the domain calls a stroke (painting an outline), so the renderer allowlist is no longer a terminology exception — it is the same word with the same meaning.
- **Still forbidden:** `stroke` as a name for the geometric object (`strokes`, `selected_strokes`, `active_stroke`, `stroke_mode`, "raw stroke"). Those stay retired; the geometry is always a **brushpath**.
- **Unchanged:** Q5's fill semantics — a shape's **fill** is separate from the stroke of its brushpaths. A brushpath can have a stroke *and* belong to a filled shape.
- **Unchanged:** Q7's style scope — a colour change applies to the whole **shape** in transform mode and to one **brushpath** in brushpath mode; what it writes is that brushpath's **stroke** colour.
- This correction amends the Q1/Q7 wording recorded on 2026-11-29; the earlier wording is kept as history.

### Library workspace follow-up gates (2026-12-01; D-1/D-2/D-4 answered, D-3 deferred)

The `docs/LIBRARY_WORKSPACE_ANALYSIS.md` review raised four questions that only the domain expert can answer. The domain expert supplied the following answers, recorded verbatim:

- **D-1:** *"untitled-n untill they name it themselves"*
- **D-2:** *"all the shapes found in the canvas are part of the local library"*
- **D-3:** deferred.
- **D-4:** *"actually an art board is not the same thing as the library"*

Interpretation for implementation:

- **D-1:** a Library entry's default user-facing name is **`untitled-N`** (`untitled-1`, `untitled-2`, …), where `N` is assigned by the app. The user may replace that name with their own; until then the generated name is shown.
- **D-2:** the local Library is made up of the shapes found in the Canvas document. The Library browse view lists those shapes, and selecting one supplies the target for insert/delete. This does not change master update/detach behaviour (D-3).
- **D-4:** an **artboard** and the **Library** are distinct concepts. Artboards stay Canvas layout regions in `meta.artboards`; they are not Library entries and do not choose Library membership. No artboard/Library alias remains in user-facing wording.

Previously implemented without guessing those answers: one workspace-switching helper, a view-only command/input boundary, explicit insert/delete targets, scene selection suppression in Library, collision-safe import merge with added/duplicate/empty/error feedback, Save/Save As success/failure feedback, and 13 focused tests in `tests/test_library_workspace.py`.

---

## 6. Definition of done — current status (2026-11-29)

1. **Interview complete:** Q1–Q12 were answered and recorded immediately. Open sub-items are named rather than guessed.
2. **Glossary published:** `docs/GLOSSARY.md` contains one definition per canonical term, a "do not use" alias column, and a separate open-terms table.
3. **Rename backlog and plan published:** `docs/RENAME_BACKLOG.md` separates ready renames from blocked renames, design/feature follow-ups and doc corrections; `docs/UBIQUITOUS_LANGUAGE_IMPLEMENTATION_PLAN.md` proposes the execution order without changing code.
4. **Doc split approved:** `README.md` = behavior, `docs/ARCHITECTURE.md` = architecture, `docs/TEST_STATUS.md` = test counts, `SEMANTIC_SPLIT_*` = historical. Stale rewrites are scheduled, not performed in the interview.
5. **No source-code changes:** all renames and fixes are follow-up work. Only interview/glossary/backlog/docs were added or updated (this addendum included).
6. **Still open:** owners and due dates for doc corrections and blocked items; the bounded-context table in §3 is provisional until remaining open terms are decided.
7. **Amended after the interview (2026-11-30):** the brushpath/stroke correction in §5 was recorded and implemented as R-14 in `docs/RENAME_BACKLOG.md`.
8. **Library gates (2026-12-01):** D-1/D-2/D-4 were answered and recorded above; D-3 remains deferred.
