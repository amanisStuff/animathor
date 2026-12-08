# Coupling Reduction Plan

> Status: **proposed (analysis recorded 2026-12-08)**. This plan records a coupling baseline and a suggested reduction sequence. It is not behaviour authority.
> Doc authority is unchanged: `README.md` = behaviour, `docs/ARCHITECTURE.md` = structure, `docs/TEST_STATUS.md` = test counts.

## Goal

Reduce risky internal import coupling so modules have clearer boundaries, smaller ripple radius, and lower change cost. Focus on structural coupling (imports), not runtime behaviour changes.

## How to measure

Use the coupling diagnostic added alongside the existing complexity diagnostic:

```bash
python tools/coupling_score.py
python tools/coupling_score.py --root src --top 25
python tools/coupling_score.py --threshold 7
```

Metrics:
- `Ce` — efferent coupling (fan-out): number of scanned project files this file imports.
- `Ca` — afferent coupling (fan-in): number of scanned project files that import this file.
- `I` — instability = `Ce / (Ce + Ca)` (`0` = stable/depended-on, `1` = unstable/dependent).
- `Score` — 0-10 coupling score (higher = more coupled/riskier hub). `!` marks files that did not parse.

The tool counts only imports that resolve to scanned project files; stdlib/third-party imports are ignored.

## Baseline (`--root src --top 25`, 2026-12-08)

Scanned 170 Python files: mean 1.2, median 1.0, max 8.

| Score | Ce | Ca | I | File | Classification |
|---:|---:|---:|---:|---|---|
| 8 | 13 | 33 | 0.28 | `models/__init__.py` | barrel/hub |
| 6 | 11 | 10 | 0.52 | `views/__init__.py` | barrel/hub |
| 5 | 2 | 26 | 0.07 | `models/brushpaths.py` | stable leaf, high fan-in |
| 5 | 19 | 1 | 0.95 | `controllers/app_controller.py` | orchestrator fan-out |
| 4 | 2 | 22 | 0.08 | `models/geometry.py` | stable leaf, high fan-in |
| 4 | 3 | 14 | 0.18 | `views/widgets.py` | shared view dependency |
| 4 | 13 | 1 | 0.93 | `views/panel_domain_color.py` | view fan-out |
| 3 | 0 | 49 | 0.00 | `config.py` | stable anchor, very high fan-in |
| 3 | 3 | 12 | 0.20 | `models/waves.py` | model dependency |
| 3 | 11 | 1 | 0.92 | `controllers/event_loop.py` | dispatcher fan-out |
| 3 | 11 | 1 | 0.92 | `views/panel_domain_effects.py` | view fan-out |
| 3 | 9 | 2 | 0.82 | `controllers/panel/tool_options.py` | panel controller fan-out |
| 3 | 9 | 1 | 0.90 | `controllers/panel/transform_fields.py` | panel controller fan-out |
| 3 | 9 | 1 | 0.90 | `views/panel.py` | panel aggregator |
| 3 | 6 | 4 | 0.60 | `controllers/mouse_button_down_canvas.py` | dispatcher fan-out |
| 2 | 1 | 13 | 0.07 | `views/icons.py` | stable shared dependency |
| 2 | 0 | 14 | 0.00 | `controllers/app_state.py` | stable state anchor |
| 2 | 0 | 13 | 0.00 | `controllers/drag/session.py` | stable base contract |
| 2 | 2 | 10 | 0.17 | `controllers/workspace_controller.py` | moderate |
| 2 | 3 | 8 | 0.27 | `models/waves_extra.py` | moderate |
| 2 | 1 | 10 | 0.09 | `panel_rects.py` | stable shared dependency |
| 2 | 0 | 11 | 0.00 | `bezier.py` | stable leaf dependency |
| 2 | 4 | 6 | 0.40 | `models/interaction.py` | moderate |
| 2 | 4 | 6 | 0.40 | `views/canvas.py` | moderate |
| 2 | 8 | 1 | 0.89 | `controllers/key_down.py` | dispatcher fan-out |

