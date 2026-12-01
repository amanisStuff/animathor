"""Eyedropper style pick/apply in selection mode.

The core logic is a typed contract over AppState substates; ``handle_eyedropper``
is a compat wrapper for the extracted ctx-based callers.
"""

import copy
from models import hit_test_component, hit_test_brushpath  # noqa: F401
from models.brushpaths import _effective_component_style  # noqa: F401
from models.waves import _get_distortion_styles, _is_distortion_style  # noqa: F401


def eyedropper_hit(tools, document, selection, state, event, to_canvas,
                   brushpath_components, set_distortion_style, push_undo):
    """Pick style from the clicked brushpath and apply it to the selection."""
    if not tools.eyedropper_pick:
        return None
    cpos = to_canvas(event.pos)
    hit = hit_test_brushpath(cpos, document.brushpaths)
    brushpaths = document.brushpaths
    if hit is not None and 0 <= hit < len(brushpaths):
        src_brushpath = brushpaths[hit]
        src_comp_i = hit_test_component(src_brushpath, cpos)
        if src_comp_i is None:
            src_comp_i = 0
        src_sc, src_sw = _effective_component_style(src_brushpath, src_comp_i)
        src_fc = src_brushpath.get("fill_color")
        src_fg = copy.deepcopy(src_brushpath.get("fill_gradient")) if isinstance(src_brushpath, dict) else None
        src_comps = brushpath_components(src_brushpath)
        if 0 <= src_comp_i < len(src_comps):
            src_dists = copy.deepcopy(_get_distortion_styles(src_comps[src_comp_i]))
        else:
            src_dists = []
        had_sel = bool(selection.selected_shapes)
        if not had_sel:
            selection.selected_shapes = {hit}
            if selection.selection_submode == "brushpath":
                selection.selected_brushpath = (hit, src_comp_i)
            else:
                selection.selected_brushpath = None
        else:
            push_undo()
            for si in list(selection.selected_shapes):
                if not (0 <= si < len(brushpaths)):
                    continue
                st = brushpaths[si]
                st["stroke_width"] = float(src_sw)
                st["fill_color"] = copy.deepcopy(src_fc) if src_fc is not None else None
                st["fill_gradient"] = copy.deepcopy(src_fg) if src_fg is not None else None
                if (selection.selection_submode == "brushpath" and selection.selected_brushpath
                        and selection.selected_brushpath[0] == si and len(selection.selected_shapes) == 1):
                    ci = selection.selected_brushpath[1]
                    comps = brushpath_components(st)
                    if 0 <= ci < len(comps):
                        comps[ci] = copy.deepcopy(comps[ci])
                        comps[ci]["stroke_color"] = copy.deepcopy(src_sc)
                        comps[ci]["stroke_width"] = float(src_sw)
                        comps[ci].pop("wave", None)
                        comps[ci]["styles"] = [s for s in comps[ci].get("styles", []) if not _is_distortion_style(s)]
                        for wi, wv in enumerate(src_dists):
                            set_distortion_style(comps[ci], wv, wi)
                        st["components"] = comps
                else:
                    st["stroke_color"] = copy.deepcopy(src_sc)
                    comps = brushpath_components(st)
                    if comps:
                        new_comps = []
                        for comp in comps:
                            comp = copy.deepcopy(comp)
                            comp.pop("stroke_color", None)
                            comp.pop("stroke_width", None)
                            comp.pop("wave", None)
                            comp["styles"] = [s for s in comp.get("styles", []) if not _is_distortion_style(s)]
                            for wi, wv in enumerate(src_dists):
                                set_distortion_style(comp, wv, wi)
                            new_comps.append(comp)
                        st["components"] = new_comps
        tools.eyedropper_pick = False
        state["eyedropper_pick"] = False
    return 'handled'


def handle_eyedropper(ctx, event):
    """Compat wrapper: extract typed substates from the dispatch context."""
    app_state = getattr(ctx, "_app_state", None)
    if app_state is None:
        return None
    result = eyedropper_hit(
        app_state.tools, app_state.document, app_state.selection, ctx.state, event,
        ctx.to_canvas, ctx._brushpath_components, ctx._set_distortion_style, ctx.push_undo,
    )
    if result == 'handled':
        ctx.eyedropper_pick = app_state.tools.eyedropper_pick
    return result
