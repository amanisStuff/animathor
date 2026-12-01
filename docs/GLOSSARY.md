# Glossary — Ubiquitous Language Seed

> Source of decisions: `docs/UBIQUITOUS_LANGUAGE_INTERVIEW.md` (recorded 2026-11-29).
> This is a domain vocabulary, not a code-name index. User-facing, paper-drawing language wins over code/math labels.
> Renames and implementation changes are tracked in `docs/RENAME_BACKLOG.md`; no source code was changed by the interview itself.
> Implementation status: decided terms were applied; the 2026-11-30 brushpath/stroke correction is applied as well (**stroke** = the colour + thickness a brushpath carries), and the `anchor` → **node** sweep was completed on 2026-11-30 (code, UI text, comments and tests; only non-domain identifiers keep the word). All other open terms and B-01–B-13 were formally deferred without guessing meanings (user chose to keep them deferred on 2026-11-30). Phase 10 doc closure recorded in `docs/UBIQUITOUS_LANGUAGE_IMPLEMENTATION_PLAN.md` and `docs/TEST_STATUS.md`.

## Rules for using this glossary

1. Use one canonical term per concept. A term in **Canonical terms** has one definition only.
2. Words in **Do not use** are retired for domain, UI, docs and field names. Exceptions are listed explicitly.
3. **Brushpath** is the drawn geometry; **stroke** is the colour + thickness a brushpath carries. They are not interchangeable. Cairo's `stroke()` is the same word with the same meaning, so the renderer is not a terminology exception.
4. Bézier/maths wording is explanatory only. The expert's end-user vocabulary is authoritative.
5. **Open** items are not glossary decisions yet; do not guess or silently import terms from other vector editors.

## Canonical terms — objects and tools

| Term | Canonical definition | Do not use / retire | Status |
|---|---|---|---|
| **sketch** | The raw pointer movement tracked before tracing. | `raw stroke`; `current_points` as a domain label; `stroke` for the tracked gesture | Decided. Open: whether Q3's **Brush** also renames this artifact. |
| **tracing** | The operation that converts a **sketch** into a **brushpath**. | `stroke` for this conversion | Decided as the operation implied by Q1. |
| **brushpath** | One run of curve: the traced result of a sketch, and the base unit of drawing. A brushpath has its own **nodes**, inner controls and **stroke**. A cut splits a brushpath into two separate brushpaths. Connected brushpaths compose a **shape**. | `stroke` for the drawn geometry itself; `brushmark`; `raw stroke`; `curve` (retired 2026-12-01 — the UI used it interchangeably with "brushpath"); `component` as the domain word for a run; `brushpath_color` / `brushpath_width` (those belong to the **stroke**) | Decided. Art-related, noun-first base unit. |
| **stroke** | The **colour and thickness** a brushpath carries. A brushpath *has* a stroke; the stroke is not the brushpath. Fields: `stroke_color`, `stroke_width`. | `stroke` for the geometric object (`strokes`, `selected_strokes`, `active_stroke`, `stroke_mode`); `brushpath_color`; `brushpath_width` | Decided (2026-11-30 correction). A shape's **fill** is separate from the stroke of its brushpaths. |
| **shape** | An object composed of connected **brushpaths**, including a shape made from only one brushpath. A shape carries the **shape fill**. After a **cut** with zero **gap** the two new brushpaths stay connected and form one shape. | `fill object`; `filled stroke`; `stroke` when the whole object is meant; `curve` when it means the whole object | Decided. Open: which fill kinds a shape may have. |
| **bucket fill** | The operation that creates a **shape** for an enclosed region. | using `fill` as the name of the created object; `fill object` | Decided. Keep the operation distinct from the object. |
| **shape fill** | A **shape** may have a visible fill of kind solid colour, gradient, or pattern. “Has a fill” means any visible fill is present (not none/invisible/transparent). | treating pattern-only as “no fill” by a stale rule; implying only solid fills exist | Decided (B-03, 2026-11-29). |
| **Brush** | The freehand tool used to make a **sketch**. | Freehand (tool name); default `draw_tool="pen"` when it means the Brush; `Pen` for freehand drawing | Decided. Open: whether the sketch artifact itself becomes `brush`. |
| **Pen** | The precise tool for placing Bézier points and inner controls. | `Pen` for freehand sketching; `draw_shape="pen"` as a freehand-shape label | Decided. Bezier-pen gating stays with Pen until implementation. |

