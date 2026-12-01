"""Gradient stops/tabs panel click dispatch.

Core logic is a typed contract over AppState substates; ``_handle_panel_click_c``
is a compat wrapper for the extracted ctx-based caller.
"""


def gradient_panel_hit(tools, selection, document, ui, state, event, ctx,
                       brushpath_components, handlers):
    """Dispatch gradient/fill handlers for an active brushpath selection."""
    if tools.tool_mode == "edit" and not selection.selected_shapes:
        # The empty-selection view still publishes a Fill tab. Keep it usable
        # so switching the target does not require selecting a shape first.
        fill_tab = state.get("tab_fill_rect")
        if fill_tab is not None and getattr(
                fill_tab, "collidepoint", lambda _pos: False)(event.pos):
            ui.color_target = "fill"
            state["color_target"] = "fill"
            ctx.color_target = "fill"
            return None
    if (tools.tool_mode == "edit" and selection.selected_shapes
            and selection.selection_submode == "transform"):
        comp_target = None
        if (selection.selection_submode == "brushpath" and selection.selected_brushpath
                and len(selection.selected_shapes) == 1
                and selection.selected_brushpath[0] in selection.selected_shapes):
            comp_target = selection.selected_brushpath
        if comp_target is not None:
            ui.color_target = "stroke"
            state["color_target"] = "stroke"
        if not (selection.selection_submode == "brushpath" and comp_target is None):
            sel_list = sorted(selection.selected_shapes)
            primary_i = sel_list[0]
            primary_obj = document.brushpaths[primary_i] if 0 <= primary_i < len(document.brushpaths) else None

            def set_comp_stroke_color(si, ci, rgb, alpha):
                comps = brushpath_components(document.brushpaths[si])
                if 0 <= ci < len(comps):
                    comps[ci]["stroke_color"] = (rgb[0], rgb[1], rgb[2], alpha)
                    document.brushpaths[si]["components"] = comps

            ctx._c_comp_style_target = comp_target
            ctx._c_sel_list = sel_list
            ctx._c_primary_i = primary_i
            ctx._c_primary_obj = primary_obj
            ctx._c_set_comp_stroke_color = set_comp_stroke_color
            ctx.color_target = ui.color_target
            if primary_obj is not None:
                from controllers.panel.fill_picker import fill_picker_hit
                fill_picker_hit(
                    tools, document, selection, ui, state, event, ctx, handlers,
                )
    return None


def _handle_panel_click_c(ctx, event):
    """Compat wrapper: extract typed substates from the dispatch context."""
    app_state = getattr(ctx, "_app_state", None)
    if app_state is None:
        # Legacy ctx callers: project their fields into typed substates.
        from controllers.app_state import AppState
        app_state = AppState()
        app_state.tools.tool_mode = getattr(ctx, "tool_mode", "draw")
        app_state.selection.selection_submode = getattr(ctx, "selection_submode", "transform")
        app_state.selection.selected_shapes = getattr(ctx, "selected_shapes", set())
        app_state.selection.selected_brushpath = getattr(ctx, "selected_brushpath", None)
        app_state.document.brushpaths = getattr(ctx, "brushpaths", [])
        app_state.ui.color_target = getattr(ctx, "color_target", "stroke")
    from controllers.panel.gradient_stops import (
        handle_fill_tabs_and_type, handle_gradient_stops, handle_fill_picker,
    )
    # Use the typed domain entry point so the fill-picker bridge attrs
    # (``_c_primary_obj``, ``_c_sel_list``, ...) are published before the
    # ctx-based handlers run. Calling ``gradient_stops_hit`` directly skipped
    # that step and made fill/swatch clicks no-ops.
    gradient_panel_hit(
        app_state.tools, app_state.selection, app_state.document, app_state.ui,
        ctx.state, event, ctx, getattr(ctx, "_brushpath_components", None),
        (handle_fill_tabs_and_type, handle_gradient_stops, handle_fill_picker),
    )