Known parse exclusion (reported by tool): `app_broken_wave.py` (root-level broken fixture, not src).

## Findings

### 1. Barrel hubs are the main coupling problem

- `src/models/__init__.py` (Ce=13, Ca=33) imports 13 model submodules and is imported across app/controllers/views. It also cross-populates symbols across submodules, which makes dependency boundaries opaque and creates a "god import" surface.
- `src/views/__init__.py` (Ce=11, Ca=10) re-exports view modules and is imported by app/controller/render/menu paths.

Impact: importing one barrel pulls awareness of the whole package; changes ripple widely and dependency direction is hard to reason about.

### 2. High fan-out orchestrators concentrate knowledge

- `src/controllers/app_controller.py` (Ce=19, Ca=1) imports config, state, many controller modules, commands/context, coordinates, drag/history/menu/snap/text/shape modules, models, views, and dialogs.
- `src/controllers/event_loop.py` (Ce=11, Ca=1) fans out across drag sessions, key/mouse handlers, workspace/numeric/model modules.

Impact: expected for composition/dispatch roots, but high fan-out makes them change magnets and increases regression risk.

### 3. Panel domain modules have mixed-layer fan-out

- `src/views/panel_domain_color.py` (Ce=13, Ca=1) imports config, coordinates, multiple model modules, panel rects/icons/widgets/sections/select-part helpers.
- `src/controllers/panel/tool_options.py` (Ce=9, Ca=2) and `src/controllers/panel/transform_fields.py` (Ce=9, Ca=1) mix state, panel actions/rects, model modules, and view/dialog helpers.

Impact: panel changes cross MVC boundaries and make feature-local edits harder to isolate.

### 4. Stable high fan-in modules are change amplifiers (not immediate defects)

- `src/config.py` (Ca=49, Ce=0) is the most imported src module.
- `src/controllers/app_state.py` (Ca=14, Ce=0) and `src/controllers/drag/session.py` (Ca=13, Ce=0) are stable shared contracts.
- `src/models/brushpaths.py` / `src/models/geometry.py` are core model leaves with broad dependents.

Impact: low instability is good, but API/shape churn in these modules has wide ripple. Treat as stable contracts.

## Plan

### Phase 0 — Baseline and guardrail (no behaviour change)

- [x] Record baseline in this plan (done: 2026-12-08).
- [x] Add `python tools/coupling_score.py --root src --top 20` to the normal structural diagnostic set used for refactors (alongside `tools/complexity_score.py` and duplicate-function checks where appropriate). (Tool added: `tools/coupling_score.py`.)
- [x] During refactors, compare before/after top offenders; do not increase `models/__init__.py` / `views/__init__.py` fan-out or fan-in without an explicit reason.

Exit criteria:
- Baseline command is reproducible.
- Future structural PRs can cite a before/after coupling snapshot.

### Phase 1 — Shrink barrel coupling (`models/__init__.py`, `views/__init__.py`)

Target: reduce score-8/6 hub coupling with minimal behaviour risk.

- [x] Inventory internal imports of `models` / `views` package barrels and classify by consumer (app, controller, view, test).
- [x] Replace internal `from models import ...` / `import models as ...` barrel usage with specific submodule imports where practical (`models.geometry`, `models.brushpaths`, `views.canvas`, etc.). *(partial: safe easy wins applied; see Progress.)*
- [x] Replace internal `from views import ...` / `import views as ...` barrel usage in controllers/render/menu paths with specific view modules. *(partial: menu/render paths done; see Progress.)*
- [x] After internal call sites are narrowed, evaluate reducing `models/__init__.py` cross-population/re-export surface (keep compatibility only where required). **Evaluated 2026-12-08:** removing the cross-population loop caused 49 errors / 1 failure / 222 tests run (intra-model refs like `segs_of`/`combined_bbox` unresolved); reverted immediately, 507 tests OK restored. Reduction requires coordinated explicit intra-model imports first.
- [ ] Keep public/compat imports working only if existing entry points/tests require them; do not expand the barrel API.

