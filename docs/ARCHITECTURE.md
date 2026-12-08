# Architecture (MVC)

`src/app.py` is a thin facade — `import app` (resolved via the root shim
or with `src/` on `sys.path`) still exposes every name, so scripts and
tests keep working unchanged. The core app lives under `src/`, separated
from `tests/` and `docs/` at the repository root.

## Layout

| Path | Role |
|---|---|
| `app.py` (root) | Launcher/shim that loads the real app from `src/` |
| `src/` | Core application source |
| `tests/` | Unit and end-to-end tests |
| `docs/` | Documentation |

## Packages (`src/`)

| Package | Modules | Responsibility |
|---|---|---|
| `models/` | `geometry.py` — Bézier construction, transforms, bbox/colour math, oriented shape fitting (`shape_from_doodle`)<br>`brushpaths.py` — brushpath/shape data and operations (a brushpath carries a **stroke**: `stroke_color` / `stroke_width`); `strokes.py` remains an import-only compatibility shim<br>`waves.py` — Wave/Noise/Repeat/Thickness style effects<br>`interaction.py` — snapping, joining, hit testing, sketch-point collection and razor cutting (`cut_brushpaths_with_path`: gap 0 inserts an end node and keeps the brushpaths connected as one shape) | **Model**: all data and pure computation. No pygame/cairo/tkinter. |
| `views/` | `canvas.py` — Cairo canvas rendering, brushpath/shape paths, image handling<br>`panel.py` — right properties panel: Pen/Eraser/Fill/Split curve grid on top, "Tool options" filtered per tool, `draw_panel_toggle` collapse tab<br>`toolbar.py` — left tool toolbar, bottom bar (shapes + Eraser/Split/Fill) with right-click option popups<br>`widgets.py` — `Button`, drag fields, `Slider` compatibility subclass<br>`dialogs.py` — native file dialogs (tkinter) | **View**: rendering and hit-rect publication; reads model data. Cairo `stroke()` uses the same word as the domain (the stroke a brushpath carries), so it is no longer a terminology exception. |
| `controllers/` | `app_controller.py` — `main()` event loop, app state, undo/redo<br>`app_state.py` — typed `AppState` contracts (viewport/document/selection/tools/drag/ui)<br>`app_frame_controller.py` — event/render frame helpers that still mirror parts of ctx into `AppState`<br>`coordinates.py` — window ↔ canvas coordinate mapping<br>`commands/` — command IDs + registry + file/edit command handlers<br>`input/` — keyboard input modes (modal/text/xform/bezier/effects/shortcuts)<br>`tools/`, `selection/` — canvas tool/selection handlers<br>`drag/` — `DragManager` + per-interaction sessions<br>`panel/` — semantic panel domains, flat dispatch, shared rect contract<br>`commit/` — interaction commit handlers<br>`render_frame.py` — scene/UI render composition | **Controller**: wires View and Model, owns mutable app state. |
| *(root of src/)* | `config.py` — layout + theme constants/tables<br>`app.py` — facade/entry point<br>`bezier.py` — sketch simplification/fitting into brushpaths<br>`command_ids.py` — command IDs shared by menus and command handlers<br>`panel_rects.py` — shared panel rect contract + domain ownership schema | Shared config, compatibility surface, geometry fitting and neutral cross-layer contracts. |

Each package's `__init__.py` re-exports its submodule names and
cross-populates submodule namespaces so intra-layer references resolve at
runtime (the original function bodies are kept verbatim).

## Dependency direction

```
config  ←  models  ←  views  ←  controllers  ←  app (facade)
```

Model never imports View/Controller. Controller owns mutation and wires both layers. A few View modules still import small Controller helpers (for example coordinate clamping), so the old "View never imports Controller" claim is not currently true; this is a follow-up, not an architectural permission.

## Semantic split contracts

The semantic split is partially landed, not complete:

- `AppState` (`controllers/app_state.py`) owns typed state groups, but frame helpers
  (`app_frame_controller.process_event_frame` / `render_frame_frame`) and
  `controllers/event_loop.py` still bridge parts of ctx into `AppState`. Treat the
  remaining bridges as migration debt, not as the intended end state.
- Commands are single-sourced through `command_ids` (both `views/menu.py` and
  controller handlers use `CMD.*`), dispatched by `controllers/commands/registry`.
- The Library boundary is single-sourced through
  `controllers/workspace_controller.py`: it owns Canvas/Library switching,
  empty-Library routing, status notices, the view-only command allowlist and
  workspace-safe scene selection. `controllers/shape_state_controller.py` owns
  store mutations (including merge with fresh IDs and `untitled-N` capture naming),
  `controllers/commands/file_commands.py` owns Library import/save persistence, and
  `controllers/render/scene_state.py` renders stored definitions in a Library grid
  with selected-entry highlight. The Library panel (`views/panel_modes.py`) and its
  click/rename handlers (`controllers/panel/library_panel.py`,
  `controllers/input/library_rename_keys.py`) own browse selection (`library_selected_id`)
  and rename state; Insert/Delete actions switch to Canvas before mutating the document
  (guardrail 3). D-3 keeps master/detach deferred, while D-4 keeps artboards separate
  from Library entries.
- Panel hit rects are produced by `views/panel_domain_*` through `panel_rects.publish_rect`
  and consumed by `controllers/panel/*` domains through `hit_rect`, sharing the
  `RECT_DOMAINS` ownership schema.
- Interactions are owned by `DragManager` sessions, which handle their own
  begin/move/end lifecycle instead of scattered flag branches.

## Live layout values

`WIDTH, HEIGHT, CANVAS_W, CANVAS_X, PANEL_X` change on window resize.
They live in `src/config.py`, are excluded from `__all__` (so star-imports
can't create stale copies), and are mutated/read via
`import config as cfg` attribute access (`cfg.WIDTH = ...`).
`app.WIDTH` resolves live through the facade's module `__getattr__`.

`relayout()` in `app_controller.main()` is the single place that recomputes
`cfg.CANVAS_X/CANVAS_W/PANEL_X` and recreates the cairo surface. It runs on
`VIDEORESIZE` and when the right sidebar is collapsed/expanded: collapsing
sets the panel width to 0 (canvas grows to the window edge,
`cfg.PANEL_X == cfg.WIDTH`) and `draw_panel` is skipped for that frame.
