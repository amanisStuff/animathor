"""wave motion."""
import copy, math, pygame
import config as cfg
from models.interaction import scrub_value
from views.widgets import drag_modifiers


def wave_custom_drag_move(ctx, event):

    if ctx.wave_custom_drag is not None and pygame.mouse.get_pressed()[0] and ctx.selected_brushpath and ctx.selected_brushpath[0] in ctx.selected_shapes:
        # hold-drag painting inside the custom wave/profile box
        box = ctx.state.get("wave_custom_box_rect", pygame.Rect(0, 0, 0, 0))
        if box.w > 0 and box.h > 0:
            si, comp_i = ctx.selected_brushpath
            if 0 <= si < len(ctx.brushpaths):
                comps = ctx._brushpath_components(ctx.brushpaths[si])
                if 0 <= comp_i < len(comps):
                    comps[comp_i] = dict(comps[comp_i])
                    wi = int(ctx.state.get("wave_active_index", 0) or 0)
                    w = ctx._get_distortion_style(comps[comp_i], wi)
                    ctx.wave_custom_drag = ctx._custom_wave_paint(w, box, event.pos, ctx.wave_custom_drag)
                    ctx.state["ctx.wave_custom_drag"] = ctx.wave_custom_drag
                    ctx._set_distortion_style(comps[comp_i], w, wi)
                    ctx.brushpaths[si]["components"] = comps



def wave_slider_drag_move(ctx, event):

    if ctx.wave_slider_drag is not None and pygame.mouse.get_pressed()[0] and ctx.selected_brushpath and ctx.selected_brushpath[0] in ctx.selected_shapes:
        d = ctx.wave_slider_drag
        si, comp_i = d.get("si"), d.get("comp_i")
        key = d.get("key")
        r = d.get("rect")
        lo, hi = d.get("lo", 0.0), d.get("hi", 1.0)
        wi = int(d.get("wi", 0) or 0)
        if 0 <= si < len(ctx.brushpaths) and 0 <= comp_i < len(ctx._brushpath_components(ctx.brushpaths[si])):
            comps = ctx._brushpath_components(ctx.brushpaths[si])
            comps[comp_i] = dict(comps[comp_i])
            w = ctx._get_distortion_style(comps[comp_i], wi)
            start_x = d.get("start_x", r.x)
            start_value = d.get("start_value", float(w.get(key, lo) or 0.0))
            integer = key in ("amplitude", "noise", "phase", "seed", "amount",
                              "location", "handle_rotate", "handle_length")
            fine, coarse = drag_modifiers(event)
            val = scrub_value(start_value, lo, hi, r.w, start_x, event.pos[0],
                              step=1.0 if integer else None, fine=fine, coarse=coarse)
            w[key] = val
            ctx._set_distortion_style(comps[comp_i], w, wi)
            ctx.brushpaths[si]["components"] = comps



def _read_picker_hsv(ctx):
    """Read the current HSV picker values from state with ctx fallbacks."""
    values = []
    for key in ("picker_h", "picker_s", "picker_v"):
        value = ctx.state.get(key)
        if value is None:
            value = getattr(ctx, key, 0.0)
        values.append(float(value or 0.0))
    return values


def _write_picker_hsv(ctx, picker_h, picker_s, picker_v):
    """Publish picker values to both the render state and typed dispatch ctx."""
    for key, value in (("picker_h", picker_h), ("picker_s", picker_s),
                       ("picker_v", picker_v)):
        ctx.state[key] = value
        setattr(ctx, key, value)