Exit criteria:
- `models/__init__.py` Ce and Ca trend down materially (target: score <= 6, then <= 5).
- `views/__init__.py` Ca trends down (target: score <= 4).
- Full test suite and smoke checks pass.

Progress (2026-12-08, safe/easy wins, tests green 507 OK):
- `controllers/event_loop.py`: `from models import set_point_width` -> `from models.brushpaths import set_point_width` (removed models barrel edge).
- `controllers/snap_controller.py`: lazy `from models import snap_point` -> `from models.guides import snap_point`.
- `controllers/menu_clicks.py`: removed unused barrel imports; now imports `TRACE_ALGORITHMS, TRIANGLE_VARIANTS` from `config` and `set_marker` from `models.markers` (removed models+views barrel edges).
- `controllers/menu_pre_dispatch.py`: removed unused barrel imports; now imports from `models.guides`, `views.canvas_extra2`, `views.dialogs`.
- `controllers/mouse_button_down_toolbar.py`: removed unused barrel imports; now imports `mirror_brushpath` from `models.brushpaths`.
- `controllers/render_frame.py`: removed dead unused barrel imports from both `models` and `views`.
- `models/strokes.py`: `from models import brushpaths as _brushpaths` -> `import models.brushpaths as _brushpaths` (compat shim no longer routes through barrel).

Measured impact (`python tools/coupling_score.py --root src --top 10`):
- `models/__init__.py`: Ca 33 -> 27 (score 8, I 0.25 -> 0.33).
- `views/__init__.py`: Ca 10 -> 6, score 6 -> 5 (I 0.52 -> 0.65).
- Some specific modules gained explicit Ca (e.g. `models/brushpaths.py` Ca 26 -> 28) because dependencies moved from barrel to real module — intended.

Progress (2026-12-08, continued Phase 1 — view modules, tests green 507 OK):
- `views/panel_select.py`: replaced `import models as _dep` copy-globals + `import views.canvas as _dep` copy-globals with explicit `from models.geometry import clamp, hsv_to_rgb` (only model names used).
- `views/canvas.py`: replaced models barrel copy-globals with explicit imports from `models.brushpaths/geometry/markers/waves/waves_extra`.
- `views/canvas_extra.py`: replaced models barrel copy-globals with explicit imports from `models.brushpaths/geometry/guides/waves/waves_extra`.
- `views/canvas_extra2.py`: removed dead models barrel copy-globals (no model names used).
- `views/canvas_extra3.py`: replaced models barrel copy-globals with explicit imports from `models.appearance/brushpaths/geometry/interaction/text/waves/waves_extra`.

Measured impact after continued Phase 1 (`python tools/coupling_score.py --root src --top 10`):
- `models/__init__.py`: Ca 27 -> 22 (cumulative 33 -> 22, -11 from baseline; score still 8, Ce still 13 due to barrel self-import/cross-population structure).
- `views/__init__.py`: Ca 6 (unchanged this round), score 5.
- Explicit real deps rose as intended: `models/brushpaths.py` Ca 31, `models/geometry.py` Ca 26 (score 5), `models/waves.py` Ca 15 (score 4).
- `views/canvas.py` now shows explicit Ce 8 / Ca 5 (score 4) instead of hidden barrel dependency.