## Canonical terms — geometry and nodes

| Term | Canonical definition | Do not use / retire | Status |
|---|---|---|---|
| **node** | A draggable on-curve dot. | `anchor`; generic `point` as a user-facing name | Decided. Sweep applied 2026-11-30: `anchor` is gone from domain code, UI text and tests (only `shape_menu_anchor`, `bbox_handle_anchor_local` and the legacy persisted key `corner_anchors` keep it). |
| **end node** | A **node** created by a cut that ends one **brushpath** and starts another. | `anchor` at a cut | Decided. With zero **gap** the new brushpaths remain connected. |
| **inner control** | An off-curve control owned by a point and stored as **angle + length** relative to that owning point. | `point handle`; absolute `c1`/`c2` point storage | Decided as the storage representation. UI exposure is a separate follow-up. |
| **corner** | A **node** where two brushpaths were joined; the term records join provenance, not visual sharpness. | `sharp turn`; geometric-sharpness sense of `corner`; `anchor` | Decided. A corner has two inner controls, one belonging to each joined brushpath. |
| **gap** | The visible separation produced by a cut, which can break a **shape** apart. | `split curve` as a synonym for positive gap | Decided in principle. Open: total vs per-side value and the multi-gap rule. |
| **closed** | State of a **shape** where walking through its nodes brings you back to a node already visited. | visually closed; endpoint-proximity-only definition | Decided; this is a node-traversal rule. |
| **open shape** | State of a **shape** where walking through its nodes does not revisit a node. | bare `open` when the reader may think of node join availability | Decided to disambiguate from **open node**. |
| **open node** | A node that is still available for further **joining**. | bare `open` when the reader may think of shape closure | Decided from the joining/closing distinction. |

## Canonical terms — actions and lifecycle

| Term | Canonical definition | Do not use / retire | Status |
|---|---|---|---|
| **joining** | Connecting two brushpaths at an end node while leaving that node open for further joining. | `merge` as the name of this action; `connect` in `snap_kind` as ambiguous | Decided. |
| **closing** | The action that produces a **closed** shape by ending a node's availability for further joining. | `joining` for this action; vague `close` when the result is meant | Decided. |
| **snapping** | Positionally aligning the current sketch node to a target node's location; joining may be bundled with it, and the requested snap-without-join option keeps the two separate. | `connect` as a synonym for snapping | Decided. A snap-without-join option is a feature follow-up. |
| **style scope** | The destination of a style/colour change: the whole **shape** in **transform mode**, or one **brushpath** in **brushpath mode**. What it writes is that brushpath's **stroke** colour. | `color_target` as a domain concept; `stroke` for the geometric object | Decided. |
| **transform mode** | The Edit mode submode where a style change applies to the whole **shape**. | `stroke mode`; vague "selection submode" in user-facing text | Decided. |
| **brushpath mode** | The Edit mode submode where a style change applies to one **brushpath**. The submode is labelled "Brushpath" in the UI. | `stroke mode`; `curve` as the submode name (retired 2026-12-01) | Decided. |
| **undo step** | One user action boundary: a draw, a drag, or **Bake styles** produces one undo step even if several internal changes are bundled. | `apply` as a user-facing term; `commit`/`finish` as UI names | Decided rule. Internal verb names remain open. |
| **Bake styles** | User-facing control to bake the current modifier/style stack outcome. **Destructive by user choice.** For **brushpath modifiers** (brushpath→brushpath, applied in order), baking replaces brushpath data with the result. For a **brushpath style** (brushpath→shape replica, at most one segment), baking produces a **regular object** (the replicated shape) as the result of that user action (source/style handling follows the chosen flow). **No confirmation dialog**: the destructive effect is announced in the control's tooltip and in a warning caption directly under the control. The baked result reproduces the styled outline that was on screen. | `Apply` (no user-facing Apply button); a confirmation dialog for Bake | Decided (control name + destructive-by-choice model + warning flow, 2026-11-30). |

