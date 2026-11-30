"""Edit menu commands."""

from controllers.commands import ids as CMD  # noqa: E402
import copy


def handle_edit_command(ctx, key):
    if key == CMD.UNDO:
        ctx._bezier_pen_cancel()
        if ctx.do_undo():
            ctx.selected_brushpaths = {i for i in ctx.selected_brushpaths if 0 <= i < len(ctx.brushpaths)}
        ctx.selected_brushpaths.clear(); ctx.selected_point = None; ctx.transform_drag = None; ctx.selected_curve = None; ctx.selected_curves.clear(); ctx.redrawing_curve = None
        return True
    if key == CMD.REDO:
        ctx._bezier_pen_cancel()
        if ctx.do_redo():
            ctx.selected_brushpaths = {i for i in ctx.selected_brushpaths if 0 <= i < len(ctx.brushpaths)}
        ctx.selected_brushpaths.clear(); ctx.selected_point = None; ctx.transform_drag = None; ctx.selected_curve = None; ctx.selected_curves.clear(); ctx.redrawing_curve = None
        return True
    if key == CMD.SELECT_ALL:
        ctx.selected_brushpaths = set(range(len(ctx.brushpaths)))
        ctx.selected_point = None; ctx.selected_curve = None
        return True
    if key == CMD.DUPLICATE:
        if ctx.selected_brushpaths:
            ctx.push_undo()
            new_sel = set()
            for i in sorted(ctx.selected_brushpaths):
                if 0 <= i < len(ctx.brushpaths):
                    dup = ctx._copy_brushpath(ctx.brushpaths[i])
                    ctx.translate_brushpath(dup, 16, 16)
                    ctx.brushpaths.append(dup)
                    new_sel.add(len(ctx.brushpaths) - 1)
            if new_sel:
                ctx.selected_brushpaths = new_sel
                ctx.selected_point = None; ctx.selected_curve = None
        return True
    if key == CMD.GROUP:
        if len(ctx.selected_brushpaths) >= 2:
            ctx.push_undo()
            new_group = ctx.new_group_id()
            for i in sorted(ctx.selected_brushpaths):
                if 0 <= i < len(ctx.brushpaths):
                    ctx.brushpaths[i] = ctx.assign_group(ctx.brushpaths[i], new_group)
        return True
    if key == CMD.UNGROUP:
        if ctx.selected_brushpaths:
            ctx.push_undo()
            for i in sorted(ctx.selected_brushpaths):
                if 0 <= i < len(ctx.brushpaths):
                    ctx.brushpaths[i] = ctx.clear_group(ctx.brushpaths[i])
        return True
    if key == CMD.COPY:
        if ctx.selected_brushpaths:
            ctx.clipboard_brushpaths = [ctx._copy_brushpath(ctx.brushpaths[i]) for i in sorted(ctx.selected_brushpaths) if 0 <= i < len(ctx.brushpaths)]
        return True
    if key == CMD.CUT:
        if ctx.selected_brushpaths:
            ctx.clipboard_brushpaths = [ctx._copy_brushpath(ctx.brushpaths[i]) for i in sorted(ctx.selected_brushpaths) if 0 <= i < len(ctx.brushpaths)]
            ctx.push_undo()
            for i in sorted(ctx.selected_brushpaths, reverse=True):
                if 0 <= i < len(ctx.brushpaths):
                    ctx.brushpaths.pop(i)
            ctx.selected_brushpaths.clear(); ctx.selected_point = None; ctx.selected_curve = None; ctx.selected_curves.clear()
        return True
    if key == CMD.PASTE:
        if ctx.clipboard_brushpaths:
            ctx.push_undo()
            new_sel = set()
            for st in ctx.clipboard_brushpaths:
                dup = ctx._copy_brushpath(st)
                ctx.translate_brushpath(dup, 16, 16)
                ctx.brushpaths.append(dup)
                new_sel.add(len(ctx.brushpaths) - 1)
            if new_sel:
                ctx.selected_brushpaths = new_sel
                ctx.selected_point = None; ctx.selected_curve = None
        return True
    if key == CMD.DELETE:
        if ctx.selected_brushpaths:
            ctx.push_undo()
            for i in sorted(ctx.selected_brushpaths, reverse=True):
                if 0 <= i < len(ctx.brushpaths):
                    ctx.brushpaths.pop(i)
            ctx.selected_brushpaths.clear(); ctx.selected_point = None; ctx.transform_drag = None; ctx.selected_curve = None
        return True
    return False