def color_picker_drag_move(ctx, event):

    if (ctx.picker_drag_sv or ctx.picker_drag_hue or ctx.picker_drag_alpha) and ctx.selected_shapes and (ctx.selection_submode == "transform" or (ctx.selection_submode == "brushpath" and ctx.selected_brushpath)):
        picker_h, picker_s, picker_v = _read_picker_hsv(ctx)
        color_target = ctx.state.get("color_target", getattr(ctx, "color_target", "stroke"))
        sel_list = sorted(ctx.selected_shapes)
        comp_style_target = None
        if ctx.selection_submode == "brushpath" and ctx.selected_brushpath and len(ctx.selected_shapes) == 1 and ctx.selected_brushpath[0] in ctx.selected_shapes:
            comp_style_target = ctx.selected_brushpath
            color_target = "stroke"
            ctx.state["color_target"] = "stroke"
        def _apply_comp_stroke_color_drag(si, ci, rgb, alpha):
            comps = ctx._brushpath_components(ctx.brushpaths[si])
            if 0 <= ci < len(comps):
                comps[ci]["stroke_color"] = (rgb[0], rgb[1], rgb[2], alpha)
                ctx.brushpaths[si]["components"] = comps
        if ctx.picker_drag_sv:
            sv = ctx.state["sv_rect"]
            picker_s = ctx.clamp((event.pos[0] - sv.x) / max(1, sv.w - 1), 0.0, 1.0)
            picker_v = ctx.clamp(1.0 - (event.pos[1] - sv.y) / max(1, sv.h - 1), 0.0, 1.0)
            col = ctx.hsv_to_rgb(picker_h, picker_s, picker_v)
            if comp_style_target is not None:
                si, ci = comp_style_target
                if 0 <= si < len(ctx.brushpaths):
                    cur_sc, _ = ctx._effective_component_style(ctx.brushpaths[si], ci)
                    alpha = ctx.color_alpha(cur_sc, 1.0)
                    _apply_comp_stroke_color_drag(si, ci, col, alpha)
            else:
                for si in sel_list:
                    if 0 <= si < len(ctx.brushpaths):
                        if color_target == "stroke":
                            alpha = ctx.color_alpha(ctx.brushpaths[si].get("stroke_color"), 1.0)
                            ctx.brushpaths[si]["stroke_color"] = (col[0], col[1], col[2], alpha)
                        else:
                            fg = ctx.get_fill_gradient(ctx.brushpaths[si]) if callable(getattr(ctx, 'get_fill_gradient', None)) else None
                            if fg is not None:
                                stop_i = int(ctx.state.get("fill_gradient_stop", 0) or 0)
                                alpha = ctx.color_alpha(ctx.get_gradient_stop_color(fg, stop_i) if callable(getattr(ctx, 'get_gradient_stop_color', None)) else (0,0,0,1), 1.0)
                                ctx.brushpaths[si]["fill_gradient"] = ctx.set_gradient_stop_color(fg, stop_i, (col[0], col[1], col[2], alpha)) if callable(getattr(ctx, 'set_gradient_stop_color', None)) else fg
                            else:
                                alpha = ctx.color_alpha(ctx.brushpaths[si].get("fill_color"), 1.0)
                                ctx.brushpaths[si]["fill_color"] = (col[0], col[1], col[2], alpha)
                                ctx.brushpaths[si]["fill_gradient"] = None
            _write_picker_hsv(ctx, picker_h, picker_s, picker_v)
        elif ctx.picker_drag_hue:
            hr = ctx.state["hue_rect"]
            picker_h = ctx.clamp((event.pos[0] - hr.x) / max(1, hr.w - 1), 0.0, 1.0) * 360.0
            col = ctx.hsv_to_rgb(picker_h, picker_s, picker_v)
            if comp_style_target is not None:
                si, ci = comp_style_target
                if 0 <= si < len(ctx.brushpaths):
                    cur_sc, _ = ctx._effective_component_style(ctx.brushpaths[si], ci)
                    alpha = ctx.color_alpha(cur_sc, 1.0)
                    _apply_comp_stroke_color_drag(si, ci, col, alpha)
            else:
                for si in sel_list:
                    if 0 <= si < len(ctx.brushpaths):
                        if color_target == "stroke":
                            alpha = ctx.color_alpha(ctx.brushpaths[si].get("stroke_color"), 1.0)
                            ctx.brushpaths[si]["stroke_color"] = (col[0], col[1], col[2], alpha)
                        else:
                            fg = ctx.get_fill_gradient(ctx.brushpaths[si]) if callable(getattr(ctx, 'get_fill_gradient', None)) else None
                            if fg is not None:
                                stop_i = int(ctx.state.get("fill_gradient_stop", 0) or 0)
                                alpha = ctx.color_alpha(ctx.get_gradient_stop_color(fg, stop_i) if callable(getattr(ctx, 'get_gradient_stop_color', None)) else (0,0,0,1), 1.0)
                                ctx.brushpaths[si]["fill_gradient"] = ctx.set_gradient_stop_color(fg, stop_i, (col[0], col[1], col[2], alpha)) if callable(getattr(ctx, 'set_gradient_stop_color', None)) else fg
                            else:
                                alpha = ctx.color_alpha(ctx.brushpaths[si].get("fill_color"), 1.0)
                                ctx.brushpaths[si]["fill_color"] = (col[0], col[1], col[2], alpha)
                                ctx.brushpaths[si]["fill_gradient"] = None
            _write_picker_hsv(ctx, picker_h, picker_s, picker_v)
        elif ctx.picker_drag_alpha:
            ar = ctx.state.get("alpha_rect", pygame.Rect(0,0,0,0))
            start = ctx.state.get("alpha_drag_start")
            if start is not None:
                fine, coarse = drag_modifiers(event)
                new_alpha = scrub_value(start[1], 0.0, 1.0, ar.w,
                                        start[0], event.pos[0],
                                        fine=fine, coarse=coarse)
            else:
                # Legacy callers that start a drag without a start snapshot.
                new_alpha = ctx.clamp((event.pos[0] - ar.x) / max(1, ar.w - 1), 0.0, 1.0)
            if comp_style_target is not None:
                si, ci = comp_style_target
                if 0 <= si < len(ctx.brushpaths):
                    cur_sc, _ = ctx._effective_component_style(ctx.brushpaths[si], ci)
                    base = ctx.color_rgb(cur_sc, (0.1,0.1,0.15))
                    _apply_comp_stroke_color_drag(si, ci, base, new_alpha)
            else:
                for si in sel_list:
                    if 0 <= si < len(ctx.brushpaths):
                        if color_target == "stroke":
                            ctx.brushpaths[si]["stroke_color"] = ctx.set_color_alpha(ctx.brushpaths[si].get("stroke_color", (0.1,0.1,0.15,1.0)), new_alpha)
                        else:
                            fg = ctx.get_fill_gradient(ctx.brushpaths[si]) if callable(getattr(ctx, 'get_fill_gradient', None)) else None
                            if fg is not None:
                                stop_i = int(ctx.state.get("fill_gradient_stop", 0) or 0)
                                cstop = ctx.get_gradient_stop_color(fg, stop_i) if callable(getattr(ctx, 'get_gradient_stop_color', None)) else (0,0,0,1)
                                ctx.brushpaths[si]["fill_gradient"] = ctx.set_gradient_stop_color(fg, stop_i, (cstop[0], cstop[1], cstop[2], new_alpha)) if callable(getattr(ctx, 'set_gradient_stop_color', None)) else fg
                            elif ctx.brushpaths[si].get("fill_color") is not None:
                                ctx.brushpaths[si]["fill_color"] = ctx.set_color_alpha(ctx.brushpaths[si].get("fill_color"), new_alpha)



