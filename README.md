# Animathor — brushpaths, shapes and Bézier curves

A small vector drawing program that captures your pointer movement as a **sketch** and converts it into a **brushpath** made of cubic Bézier segments. Drawing is modelled as paper-and-brush movement, not generic vector-editor objects.

## How it works

1. **Capture:** while you drag the left mouse button, the app samples your pointer movement as a **sketch**.
2. **Tracing:** on release, the sketch is simplified with the Ramer–Douglas–Peucker algorithm and converted into a sequence of cubic Bézier segments. The traced result is a **brushpath**.
3. **Snapping and joining:** hovering near a **node** shows a circle indicator. Starting or ending a sketch there performs **snapping**; **joining** connects the brushpaths and leaves the node available for further joining. Snapping a brushpath's end to its own start performs **closing**; a closed node is no longer offered for joining.
4. **Shape:** connected brushpaths compose a **shape**. A shape made from one brushpath is still a shape. Bucket fill creates a shape for an enclosed region.
5. **Render:** the app draws the fitted paths with Cairo (`cairo.Context.curve_to`). Inner controls are shown lightly so you can see the Bézier structure.

> Terminology note: the UI says **node** for the draggable on-curve dot and **inner controls** for the off-curve controls; "anchor" and "Selection" are no longer on screen. The only older label still shown is "Split curve", whose canonical name (cut/razor) is still open. **Brushpath** is the drawn geometry and every brushpath carries a **stroke** — its colour and thickness — so the "Stroke" panel tab is the canonical name, not an older one. See `docs/GLOSSARY.md` and `docs/RENAME_BACKLOG.md`.

## Requirements

