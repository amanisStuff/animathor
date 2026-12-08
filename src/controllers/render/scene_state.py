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
    library_selected_indices = set()
    if library_view:
        # D-2: browse Canvas document shapes; also show stored shape_states for
        # compatibility/imported entries. No document edit overlays.
        _lib = []
        shape_states = getattr(ctx, "shape_states", None) or {}
        canvas_items = [st for st in (getattr(ctx, "brushpaths", None) or []) if isinstance(st, dict)]
        stored_items = [(sid, sdef) for sid, sdef in shape_states.items()
                        if isinstance(sdef, dict) and isinstance(sdef.get("brushpaths"), list)]
        selected_id = None
        state = getattr(ctx, "state", None)
        if isinstance(state, dict):
            selected_id = state.get("library_selected_id")
        if not selected_id:
            selected_id = getattr(ctx, "library_selected_id", None)

        cell_w, cell_h = 220.0, 180.0
        pad = 24.0
        cols = max(1, int((float(getattr(cfg, "CANVAS_W", 800)) - pad) // cell_w))

        def _bbox_for_brushpaths(bps):
            min_x = min_y = float("inf")
            max_x = max_y = float("-inf")
            for st in bps:
                for comp in (st.get("components") or []):
                    if not isinstance(comp, dict):
                        continue
                    for pt in (comp.get("points") or []):
                        if not isinstance(pt, (list, tuple)) or len(pt) < 4:
                            continue
                        for node in pt:
                            if isinstance(node, (list, tuple)) and len(node) >= 2:
                                try:
                                    px, py = float(node[0]), float(node[1])
                                except Exception:
                                    continue
                                min_x = min(min_x, px); min_y = min(min_y, py)
                                max_x = max(max_x, px); max_y = max(max_y, py)
            if not (max_x >= min_x and max_y >= min_y):
                return 0.0, 0.0, 1.0, 1.0
            return min_x, min_y, max_x, max_y

        def _append_grid_item(item_brushpaths, grid_idx, is_selected):
            min_x, min_y, max_x, max_y = _bbox_for_brushpaths(item_brushpaths)
            bw = max(1.0, max_x - min_x)
            bh = max(1.0, max_y - min_y)
            col = grid_idx % cols
            row = grid_idx // cols
            cell_x = pad + col * cell_w
            cell_y = pad + row * cell_h
            margin = 18.0
            scale = min((cell_w - margin * 2) / bw, (cell_h - margin * 2) / bh, 1.0)
            cx = (min_x + max_x) / 2.0
            cy = (min_y + max_y) / 2.0
            tx = cell_x + cell_w / 2.0 - cx * scale
            ty = cell_y + cell_h / 2.0 - cy * scale
            start_index = len(_lib)
            for _st in item_brushpaths:
                ctx._n = copy.deepcopy(_st)
                ctx._n.pop("shape_state_id", None); ctx._n.pop("shape_state_is_master", None); ctx._n.pop("shape_state_instance_id", None)
                try:
                    for comp in (ctx._n.get("components") or []):
                        if not isinstance(comp, dict):
                            continue
                        pts = comp.get("points")
                        if not isinstance(pts, list):
                            continue
                        for pidx, pt in enumerate(pts):
                            if not isinstance(pt, (list, tuple)) or len(pt) < 4:
                                continue
                            new_pt = []
                            for node in pt:
                                if isinstance(node, (list, tuple)) and len(node) >= 2:
                                    new_pt.append((float(node[0]) * scale + tx, float(node[1]) * scale + ty))
                                else:
                                    new_pt.append(node)
                            pts[pidx] = tuple(new_pt)
                except Exception:
                    pass
                _lib.append(ctx._n)
            if is_selected:
                library_selected_indices.update(range(start_index, len(_lib)))

        grid_labels = []
        grid_idx = 0
        # Ensure stable canvas library IDs (D-2).
        try:
            from controllers.shape_state_controller import ensure_library_ids
            _ctr = getattr(ctx, "_library_id_counter", 0)
            _new_ctr = ensure_library_ids(getattr(ctx, "brushpaths", None) or [], _ctr)
            if _new_ctr != _ctr:
                ctx._library_id_counter = _new_ctr
                if isinstance(state, dict):
                    state["_library_id_counter"] = _new_ctr
        except Exception:
            pass
        for i, st in enumerate(canvas_items):
            lid = st.get("library_id") or f"lib{i + 1}"
            sid = f"canvas:{lid}"
            name = st.get("library_name") or st.get("name") or f"untitled-{i + 1}"
            _append_grid_item([st], grid_idx, sid == selected_id)
            col = grid_idx % cols
            row = grid_idx // cols
            grid_labels.append((pad + col * cell_w, pad + row * cell_h, cell_w, str(name), sid == selected_id))
            grid_idx += 1
        for sid, sdef in stored_items:
            def_brushpaths = [st for st in sdef["brushpaths"] if isinstance(st, dict)]
            if not def_brushpaths:
                continue
            name = str(sdef.get("name") or sid)
            _append_grid_item(def_brushpaths, grid_idx, sid == selected_id)
            col = grid_idx % cols
            row = grid_idx // cols
            grid_labels.append((pad + col * cell_w, pad + row * cell_h, cell_w, name, sid == selected_id))
            grid_idx += 1
        render_brushpaths = _lib
        ctx._library_grid_labels = grid_labels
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
    if library_view:
        selected_indices = set(library_selected_indices)
        selected_brushpath = None
        selected_brushpaths = set()
        canvas_editable = False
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
    if library_view:
        labels = getattr(ctx, "_library_grid_labels", None) or []
        font = getattr(ctx, "font_small", None) or getattr(ctx, "font", None)
        if font is not None:
            for lx, ly, lw, name, selected in labels:
                sx = int(cfg.CANVAS_X + lx)
                sy = int(ctx.TOP_BAR_H + ly)
                sw = int(lw)
                # Cell outline for browse clarity.
                rect = pygame.Rect(sx + 4, sy + 4, sw - 8, 150)
                color = (120, 170, 255) if selected else (90, 90, 90)
                pygame.draw.rect(ctx.screen, color, rect, width=1, border_radius=6)
                text = font.render(str(name), True, (220, 220, 220))
                text_x = sx + 10
                text_y = sy + 156
                ctx.screen.blit(text, (text_x, text_y))

