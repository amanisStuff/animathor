"""Nodes selection submode handler."""

from models import hit_test_point, hit_test_brushpath, brushpath_display_segs  # noqa: F401


def handle_nodes_mode(ctx, event):
    ctx.cpos = ctx.to_canvas(event.pos)
    # Nodes mode: point editing only for single selection
    if len(ctx.selected_brushpaths) == 1:
        ctx.only = next(iter(ctx.selected_brushpaths))
        if 0 <= ctx.only < len(ctx.brushpaths):
            try:
                disp_segs = brushpath_display_segs(ctx.brushpaths[ctx.only]) if 'brushpath_display_segs' in globals() else None
            except Exception:
                disp_segs = None
            # prefer model/view-provided brushpath_display_segs from star imports
            try:
                from models.brushpaths import brushpath_display_segs as _sds
                disp_segs = _sds(ctx.brushpaths[ctx.only])
            except Exception:
                pass
            pt_hit = hit_test_point(ctx.brushpaths[ctx.only], ctx.cpos, segs_override=disp_segs)
            if pt_hit is not None:
                ctx.push_undo()
                ctx.selected_point = pt_hit; ctx.drag_last = ctx.cpos
            else:
                hit = hit_test_brushpath(ctx.cpos, ctx.brushpaths)
                if hit == ctx.only:
                    ctx.drag_last = ctx.cpos
                elif hit is not None:
                    if ctx.shift:
                        if hit in ctx.selected_brushpaths:
                            ctx.selected_brushpaths.discard(hit)
                        else:
                            ctx.selected_brushpaths.add(hit)
                    else:
                        ctx.selected_brushpaths = {hit}
                    if ctx.selected_brushpaths:
                        ctx.primary_i = sorted(ctx.selected_brushpaths)[0]
                        if 0 <= ctx.primary_i < len(ctx.brushpaths):
                            ctx.width_slider.value = int(round(ctx.brushpaths[ctx.primary_i].get("stroke_width", 3)))
                    ctx.drag_last = ctx.cpos if hit is not None else None
                else:
                    if not ctx.shift:
                        ctx.selected_brushpaths.clear()
                    ctx.drag_last = None; ctx.move_undo_pending = False
        else:
            ctx.selected_brushpaths.clear(); ctx.drag_last = None; ctx.move_undo_pending = False
    else:
        # multi or none: selection changes only
        hit = hit_test_brushpath(ctx.cpos, ctx.brushpaths)
        if hit is not None:
            if ctx.shift:
                if hit in ctx.selected_brushpaths:
                    ctx.selected_brushpaths.discard(hit)
                else:
                    ctx.selected_brushpaths.add(hit)
            else:
                ctx.selected_brushpaths = {hit}
            if ctx.selected_brushpaths:
                ctx.primary_i = sorted(ctx.selected_brushpaths)[0]
                if 0 <= ctx.primary_i < len(ctx.brushpaths):
                    ctx.width_slider.value = int(round(ctx.brushpaths[ctx.primary_i].get("stroke_width", 3)))
            ctx.drag_last = ctx.cpos
        else:
            if not ctx.shift:
                ctx.selected_brushpaths.clear()
            ctx.drag_last = None; ctx.move_undo_pending = False
    return 'handled'
