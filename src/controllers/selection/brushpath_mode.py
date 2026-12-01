"""Brushpath selection submode handler."""

import copy
from models import hit_test_component, hit_test_brushpath  # noqa: F401


from models.waves_extra import _segs_to_repeat_points  # noqa: F401

def handle_brushpath_mode(ctx, event):
    ctx.cpos = ctx.to_canvas(event.pos)
    handled = False
    # Brushpath mode: select/edit brushpaths (components) only; node editing is in Nodes mode
    ctx.selected_point = None
    if ctx.brushpath_cut_mode and (ctx.selected_brushpaths or ctx.selected_shapes):
        # Razor swipe across the selected brushpath.
        ctx.cutting = True
        ctx.cut_points = [ctx.cpos]
        handled = True
    if not handled:
        hit = hit_test_brushpath(ctx.cpos, ctx.brushpaths)
        hit_brushpath = None
        if hit is not None and 0 <= hit < len(ctx.brushpaths):
            ctx.comp_i = hit_test_component(ctx.brushpaths[hit], ctx.cpos)
            if ctx.comp_i is not None:
                hit_brushpath = (hit, int(ctx.comp_i))
        if hit_brushpath is not None:
            if ctx.state.get("repeat_pick_mode") and ctx.state.get("repeat_pick_target"):
                tgt = ctx.state.get("repeat_pick_target")
                try:
                    tsi, tci, twi = int(tgt[0]), int(tgt[1]), int(tgt[2])
                except Exception:
                    tsi, tci, twi = -1, -1, 0
                if 0 <= tsi < len(ctx.brushpaths):
                    src_si, src_ci = hit_brushpath
                    src_comps = ctx._brushpath_components(ctx.brushpaths[src_si])
                    if 0 <= src_ci < len(src_comps):
                        src_segs = src_comps[src_ci].get("segs") or []
                        rp = _segs_to_repeat_points(src_segs)
                        if rp:
                            tgt_comps = ctx._brushpath_components(ctx.brushpaths[tsi])
                            if 0 <= tci < len(tgt_comps):
                                tgt_comps[tci] = dict(tgt_comps[tci])
                                ctx.w = ctx._get_distortion_style(tgt_comps[tci], twi)
                                if ctx.w.get("type") == "thickness":
                                    ctx.w["thickness_points"] = rp
                                else:
                                    ctx.w["repeat_points"] = rp
                                    ctx.w["type"] = "repeat"
                                ctx.w["enabled"] = True
                                ctx._set_distortion_style(tgt_comps[tci], ctx.w, twi)
                                ctx.brushpaths[tsi]["components"] = tgt_comps
                ctx.state["repeat_pick_mode"] = False
                ctx.state["repeat_pick_target"] = None
                ctx.repeat_pick_mode = False
                ctx.repeat_pick_target = None
                handled = True
            elif ctx.shift:
                if hit_brushpath in ctx.selected_brushpaths:
                    ctx.selected_brushpaths.discard(hit_brushpath)
                    if ctx.selected_brushpath == hit_brushpath:
                        ctx.selected_brushpath = next(iter(ctx.selected_brushpaths), None)
                else:
                    ctx.selected_brushpaths.add(hit_brushpath)
                    ctx.selected_brushpath = hit_brushpath
                ctx.selected_shapes = {ctx.si for (ctx.si, _ci) in ctx.selected_brushpaths}
                handled = True
            else:
                ctx.selected_brushpaths = {hit_brushpath}
                ctx.selected_brushpath = hit_brushpath
                ctx.selected_shapes = {ctx.si for (ctx.si, _ci) in ctx.selected_brushpaths}
                handled = True
        elif hit is None and not ctx.shift:
            ctx.selected_brushpaths.clear()
            ctx.selected_brushpath = None
            ctx.selected_shapes.clear()
    # keep active brushpath consistent with multi-selection
    if ctx.selected_brushpaths and ctx.selected_brushpath not in ctx.selected_brushpaths:
        ctx.selected_brushpath = next(iter(ctx.selected_brushpaths), None)
    if not ctx.selected_brushpaths:
        ctx.selected_brushpath = None
        # if a brushpath was selected via other means, keep brushpath selection only
        # when there are no brushpath hits; brushpath mode primarily tracks brushpaths
        if handled:
            ctx.selected_shapes.clear()
    return 'handled'