def gradient_stop_drag_move(ctx, event):

    color_target = ctx.state.get("color_target", getattr(ctx, "color_target", "stroke"))
    if ctx.fill_stop_pos_drag and ctx.selected_shapes and (ctx.selection_submode == "transform" or (ctx.selection_submode == "brushpath" and ctx.selected_brushpath and color_target == "fill")):
        pr = ctx.state.get("fill_stop_pos_rect", pygame.Rect(0, 0, 0, 0))
        if pr.w > 1:
            rel = (event.pos[0] - pr.x) / max(1, pr.w - 1)
        else:
            rel = 0.0
        rel = ctx.clamp(rel, 0.0, 1.0)
        cur_stop_i = int(ctx.state.get("fill_gradient_stop", 0) or 0)
        sel_list = sorted(set(int(x) for x in (ctx.selected_shapes or [])))
        primary_si = sel_list[0] if sel_list else -1
        primary_obj = ctx.brushpaths[primary_si] if (0 <= primary_si < len(ctx.brushpaths)) else None
        if primary_obj is not None and callable(getattr(ctx, 'set_gradient_stop_pos', None)):
            for si in sel_list:
                if 0 <= si < len(ctx.brushpaths):
                    sfg = ctx.get_fill_gradient(ctx.brushpaths[si]) if callable(getattr(ctx, 'get_fill_gradient', None)) else None
                    if sfg is not None:
                        sidx = ctx.clamp_gradient_stop_index(sfg, cur_stop_i) if callable(getattr(ctx, 'clamp_gradient_stop_index', None)) else cur_stop_i
                        ng, _ni = ctx.set_gradient_stop_pos(sfg, sidx, rel)
                        ctx.brushpaths[si]["fill_gradient"] = ng
                        ctx.brushpaths[si]["fill_color"] = None
            pfg2 = ctx.get_fill_gradient(primary_obj) if callable(getattr(ctx, 'get_fill_gradient', None)) else None
            if pfg2 is not None:
                sidx = ctx.clamp_gradient_stop_index(pfg2, cur_stop_i) if callable(getattr(ctx, 'clamp_gradient_stop_index', None)) else cur_stop_i
                _ngp, ni = ctx.set_gradient_stop_pos(pfg2, sidx, rel)
                ctx.state["fill_gradient_stop"] = ni
                fc = ctx.get_gradient_stop_color(_ngp, ni) if callable(getattr(ctx, 'get_gradient_stop_color', None)) else (1.0, 1.0, 1.0, 1.0)
                picker_h, picker_s, picker_v = ctx.rgb_to_hsv(*fc)
                _write_picker_hsv(ctx, picker_h, picker_s, picker_v)



