"""Render semantic domain: scene preparation and Cairo composition."""
"""Render frame (extracted for SRP)."""
import copy, math, pygame
import config as cfg
from config import RULER_BG_RGB, RULER_SIZE, RULER_TEXT_RGB, RULER_TICK_RGB  # noqa: F401
from models import combined_obb, grid_positions, normalize_rect, ruler_ticks  # noqa: F401
from views import BORDER_WIDTH, CANVAS_BACKDROP, CUT_COLOR, CUT_HANDLE_RADIUS, EDITOR_LINE_WIDTH_BOLD, PANEL_BORDER, SELECTION_BORDER, SELECTION_FILL, SURFACE, draw_bottom_shape_toolbar, draw_export_dialog, draw_left_toolbar, draw_marker_dropdown, draw_menu_bar, draw_panel, draw_panel_toggle, draw_scene, draw_shape_context_menu, draw_shortcuts_overlay, surface_to_pygame  # noqa: F401
from controllers.workspace_controller import is_library, scene_selection


def canvas_surface_for_context(ctx):
    """Return the live Cairo surface, preferring the relayout-owned holder."""
    holder = getattr(ctx, "cairo_surface_holder", None)
    surface = getattr(holder, "surface", None) if holder is not None else None
    return surface if surface is not None else ctx.cairo_surface


def render_scene(ctx):
    # Draw scene (Cairo) and blit at canvas offset
    canvas_surface = canvas_surface_for_context(ctx)
    ctx.active = None if is_library(ctx) else (
        ctx.current_points if (ctx.drawing and ctx.tool_mode == "draw")
        else (ctx.redrawing_curve.get("points") if ctx.redrawing_curve else None)
    )
    # While placing text, render the typed buffer as a live editable outline.
    library_view = is_library(ctx)
    render_brushpaths = ctx.brushpaths
    text_preview_index = None
    if library_view:
        # Library workspace: browse stored definitions only. Never fall back to
        # document brushpaths, even if the store is empty.
        _lib = []
        for _sid, _sdef in (getattr(ctx, "shape_states", None) or {}).items():
            if not isinstance(_sdef, dict) or not isinstance(_sdef.get("brushpaths"), list):
                continue
            _org = _sdef.get("origin") or [0.0, 0.0]
            try:
                _ox = float(_org[0]); _oy = float(_org[1])
            except Exception:
                _ox = _oy = 0.0
            for _st in _sdef["brushpaths"]:
                if not isinstance(_st, dict):
                    continue
                ctx._n = copy.deepcopy(_st)
                ctx._n.pop("shape_state_id", None); ctx._n.pop("shape_state_is_master", None); ctx._n.pop("shape_state_instance_id", None)
                try:
                    ctx._n = ctx.translate_brushpath(ctx._n, _ox, _oy)
                except Exception:
                    pass
                _lib.append(ctx._n)
        render_brushpaths = _lib
    if not library_view and ctx.text_entry is not None and str(ctx.text_entry.get("text", "")):
        try:
            _tc = ctx.hsv_to_rgb(ctx.picker_h, ctx.picker_s, ctx.picker_v)
            _preview = ctx.new_text_brushpath(ctx.text_entry["text"], ctx.text_entry["x"],
                                       ctx.text_entry["y"], ctx.text_entry["family"],
                                       ctx.text_entry["size"],
                                       color=(_tc[0], _tc[1], _tc[2], 1.0))
            render_brushpaths = list(ctx.brushpaths) + [_preview]
            text_preview_index = len(render_brushpaths) - 1
        except Exception:
            render_brushpaths = ctx.brushpaths
    selected_indices, selected_brushpath, selected_brushpaths, canvas_editable = scene_selection(ctx)
    _eff_pivot = None
    _grad_edit_info = None
    if (canvas_editable and ctx.tool_mode == "edit" and ctx.selection_submode == "transform"
            and selected_indices):
        _pobb = combined_obb(ctx.brushpaths, ctx.selected_shapes)
        if _pobb:
            _eff_pivot = ctx.pivot_pos if ctx.pivot_pos is not None else (_pobb["cx"], _pobb["cy"])
        if ctx.state.get("color_target", ctx.color_target) == "fill":
            for _gsi in sorted(selected_indices):
                if 0 <= _gsi < len(ctx.brushpaths):
                    _gst = ctx.brushpaths[_gsi]
                    _gfg = _gst.get("fill_gradient") if isinstance(_gst, dict) else None
                    try:
                        _gfg = ctx.get_fill_gradient(_gst) or _gfg
                    except Exception:
                        pass
                    if isinstance(_gfg, dict) and str(_gfg.get("type")) in ("linear", "radial", "conic", "spiral", "diamond", "square"):
                        try:
                            _grad_edit_info = ctx.gradient_edit_handles(_gst, _gfg)
                            if isinstance(_grad_edit_info, dict):
                                _grad_edit_info["brushpath_i"] = _gsi
                        except Exception:
                            _grad_edit_info = None
                        break
    # Set OBB on selection (not at creation).
    for _si in list(selected_indices):
        if 0 <= _si < len(ctx.brushpaths):
            try:
                ctx.get_brushpath_obb(ctx.brushpaths[_si])
            except Exception:
                pass
    draw_scene(
        canvas_surface, render_brushpaths, ctx.active,
        snap_point=None if library_view else ctx.hover_snap,
        selected_indices=selected_indices, edit_mode=(ctx.tool_mode == "edit" and canvas_editable),
        selection_submode=ctx.selection_submode, selected_brushpath=selected_brushpath,
        selected_brushpaths=selected_brushpaths,
        snap_kind=ctx.hover_snap_kind, redrawing_curve=ctx.redrawing_curve,
        ref_img=ctx.reference_image,
        pivot_pos=_eff_pivot,
        transform_handle_mode=ctx.transform_handle_mode,
        gradient_edit_info=_grad_edit_info,
        guides=ctx.guides,
        smart_guides=ctx.smart_snap_guides,
        bezier_pen=ctx.bezier_pen,
        artboards=ctx.artboards,
        active_artboard=ctx.active_artboard,
    )
    ctx.frame = surface_to_pygame(ctx.cairo_surface)
    ctx.screen.fill(CANVAS_BACKDROP)
    ctx.screen.blit(ctx.frame, (cfg.CANVAS_X, ctx.TOP_BAR_H))