Progress (2026-12-08, Phase 3 small boundary/fan-out cleanup — unmodified panel domain views/controllers, tests green 507 OK):
- `views/panel_domain_color.py`: removed dead imports (`math`, `config as cfg`, unused `is_open`/icons/widget names) and replaced view->controller `controllers.coordinates.clamp` with `models.geometry.clamp` (keeps layer direction clean). Ce 13 -> 10, score 4 -> 3.
- `views/panel_domain_effects.py`: removed dead imports (`math`, `config as cfg`, unused `controllers.coordinates.clamp`, unused icons/widget names); narrowed `panel_select_parts` import to used symbol. Ce 11 -> 9, score 3.
- `controllers/panel/transform_fields.py`: removed unused imports (`config`, `models.appearance`, `models.text`). Ce 9 -> 6, score 3 -> 2.

Remaining Phase 3 work:
- `views/panel_domain_color.py` / `panel_domain_effects.py` still have fan-out (Ce 10/9) from mixed model/panel-section/widget deps; deeper split needs structural refactor.
- `controllers/panel/tool_options.py` (Ce 9) and worktree-modified `views/panel.py` / `views/panel_modes.py` remain.

Progress (2026-12-08, Phase 1 continued — worktree-modified targets, surgical, tests green 507 OK):
- `controllers/coordinates.py`: replaced `import models as _dep` copy-globals with explicit `from models.geometry import clamp`.
- `views/panel_modes.py`: replaced models+views.canvas barrel copy-globals with explicit `from models.geometry import clamp, color_rgb, hsv_to_rgb, rgb_to_hex, rgb_to_hsv` and `from views.canvas import CAIRO_BACKEND`.
- `views/panel.py`: replaced models+views.canvas barrel copy-globals with explicit `from models.geometry import clamp`.
- `controllers/app_controller.py`: replaced `import models/views as _dep` copy-globals with explicit imports from specific model/view submodules (name-usage analysis). Tests green (507 OK).

Progress (2026-12-08, Phase 2 — app_controller thinning, partial):
- Removed dead module edge: `controllers.coordinates` (all imported names unused in app_controller).
- Trimmed unused names from explicit `models.geometry` / `models.brushpaths` imports (no Ce change, clarity).
- Extracted menu command-context builder from `app_controller.run_menu_action` into `controllers.menu_dispatch_controller.build_command_context` (moved file/document/organization/svg/dialog imports to the menu-dispatch owner). `app_controller` now passes callbacks/state only.
- Updated `tests/test_app_state.py::test_command_context_covers_menu_action_fields` to assert the builder in `menu_dispatch_controller.py` (preserves intent after the structural move).
- Extracted main UI setup (fonts/buttons/sliders/cairo surface factory) into `controllers.app_frame_controller.build_main_ui`; removed `views.canvas`/`views.widgets` imports from `app_controller`.
- Moved `FONT_FAMILIES` provision to `app_frame_controller.build_main_ui`; removed `models.text` import from `app_controller`.
- Moved `brushpath_bbox` / `nearest_snap_point` ownership into `controllers.snap_controller` (imports internally; backward-compat args kept). Removed `models.geometry` and `nearest_snap_point` deps from `app_controller`.

Measured impact (cumulative, `python tools/coupling_score.py --root src --top 10`):
- `models/__init__.py`: Ca 33 -> 18 (−15 from baseline; score 8, Ce 13 cross-population remains).
- `views/__init__.py`: Ca 10 -> 5 (score 6 -> 5).
- `controllers/app_controller.py`: Ce 19 -> 24 -> 23 -> 18 -> 16 -> 15 -> 14, score 6 -> 4.
- `models/geometry.py`: Ca 22 -> 31 (explicit deps, intended trade).
- `config.py`: Ca 49.

Remaining (blocked/risky / needs coordinated refactor):
- Facades/cross-population hubs: `app.py`, `controllers/__init__.py`, `views/__init__.py`, `models/__init__.py` (cross-population) — keep compat; risky to shrink without full call-site migration.
- Phase 2: thin `app_controller.py`/`event_loop.py` fan-out (structural decomposition; app_controller explicit Ce is now 24).
- Phase 3: deeper panel-domain splits (`panel_domain_color.py` Ce 10, `panel_domain_effects.py` Ce 9, panel controllers).
- Phase 4: high-fan-in contract stabilization (policy/discipline; no churn applied to config/app_state/drag session/core model leaves).

