"""Selection interaction commits: transform toggle, marquee finalize.

Marquee core is a typed contract; the ctx-based functions are compat wrappers.
"""

from models import rects_intersect, expand_group_selection  # noqa: F401


def commit_transform_toggle(ctx, event):
    """Compat wrapper: transform-toggle is owned by TransformDragSession.end()."""
    from controllers.drag.transform_session import TransformDragSession
    return TransformDragSession().end(ctx, event)


def commit_marquee_typed(drag, selection, document, tools, normalize_rect, brushpath_bbox):
    """Finalize marquee selection using typed substates."""
    marquee = drag.marquee_select
    if marquee is None or tools.tool_mode != "edit":
        return None
    r = normalize_rect(marquee["start"], marquee.get("current", marquee["start"]))
    if abs(r[2] - r[0]) >= 3 or abs(r[3] - r[1]) >= 3:
        picked = {i for i, st in enumerate(document.brushpaths) if rects_intersect(r, brushpath_bbox(st))}
        picked = expand_group_selection(document.brushpaths, picked)
        if marquee.get("add"):
            selection.selected_brushpaths |= picked
        else:
            selection.selected_brushpaths = picked
    elif not marquee.get("add"):
        selection.selected_brushpaths.clear()
    drag.marquee_select = None
    return 'handled'


def commit_marquee(ctx, event):
    """Compat wrapper: extract typed substates from the dispatch context."""
    app_state = getattr(ctx, "_app_state", None)
    if app_state is None:
        return None
    result = commit_marquee_typed(
        app_state.drag, app_state.selection, app_state.document, app_state.tools,
        ctx.normalize_rect, ctx.brushpath_bbox,
    )
    if result == 'handled':
        ctx.marquee_select = app_state.drag.marquee_select
        ctx.selected_brushpaths = app_state.selection.selected_brushpaths
    return result


def commit_transform_toggle_and_marquee(ctx, event):
    """Compat wrapper: transform toggle then marquee finalize."""
    commit_transform_toggle(ctx, event)
    return commit_marquee(ctx, event)