See `docs/RENAME_BACKLOG.md` for the lifecycle implementation note: **snapping + joining** may be two internal changes inside one user-felt action.

## Canonical terms — workspace and reuse

| Term | Canonical definition | Do not use / retire | Status |
|---|---|---|---|
| **Canvas workspace** | The workspace where drawing and editing happen; it contains the **Draw** and **Edit** subsections. | `draw` as a workspace value; Canvas as a subsection | Decided. |
| **Draw subsection** | The Canvas subsection where sketches are made. | `Draw workspace`; using `draw` for both workspace and subsection | Decided. |
| **Edit mode** | The Canvas subsection used for non-drawing edits; it contains **transform mode** and **brushpath mode**. | Selection mode; `tool_mode="selection"` as user-facing wording | Decided. |
| **Library** | A separate store of **shapes** (shape states) for reuse. Library workspace is **view-only** for shape state definitions (browse/insert context); create/edit shapes in **Canvas**, then add to Library. Import merges from another file; saving writes to the opened/current file. The local Library contains the shapes found in the Canvas document. | Library as the parent of Draw/Edit; "Library workspace containing Draw/Edit"; editing shape state definitions directly in Library; treating an artboard as the Library | Decided (2026-11-30 clarifications; D-2 and D-4 answered 2026-12-01). Open: deeper reuse hierarchy beyond current model. |
| **Library entry** | A reusable shape listed in the Library. Its default user-facing name is **`untitled-N`**, assigned by the app; the user may replace it with their own name. | `Shape State` as a user-facing label; treating a persisted `shapeN` ID as the name | Decided (D-1, 2026-12-01). |
| **artboard** | A Canvas layout region stored in `meta.artboards`. It is not a Library entry and does not determine Library membership. | Treating "artboard" as a synonym for the Library | Decided (D-4, 2026-12-01). |

## Canonical terms — style effects and modifiers

User decision (recorded 2026-11-29): treat style/modifier behaviour using a Blender-like stack model.

| Term | Canonical definition | Do not use / retire | Status |
|---|---|---|---|
| **Brushpath modifiers** | Operations applied in order (each to the result of the previous), where input and output are both **brushpaths**. Bake (user-chosen, destructive) replaces the brushpath data with the applied result. | Calling these “styles” when the brushpath→brushpath rule applies | Decided (model). Implementation details and storage shape remain open where noted. |
| **Brushpath style** | A treatment that expects a **brushpath** and produces a **shape that replicates it** (output is a regular shape/object). **Not stackable**: at most **one brushpath style segment** (per component) may be present; there is no style list/stack. Bake (user-chosen, destructive) produces that replicated shape as a regular object (replacing/removing source+style as decided by the user flow). | Treating brushpath styles as a stack/list; calling the replicated result “still a brushpath” in this category | Decided (model). Internal verb names and exact UI flow remain open. |
| **Wave** | One member of the modifier/style model as currently classified by implementation history; reclassification outside this note is not done now. | `wave` as the umbrella term for all effects | Name/context decided earlier; category placement beyond the above model is open unless reclassified later. |
| **Noise** | A style/modifier member historically named Noise; applies procedural noise as sampled point offsets (authoritative). | `Displacement` as the style name; handles-only or anchor-relocation descriptions | Decided. Category as brushpath modifier vs brushpath style under the new model is **open** unless reclassified later. |
| **Repeat** | Member named Repeat; detailed domain behaviour not defined. | `repeat_pick_target` as a user-facing family label | Name decided; semantics and category open. |
| **Thickness** | A **brushpath style** (expects a brushpath, produces a replicated shape/result as a regular object in the Bake flow described above). Not reclassified with others now. | Treating Thickness as a brushpath modifier | Decided (category now). Detailed behaviour still open where not specified. |