Remaining Phase 1 work (higher risk / needs care):
- `app.py` facade and `controllers/__init__.py` / `views/__init__.py` / `models/__init__.py` barrels: keep compat; only reduce after call sites move.
- Copy-globals bulk barrel imports remain in `controllers/app_controller.py` (modified in worktree), `controllers/coordinates.py` (modified), `views/panel.py` (modified), `views/panel_modes.py` (modified). These require name-usage analysis and are entangled with `views.__init__` cross-population.
- `models/__init__.py` cross-population (`_SUBS` export/cross-populate) not reduced yet (high risk).

### Phase 2 — Reduce orchestrator fan-out

Target: keep composition roots thin.

- [ ] Audit `controllers/app_controller.py` imports; keep only composition/wiring dependencies.
- [ ] Move feature-specific imports behind existing extracted controllers/commands where they already own the behaviour.
- [ ] Audit `controllers/event_loop.py` for dispatch-only responsibilities; delegate feature-specific logic/imports to handlers.
- [ ] Avoid new direct imports from `app_controller.py`/`event_loop.py` into feature leaves when an existing domain controller is the right owner.

Exit criteria:
- `controllers/app_controller.py` Ce decreases (target: < 15).
- `controllers/event_loop.py` Ce decreases or remains dispatch-focused with no new feature ownership.
- No behaviour regressions in event/command smoke paths.

### Phase 3 — Align panel domain boundaries

Target: reduce mixed-layer fan-out in panel code.

- [ ] For `views/panel_domain_color.py`, separate pure view composition from model/controller reach-through where practical; depend on narrower helpers.
- [ ] For `controllers/panel/tool_options.py` and `controllers/panel/transform_fields.py`, group imports by domain and move feature-specific logic behind domain helpers/actions.
- [ ] Apply the same boundary rule to other high-Ce panel modules when touched (`views/panel_domain_effects.py`, `views/panel.py`, `controllers/key_down.py`).
- [ ] Prefer existing panel/domain split conventions (see `docs/SEMANTIC_SPLIT_PLAN.md`, historical) over new ad-hoc aggregates.

Exit criteria:
- Targeted panel modules show lower Ce or clearer single-domain dependencies.
- Panel/event smoke checks pass.

### Phase 4 — Stabilize high fan-in contracts

Target: control ripple from stable anchors.

- [ ] Treat `config.py`, `controllers/app_state.py`, `controllers/drag/session.py`, `models/brushpaths.py`, and `models/geometry.py` as stable APIs.
- [ ] Avoid incidental renames/shape churn in these modules during unrelated work.
- [ ] If `config.py` continues to grow, evaluate domain-scoped config modules only when there is real churn/ripple evidence; keep compatibility exports.
- [ ] Add/adjust tests when a stable contract changes.

Exit criteria:
- No accidental fan-in growth from convenience imports.
- Contract changes are deliberate and test-covered.

## Verification

For each phase:

```bash
python tools/coupling_score.py --root src --top 25
python tools/complexity_score.py --top 20
python -m pytest -q
```

Also run the project’s normal smoke/diagnostic checks relevant to touched areas (panel/event/render paths, duplicate-function checks when moving code).

## Risks / notes

- Barrel removal can break dynamic/import-time expectations; migrate incrementally and keep tests green.
- `models/__init__.py` currently cross-populates module globals; changing it is higher risk than normal import cleanup and should be isolated.
- Fan-in is not inherently bad: `config.py` and stable base classes are expected anchors. The priority is reducing unnecessary *hub* coupling and *fan-out* concentration.
- Coupling score is a heuristic diagnostic (like complexity score), not a pass/fail quality verdict by itself.