- Python 3.10+
- [pycairo](https://pycairo.readthedocs.io/) (Cairo bindings; Windows wheels typically bundle Cairo) **or** [cairocffi](https://cairocffi.readthedocs.io/) with native Cairo installed
- [pygame](https://www.pygame.org/) (window/input/display)

Install Python dependencies:

```bash
pip install -r requirements.txt
```

> **Note:** The app prefers `pycairo` and falls back to `cairocffi`. If you use `cairocffi`, the native Cairo 2D library must be installed and discoverable (e.g. `libcairo-2.dll` on Windows). If you see `OSError: no library called "cairo-2" was found`, install `pycairo` (`pip install pycairo`) which includes Cairo on common Windows setups.

## Run

```bash
python app.py
```

## Controls

- **Top bar:** **File** menu on the left.
- **Workspace:** the **Canvas workspace** has a **Draw** subsection for making sketches and an **Edit mode** subsection for editing them. **Library** is where shapes are browsed for reuse (D-2: Canvas shapes are part of the local Library; stored/imported shape entries remain supported for compatibility). If there are no Library entries, switching to Library keeps you in Canvas with a visible hint. In Library, the right panel lists Canvas shapes and stored entries (default name `untitled-N`, renameable), lets you select one, and provides **Insert** (switch to Canvas and place a copy) and **Delete** (switch to Canvas and remove/delete the selected entry). Document editing is disabled in the Library canvas view; a status line tells you where to edit. **Import Library…** merges shapes and reports how many were added; saving reports that the Library was written to the current file.
- **Left toolbar:** switches between the Canvas subsections Draw and Edit.
- **Canvas:** middle area where you draw and edit (Cairo 2D rendering).
- **Bottom toolbar:** shape tools — Brush, line, rectangle, square, ellipse, circle, triangle — followed, after a divider, by **Eraser**, **Split curve** (current label; rename pending), and **Fill (bucket)**. Picking any of them switches to Draw. Shapes are fitted to your sketch: trace a rough (even tilted) outline and you get a clean rect/square/ellipse/triangle in that orientation and size (sketches within ~3° of an axis stay axis-aligned). **Right-click any button** to open that tool's options in a popup above the button.
- **Right panel:** the **Pen / Eraser / Fill / Split curve** tool buttons sit at the top in a 2×2 grid under **Tool options**; the options below are context-sensitive to the active tool. Click the small chevron tab on the panel's left edge to collapse the sidebar; the canvas then grows to the window edge, and clicking the tab again (now at the window's right edge) restores it.

### Draw subsection

- **Left mouse drag (canvas):** draw a sketch; the traced result is a brushpath.
- **Shape tools (Rect/Square/Ellipse/Triangle):** sketch the outline; it fits to a clean shape that keeps your sketch's rotation and size. Corner-to-corner drags still produce axis-aligned boxes.
- **Hover nodes:** the circle indicator shows snapping targets. A snap may be bundled with joining; closing ends further joining.
- **Connected brushpaths** are joined into one shape. **Closing** ends a node's availability for further joining. Razor-separated pieces with a non-zero **Gap** stay separate.
- **Panel:** **Nodes / curve** slider (**2–5** default, 4), **Boost limit** to allow above 5 (up to 100), Undo/Clear.
- **Fill (bucket):** click inside an enclosed region to create a **shape**. Pick its colour in the panel's **Fill colour** section or from the right-click Fill popup swatches.
- **Split Curve (razor):** pick it on the bottom bar (or press `C`) and drag across brushpaths. Each crossing gets an **end node** and starts a new brushpath. With **Gap 0** the pieces stay connected as one shape; a positive gap can break the shape. "Split" and "razor" are still open terms — see `docs/RENAME_BACKLOG.md#B-04`.
- **Curve submode split:** in Edit mode's current **Curve** submode, select a brushpath and use **Split curve** beside **Redraw** to split just that brushpath. The current submode label is pending the `curve`/`component` decision.

### Edit mode

- **Click brushpath:** select it and reveal its editable **nodes** and inner controls.
- **Drag nodes (circles):** move a node along the curve. Controls attached to the node move with it and joined brushpaths stay connected.
- **Drag inner controls (squares):** adjust curvature. Controls mirror at smooth/symmetric joins inside a brushpath; a join between two brushpaths is a **corner** with independent controls.
- **Drag path (not on a node):** move the whole selected shape or brushpath.
- **Click empty canvas:** deselect.
- **Delete / Backspace:** remove the selection.
- **Panel:** fill and **stroke** options (tabs "Fill" and "Stroke"). The stroke is the colour and thickness a brushpath carries. The style target is the whole **shape** in transform mode and one **brushpath** in brushpath mode.
- Drawing and snapping are disabled in Edit mode.

- **Keyboard shortcuts:** `V` edit mode, `B` Brush, `E` Eraser, `F` bucket fill, `C` current Split curve/razor label, `S` toggle snapping, `[` / `-` and `]` / `+` adjust nodes per curve, **Ctrl+Z** undo, **Esc** quit.

The **nodes per curve** setting limits how many simplified nodes from each sketch are used when fitting Bézier segments (lower = simpler curves, higher = more detail).

## Files

- `app.py` — root launcher/shim (loads the core app from `src/`)
- `src/` — core application (MVC)
  - `app.py` — facade/entry point (re-exports all names for compatibility)
  - `bezier.py` — sketch simplification (RDP) and conversion to cubic Bézier segments
  - `config.py` — layout and theme constants
  - `models/` — geometry, brushpath model, effects, interaction (data & pure computation)
  - `views/` — canvas, panels, toolbar, widgets, dialogs (rendering/UI)
  - `controllers/` — event loop, app state, commands, selection, drag sessions and commit handlers
- `tests/` — unit and end-to-end tests
- `docs/` — `ARCHITECTURE.md` (structure), `GLOSSARY.md` (canonical terms), `RENAME_BACKLOG.md`, `UBIQUITOUS_LANGUAGE_IMPLEMENTATION_PLAN.md`, `TEST_STATUS.md`, `LIBRARY_WORKSPACE_ANALYSIS.md` and `LIBRARY_WORKSPACE_PLAN.md` (Library workspace analysis, plan and implementation status)
- `requirements.txt` — Python dependencies

Doc authority: `README.md` describes behaviour, `docs/ARCHITECTURE.md` describes structure, and `docs/TEST_STATUS.md` holds test counts. `docs/SEMANTIC_SPLIT_*` files are historical development guides.
