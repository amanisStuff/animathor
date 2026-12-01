"""Align / distribute / mirror panel actions (part 3)."""
import copy, math, pygame
import config as cfg

from models.appearance import get_appearance, set_appearance
from models.geometry import distribute_offsets, expand_brushpath_outline
from models.brushpaths import (
    WIDTH_PROFILES,
    _component_ranges,
    _is_closed_segs,
    add_node_at,
    apply_width_profile,
    delete_node,
    join_components_in_brushpath,
    mirror_brushpath,
    reverse_brushpath,
    segs_of,
    set_node_smooth,
    set_path_closed,
)
from models.text import update_text_brushpath
from controllers.panel.text_actions import text_actions_click

def align_distribute_typed(tools, selection, document, drag, ui, state, event,
                            push_undo, clamp):
    _matched = False
    if text_actions_click(tools, selection, document, state, event, push_undo):
        _matched = True
    elif tools.tool_mode == "edit" and selection.selected_shapes and state.get(
        "obj_opacity_rect", pygame.Rect(0,0,0,0)).collidepoint(event.pos):
        _matched = True
        # Drag field: remember the current value; mouse motion scrubs from here.
        bar = state["obj_opacity_rect"]
        start_opacity = 0.5
        for si in sorted(selection.selected_shapes):
            if 0 <= si < len(document.brushpaths) and isinstance(document.brushpaths[si], dict):
                start_opacity = get_appearance(document.brushpaths[si])["opacity"]
                break
        state["obj_opacity_drag_start"] = (event.pos[0], clamp(start_opacity, 0.0, 1.0))
        push_undo()
        ui.obj_opacity_drag = True
        state["obj_opacity_drag"] = True
    elif tools.tool_mode == "edit" and selection.selected_shapes and any(
        state.get(k, pygame.Rect(0,0,0,0)).collidepoint(event.pos)
        for k in ("shadow_toggle_rect", "shadow_blur_minus_rect", "shadow_blur_plus_rect")
    ):
        _matched = True
        appear_keys = ("shadow_toggle_rect", "shadow_blur_minus_rect", "shadow_blur_plus_rect")
        appear_key = next(k for k in appear_keys
                          if state.get(k, pygame.Rect(0,0,0,0)).collidepoint(event.pos))
        push_undo()
        for si in sorted(selection.selected_shapes):
            if not (0 <= si < len(document.brushpaths)) or not isinstance(document.brushpaths[si], dict):
                continue
            app = get_appearance(document.brushpaths[si])
            if appear_key == "shadow_toggle_rect":
                shadow = app["shadow"] if app["shadow"] is not None else {
                    "dx": 6.0, "dy": 6.0, "blur": 6.0,
                    "opacity": 0.35, "color": (0.0, 0.0, 0.0, 1.0)}
                document.brushpaths[si] = set_appearance(document.brushpaths[si], shadow=shadow if app["shadow"] is None else None)
            else:
                shadow = app["shadow"]
                if shadow is None:
                    shadow = {"dx": 6.0, "dy": 6.0, "blur": 6.0,
                              "opacity": 0.35, "color": (0.0, 0.0, 0.0, 1.0)}
                step = -2.0 if appear_key == "shadow_blur_minus_rect" else 2.0
                shadow = dict(shadow)
                shadow["blur"] = max(0.0, min(64.0, float(shadow.get("blur", 4.0)) + step))
                document.brushpaths[si] = set_appearance(document.brushpaths[si], shadow=shadow)
    elif tools.tool_mode == "edit" and selection.selection_submode == "nodes" and any(
        state.get(k, pygame.Rect(0,0,0,0)).collidepoint(event.pos)
        for k in ("path_close_rect", "path_reverse_rect", "path_add_rect",
                  "path_delete_rect", "path_smooth_rect", "path_corner_rect",
                  "path_expand_rect")
    ):
        _matched = True
        path_keys = ("path_close_rect", "path_reverse_rect", "path_add_rect",
                     "path_delete_rect", "path_smooth_rect", "path_corner_rect",
                     "path_expand_rect")
        path_key = next(k for k in path_keys
                        if state.get(k, pygame.Rect(0,0,0,0)).collidepoint(event.pos))
        sel_idx = sorted(i for i in selection.selected_shapes if 0 <= i < len(document.brushpaths))
        if sel_idx:
            si = sel_idx[0]
            st = document.brushpaths[si]
            seg_i, pname = selection.selected_point if selection.selected_point else (0, "p0")
            if pname not in ("p0", "p3"):
                pname = "p0" if pname == "c1" else "p3"
            seg_i = max(0, min(int(seg_i), len(segs_of(st)) - 1))
            push_undo()
            if path_key == "path_close_rect":
                document.brushpaths[si] = set_path_closed(st, not _is_closed_segs(segs_of(st)))
            elif path_key == "path_reverse_rect":
                document.brushpaths[si] = reverse_brushpath(st)
            elif path_key == "path_add_rect":
                document.brushpaths[si] = add_node_at(st, seg_i, 0.5)
                selection.selected_point = (seg_i, "p0")
            elif path_key == "path_delete_rect":
                document.brushpaths[si] = delete_node(st, seg_i, pname)
                selection.selected_point = None
            elif path_key == "path_smooth_rect":
                document.brushpaths[si] = set_node_smooth(st, seg_i, pname, True)
            elif path_key == "path_expand_rect":
                expanded = expand_brushpath_outline(st)
                if expanded is not None:
                    document.brushpaths[si] = expanded
                else:
                    # Nothing to expand (zero-width path): undo the push.
                    document.brushpaths[si] = st
                    if document.undo_stack:
                        document.undo_stack.pop()
                selection.selected_point = None
            else:
                document.brushpaths[si] = set_node_smooth(st, seg_i, pname, False)
            drag.transform_drag = None; drag.drag_last = None; drag.move_undo_pending = False
    elif tools.tool_mode == "edit" and state.get("eyedropper_rect", pygame.Rect(0,0,0,0)).collidepoint(event.pos):
        _matched = True
        tools.eyedropper_pick = not tools.eyedropper_pick
        state["eyedropper_pick"] = tools.eyedropper_pick
        drag.cutting = False; drag.cut_points = []
    elif tools.tool_mode == "edit" and selection.selection_submode == "brushpath" and state.get("brushpath_join_rect", pygame.Rect(0,0,0,0)).collidepoint(event.pos):
        _matched = True
        if len(selection.selected_brushpaths) >= 2:
            by_brushpath = {}
            for si, ci in list(selection.selected_brushpaths):
                by_brushpath.setdefault(si, set()).add(int(ci))
            results = {}
            for si, idxs in by_brushpath.items():
                if 0 <= si < len(document.brushpaths):
                    new_st, index_map = join_components_in_brushpath(document.brushpaths[si], idxs)
                    if index_map is not None:
                        results[si] = (new_st, index_map, idxs)
            if results:
                push_undo()
                new_selected_brushpaths = set()
                for si, idxs in by_brushpath.items():
                    if si in results:
                        new_st, index_map, _idxs2 = results[si]
                        document.brushpaths[si] = new_st
                        for ci in idxs:
                            new_selected_brushpaths.add((si, int(index_map.get(ci, ci))))
                    elif 0 <= si < len(document.brushpaths):
                        for ci in idxs:
                            new_selected_brushpaths.add((si, int(ci)))
                selection.selected_brushpaths = new_selected_brushpaths
                selection.selected_brushpath = next(iter(selection.selected_brushpaths), None)
                selection.selected_shapes = {si for si, _ in selection.selected_brushpaths}
        selection.selected_point = None; drag.transform_drag = None; drag.drag_last = None; drag.move_undo_pending = False
        tools.eyedropper_pick = False
    elif tools.tool_mode == "edit" and selection.selection_submode == "brushpath" and state.get("brushpath_cut_rect", pygame.Rect(0,0,0,0)).collidepoint(event.pos):
        _matched = True
        tools.brushpath_cut_mode = not tools.brushpath_cut_mode
        state["brushpath_cut_mode"] = tools.brushpath_cut_mode
        drag.cutting = False; drag.cut_points = []
        selection.selected_point = None; drag.transform_drag = None; drag.drag_last = None; drag.move_undo_pending = False
        tools.eyedropper_pick = False
    elif tools.tool_mode == "edit" and selection.selection_submode == "brushpath" and state.get("brushpath_redraw_rect", pygame.Rect(0,0,0,0)).collidepoint(event.pos):
        _matched = True
        if selection.selected_brushpath and selection.selected_brushpath[0] in selection.selected_shapes:
            si, comp_i = selection.selected_brushpath
            fixed_start = fixed_end = None
            if 0 <= si < len(document.brushpaths):
                segs = segs_of(document.brushpaths[si])
                ranges = _component_ranges(document.brushpaths[si])
                if 0 <= comp_i < len(ranges):
                    s0, s1 = ranges[comp_i]
                    if s1 > s0 and s1 <= len(segs):
                        fixed_start = tuple(segs[s0][0])
                        fixed_end = tuple(segs[s1 - 1][3])
            drag.redrawing_curve = {
                "brushpath_idx": si, "comp_idx": comp_i, "points": [],
                "started": False, "fixed_start": fixed_start, "fixed_end": fixed_end,
            }
            selection.selected_point = None; drag.transform_drag = None; drag.drag_last = None; drag.move_undo_pending = False
    return "handled" if _matched else None



# Semantic alias


def _handle_panel_click_a_p3(ctx, event):
    """Compat wrapper for the typed align/distribute handler."""
    s = getattr(ctx, '_app_state', None)
    if s is None:
        from controllers.app_state import AppState
        s = AppState()
        for obj, names in (
            (s.tools, ('tool_mode', 'selection_submode', 'brushpath_cut_mode',
                       'eyedropper_pick', 'text_size')),
            (s.selection, ('selected_shapes', 'selected_point', 'selected_brushpath',
                           'selected_brushpaths')),
            (s.document, ('brushpaths', 'undo_stack')),
            (s.drag, ('cutting', 'cut_points', 'drag_last', 'transform_drag',
                      'pending_transform_toggle', 'redrawing_curve')),
            (s.ui, ('obj_opacity_drag',)),
        ):
            for name in names:
                if hasattr(ctx, name):
                    setattr(obj, name, getattr(ctx, name))
    return align_distribute_typed(
        s.tools, s.selection, s.document, s.drag, s.ui, ctx.state, event,
        getattr(ctx, 'push_undo', None), getattr(ctx, 'clamp', None),
    )