The family label for the whole group is still open (do not call the group **Wave**).

## Open terms — do not add to the canonical table yet

| Candidate / area | Why it is not decided | Blocks |
|---|---|---|
| Family label for Wave, Noise, Repeat and Thickness | Q4 gave "stroke styles / effects"; with the 2026-11-30 correction `stroke` is a live domain term again (the colour + thickness a brushpath carries), so the family label needs re-confirmation rather than a fresh naming exercise. "Brushpath styles", "Effects" and other labels remain candidates. | UI family label, `wave_*` namespace rename, module wording |
| Internal topology junction | Q9 settled the draggable **node**, but the internal graph vertex term is still open. | Internal graph function/field names |
| Internal topology junction | Q9 settled the draggable **node**, but the internal graph vertex term is still open. | Internal graph function/field names |
| Fill kinds and "has a fill" | Decided (B-03): solid/gradient/pattern allowed; “has a fill” = any visible fill present. | `fill_color` / `fill_gradient` / `fill_pattern` invariant and `stroke_has_fill` logic (implement to match) |
| Cut vs razor vs split | The inserted point is an **end node**, but the action names are not settled. | UI label "Split curve", cutter function names, docs |
| Gap semantics | Total opening vs per-side trim and the multi-gap rule were not answered. | `cut_gap / 2.0` in `cutter_commit.py:29`, gap wording |
| `merge` | Explicitly not the name for joining; its future meaning is unknown. | Any rename that would reuse `merge` |
| `sketch node` | Used in Q10 for the node currently being placed; open whether it is a distinct glossary term. | Glossary status and snap/join wording |
| `connect` / `assist` in `snap_kind` | `connect` is retired as ambiguous, but the exact mapping to **joining**/**snapping** is undecided. | `snap_kind` rename and implementation |
| `finish` / `commit` / `bake` | The one-undo-step rule is decided, but the internal verb names are not. | Lifecycle field/function naming |
| Bake correctness (decided 2026-11-30) | Bake styles is destructive by user choice; the modifier bake replaces the brushpath with the result; a brushpath-style bake produces a regular replicated object (single segment, not stackable). The baked geometry reproduces the styled outline, and the destructive action is announced in the tooltip and under the control (no confirmation dialog). | Re-opening the bake correctness task | Addressed (F-03 fixed; B-13 warning applied). |
| `group` / `symbol` | Not used in this app (B-07). | Treating them as present concepts | Decided (not used). |
| `shape state` | Developer/internal term; not a domain-expert concept (B-07). | Using it in user-facing/domain docs as a defined concept | Decided (out of domain scope). |
| `artboard` / shape library | Decided distinct on 2026-12-01: an artboard is a Canvas layout region, not a Library entry. | Treating them as the same concept | Decided (D-4); moved to the canonical table. |
| "create a new library" | Means: go to **Canvas** to create shapes to add to the library; the library is saved as a file when you save it, otherwise discarded on close (B-07). | Assuming a separate library project is created without saving | Decided (current meaning). |

## Plain-language Bézier note (explanatory, not a domain definition)

A cubic Bézier piece stores four values: `p0`, `c1`, `c2`, `p3`. Two are on-curve ends; two are off-curve "magnets" that bend the line. Connected pieces share an on-curve point. Mirrored off-curve controls read as smooth; independent controls at a join are what the domain now calls a **corner**. Inner controls are now stored canonically as **angle + length** relative to their owning point; absolute `c1`/`c2` values remain only as a compatibility view. This was a storage change from the backlog, not a rename performed during the interview.

## Doc authority (approved 2026-11-29)

- `README.md` — user-facing behaviour.
- `docs/ARCHITECTURE.md` — architecture and structure.
- `docs/TEST_STATUS.md` — current test counts and gate results.
- `docs/SEMANTIC_SPLIT_ANALYSIS.md` and `docs/SEMANTIC_SPLIT_PLAN.md` — historical development guides only.