def brushpath_redraw_drag_move(ctx, event):

    if ctx.redrawing_curve is not None and ctx.redrawing_curve.get("started") and pygame.mouse.get_pressed()[0]:
        cpos = ctx.clamp_to_canvas(event.pos)
        pts = ctx.redrawing_curve.get("points", [])
        fixed_start = ctx.redrawing_curve.get("fixed_start")
        fixed_end = ctx.redrawing_curve.get("fixed_end")
        if fixed_start is not None and pts:
            pts[0] = tuple(fixed_start)
        keys = pygame.key.get_pressed()
        straight_line = bool(keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]) if keys else False
        shift_held = bool(pygame.key.get_mods() & pygame.KMOD_SHIFT)
        pts = ctx.advance_drawing_points(pts, cpos, ctx.brushpaths, ctx.snap_radius(), shift_held, straight_line, fixed_end=fixed_end)
        ctx.redrawing_curve["points"] = pts



def marquee_drag_move(ctx, event):

    if ctx.marquee_select is not None and ctx.tool_mode == "edit" and pygame.mouse.get_pressed()[0]:
        ctx.marquee_select["current"] = ctx.clamp_to_canvas(event.pos)



def bezier_preview_drag_move(ctx, event):

    if ctx.tool_mode == "draw" and ctx.draw_tool == "brush" and ctx.draw_shape == "pen" and ctx.bezier_pen is not None:
        cpos = ctx.clamp_to_canvas(event.pos)
        shift_held = bool(pygame.key.get_mods() & pygame.KMOD_SHIFT)
        if ctx.bezier_pen.get("mouse_down") and ctx.bezier_pen.get("dragging"):
            # Dragging handle: follow cursor (grid snap only), don't object-snap.
            cpos = ctx.snap_world(cpos)
            ctx._bezier_pen_update_drag(cpos)
        else:
            # Preview next node position with object snap.
            sp = ctx.draw_snap_point(cpos, ctx.brushpaths, ctx.snap_radius(), shift_held)
            pos = ctx.snap_world(sp if sp is not None else cpos)
            ctx.bezier_pen["preview_pt"] = pos



def freehand_draw_drag_move(ctx, event):

    if ctx.drawing and ctx.tool_mode == "draw" and ctx.draw_tool == "brush":
        cpos = ctx.clamp_to_canvas(event.pos)
        cpos = ctx.snap_world(cpos)
        shift_held = bool(pygame.key.get_mods() & pygame.KMOD_SHIFT)
        keys = pygame.key.get_pressed()
        straight_line = bool(keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]) if keys else False
        ctx.current_points = ctx.advance_drawing_points(ctx.current_points, cpos, ctx.brushpaths, ctx.snap_radius(), shift_held, straight_line)



def mm_part2(ctx, event):

    for handler in (wave_custom_drag_move, wave_slider_drag_move, color_picker_drag_move, gradient_stop_drag_move, brushpath_redraw_drag_move, marquee_drag_move, bezier_preview_drag_move, freehand_draw_drag_move):

        handler(ctx, event)

    return False
