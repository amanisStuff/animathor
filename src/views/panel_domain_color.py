"""View: panel_select split parts C/D (SRP)."""
"""View: panel section (split for complexity)."""
from panel_rects import publish_rect  # noqa: E402
from views.panel_sections import clear_rects, clear_section, draw_section_header, is_open  # noqa: E402
import math
import pygame
import config as cfg
from config import *
from views.panel_select_parts import _draw_wave_graph, _value_ramp, _sv_surface, _hue_bar_surface
from controllers.coordinates import clamp
from models.appearance import get_appearance
from models.geometry import (
    color_rgb, color_rgba, get_fill_gradient, get_gradient_stop_color, get_gradient_stops,
    rgb_to_hex, rgb_to_hsv,
)
from models.markers import get_markers, brushpath_is_closed
from models.pattern import get_fill_pattern
from models.brushpaths import WIDTH_PROFILES, _effective_component_style, _segment_endpoint_widths, get_point_width
from views.icons import BUTTON_TIPS, draw_icon, draw_tooltip  # noqa: E402
from views.widgets import (  # noqa: E402
    draw_button, draw_card, draw_color_swatch as draw_swatch, draw_drag_field,
    draw_hue_cursor, draw_picker_cursor, draw_toggle,
    to_screen_rgb,
)

# Cached HSV picker gradients.
_SV_CACHE = {}
_SV_RAMP_CACHE = {}
_HUE_BAR_CACHE = {}


import sys as _sys
import ctypes as _ctypes
try:
    _ctypes.pythonapi.PyFrame_LocalsToFast.argtypes = [_ctypes.py_object, _ctypes.c_int]
    _ctypes.pythonapi.PyFrame_FastToLocals.argtypes = [_ctypes.py_object]
except Exception:
    pass

def _sync_in(c, _f=None):
    f = _f or _sys._getframe(1)
    f.f_locals.update(c.__dict__)
    try:
        _ctypes.pythonapi.PyFrame_LocalsToFast(_ctypes.py_object(f), 0)
    except Exception:
        pass

def _sync_out(c, _f=None):
    f = _f or _sys._getframe(1)
    try:
        _ctypes.pythonapi.PyFrame_FastToLocals(_ctypes.py_object(f))
    except Exception:
        pass
    d = dict(f.f_locals)
    d.pop('c', None)
    c.__dict__.update(d)


BOOL_KEYS = ("bool_union_rect", "bool_intersect_rect", "bool_subtract_rect", "bool_exclude_rect")
_xform_keys = ("xform_x_rect", "xform_y_rect", "xform_w_rect", "xform_h_rect", "xform_r_rect",
               "xform_xm_rect", "xform_xp_rect", "xform_ym_rect", "xform_yp_rect",
               "xform_wm_rect", "xform_wp_rect", "xform_hm_rect", "xform_hp_rect",
               "xform_rm_rect", "xform_rp_rect")
DIST_KEYS = ("distribute_h_rect", "distribute_v_rect")
PATH_KEYS = ("path_close_rect", "path_reverse_rect", "path_add_rect",
             "path_delete_rect", "path_smooth_rect", "path_corner_rect", "path_expand_rect")
APPEAR_KEYS = ("obj_opacity_rect", "shadow_toggle_rect", "shadow_blur_minus_rect", "shadow_blur_plus_rect")


def render_no_selection_state(screen, font_small, state, x, y, _button=None):
    """Explicit-contract render for empty selection state."""
    info = font_small.render("Select a brushpath", True, MUTED_COLOR)
    screen.blit(info, (x, y)); y += 28
    # Keep the Fill tab clickable without a selection: the user can switch the
    # color target to fill mode even though there is no shape to fill yet.
    tab_w = (PANEL_W - 40 - MIN_ELEMENT_SPACING) // 2
    tab_fill = pygame.Rect(x, y, tab_w, 26)
    publish_rect(state, "tab_fill_rect", tab_fill)
    if _button is not None:
        _button(tab_fill, "Fill", active=state.get("color_target") == "fill")
    # Reserve the tab's row before the caller draws help text; otherwise the
    # help lines are rendered on top of the tab.
    y += 26 + MIN_ELEMENT_SPACING
    publish_rect(state, "tab_stroke_rect", pygame.Rect(0,0,0,0))
    publish_rect(state, "sv_rect", pygame.Rect(0,0,0,0))
    publish_rect(state, "hue_rect", pygame.Rect(0,0,0,0))
    publish_rect(state, "nofill_rect", pygame.Rect(0,0,0,0))
    publish_rect(state, "alpha_rect", pygame.Rect(0,0,0,0))
    publish_rect(state, "width_profile_rects", {})
    for i in range(len(state["stroke_swatch_rects"])): state["stroke_swatch_rects"][i] = pygame.Rect(0,0,0,0)
    for i in range(len(state["fill_swatch_rects"])): state["fill_swatch_rects"][i] = pygame.Rect(0,0,0,0)
    return y


def _part_c(c):
    """Compat ctx-bag wrapper; core logic lives in render_no_selection_state."""
    if c.sel_count == 0:
        c.y = render_no_selection_state(c.screen, c.fonts[1], c.state, c.x, c.y, getattr(c, "_button", None))
        return
    _part_c2(c)


def render_color_section(screen, fonts, mouse_pos, state, x, y, _button, _queue_tip, help_lines,
                     sel_brushpaths, sel_count, submode, sel_brushpath):
    """Explicit-contract render for color/style section (core of _part_c2)."""
    font, font_small, font_title = fonts


    brushpath = sel_brushpath if sel_brushpath is not None else state.get("selected_obj")
    if sel_count > 1:
        screen.blit(font_small.render(f"Multiple selected ({sel_count})", True, MUTED_COLOR), (x, y)); y += 20

    comp_style_target = None
    point_style_target = None
    if submode == "brushpath" and sel_count == 1 and state.get("selected_brushpath") and brushpath is not None:
        scv = state.get("selected_brushpath")
        if scv and scv[0] in sel_brushpaths:
            comp_style_target = scv[1]
    if submode == "nodes" and sel_count == 1 and brushpath is not None:
        sp = state.get("selected_point")
        if sp and sp[1] in ("p0", "p3"):
            point_style_target = sp  # (seg_i, node_name)
    shape_style_enabled = (submode == "transform")
    component_brushpath_enabled = (comp_style_target is not None)
    point_width_enabled = (point_style_target is not None)
    width_enabled = shape_style_enabled or component_brushpath_enabled or point_width_enabled
    stroke_color_enabled = shape_style_enabled or component_brushpath_enabled
    fill_enabled = shape_style_enabled
    if component_brushpath_enabled and state.get("color_target") == "fill":
        # fill can't apply to individual curve brushpath
        state["color_target"] = "stroke"
    color_target = state.get("color_target", "stroke")
    state["style_controls_enabled"] = shape_style_enabled  # shape-level color picker (fill etc.)

    # effective values for display/controls
    eff_sw = brushpath.get("stroke_width", 3.0) if brushpath else 3.0
    eff_sc = brushpath.get("stroke_color", (0.1, 0.1, 0.15)) if brushpath else (0.1, 0.1, 0.15)
    if component_brushpath_enabled and brushpath is not None:
        eff_sc, eff_sw = _effective_component_style(brushpath, comp_style_target)
    elif point_width_enabled and brushpath is not None:
        seg_i, an = point_style_target
        pw = get_point_width(brushpath, seg_i, an)
        if pw is None:
            # fallback to segment endpoint/component width
            ws, we = _segment_endpoint_widths(brushpath, seg_i)
            pw = ws if an == "p0" else we
        eff_sw = float(pw)
    state["point_style_target"] = point_style_target if point_width_enabled else None

    # Brushpath width: drag the field horizontally to scrub the value.
    wslider = state["width_slider"]
    wslider.track.topleft = (x, y)
    wslider.track.width = PANEL_W - 40
    wslider.value = int(round(clamp(eff_sw, wslider.min_v, wslider.max_v)))
    wslider.label = "Stroke width"
    wslider.enabled = width_enabled
    wslider.draw(screen, font_small, mouse_pos)
    y += DRAG_FIELD_H + MIN_ELEMENT_SPACING
    _algo = brushpath.get("algorithm", "fit") if brushpath else "fit"
    algo_label = next((lbl for k, lbl in TRACE_ALGORITHMS if k == _algo), _algo)
    if sel_count == 1:
        screen.blit(font_small.render(f"Tracing: {algo_label}", True, MUTED_COLOR), (x, y)); y += 20
    else:
        y += MIN_ELEMENT_SPACING

    # Variable-width, cap/join/dash and marker options live behind one header.
    _brushpath_open = False
    if shape_style_enabled and brushpath is not None:
        y, _brushpath_open = draw_section_header(
            screen, font_small, mouse_pos, state, x, y,
            "selection_brushpath", "Stroke style", width=PANEL_W - 40)
    else:
        clear_section(state, "selection_brushpath")

    # Width profile / taper (variable width along path), shape-level.
    for _k in ("width_profile_prev_rect", "width_profile_next_rect"):
        state.setdefault(_k, pygame.Rect(0, 0, 0, 0))
    if _brushpath_open and shape_style_enabled and brushpath is not None and 'WIDTH_PROFILES' in globals():
        profiles = [p for p in WIDTH_PROFILES]
        labels = {
            "uniform": "Uniform",
            "taper_in": "Taper in",
            "taper_out": "Taper out",
            "taper_both": "Taper both",
            "pressure": "Pressure",
        }
        cur_prof = brushpath.get("width_profile")
        if cur_prof not in profiles:
            cur_prof = "uniform" if not brushpath.get("point_widths") else "uniform"
        screen.blit(font_small.render("Width profile", True, MUTED_COLOR), (x, y + 4))
        btn_w = 28
        vx = x + 92
        vw = PANEL_W - 40 - 92 - btn_w * 2 - MIN_ELEMENT_SPACING * 2
        pr = pygame.Rect(vx, y, btn_w, 24)
        vr = pygame.Rect(vx + btn_w + MIN_ELEMENT_SPACING, y, vw, 24)
        nr = pygame.Rect(vr.right + MIN_ELEMENT_SPACING, y, btn_w, 24)
        publish_rect(state, "width_profile_prev_rect", pr)
        publish_rect(state, "width_profile_next_rect", nr)
        _button(pr, "<", font_=font_small)
        _button(vr, labels.get(cur_prof, str(cur_prof)))
        _button(nr, ">", font_=font_small)
        y += 24 + MIN_ELEMENT_SPACING
    else:
        publish_rect(state, "width_profile_prev_rect", pygame.Rect(0, 0, 0, 0))
        publish_rect(state, "width_profile_next_rect", pygame.Rect(0, 0, 0, 0))

    # Cap / join / dash / miter: all shape-level brushpath styling.
    STYLE_STEP_KEYS = ("cap_prev_rect", "cap_next_rect", "join_prev_rect", "join_next_rect",
                       "dash_prev_rect", "dash_next_rect")
    for _k in STYLE_STEP_KEYS:
        state.setdefault(_k, pygame.Rect(0, 0, 0, 0))
    if _brushpath_open and shape_style_enabled and brushpath is not None:
        cap_now = brushpath.get("line_cap", "round")
        join_now = brushpath.get("line_join", "round")
        dash_now = brushpath.get("dash") or "solid"
        def _style_stepper(label, value, prev_key, next_key):
            nonlocal y
            screen.blit(font_small.render(label, True, MUTED_COLOR), (x, y + 4))
            btn_w = 28
            vx = x + 52
            vw = PANEL_W - 40 - 52 - btn_w * 2 - MIN_ELEMENT_SPACING * 2
            pr = pygame.Rect(vx, y, btn_w, 24)
            vr = pygame.Rect(vx + btn_w + MIN_ELEMENT_SPACING, y, vw, 24)
            nr = pygame.Rect(vr.right + MIN_ELEMENT_SPACING, y, btn_w, 24)
            state[prev_key] = pr; state[next_key] = nr
            _button(pr, "<", font_=font_small)
            _button(vr, value)
            _button(nr, ">", font_=font_small)
            y += 24 + MIN_ELEMENT_SPACING
        _style_stepper("Cap", str(cap_now).title(), "cap_prev_rect", "cap_next_rect")
        _style_stepper("Join", str(join_now).title(), "join_prev_rect", "join_next_rect")
        _style_stepper("Dash", str(dash_now).title(), "dash_prev_rect", "dash_next_rect")
        if join_now == "miter":
            screen.blit(font_small.render(
                f"Miter limit: {float(brushpath.get('miter_limit', 10.0)):g}",
                True, MUTED_COLOR), (x, y)); y += 18
    else:
        for _k in STYLE_STEP_KEYS:
            state[_k] = pygame.Rect(0, 0, 0, 0)

    # Arrowheads / end markers (open paths only).
    for _k in ("marker_start_rect", "marker_end_rect"):
        state.setdefault(_k, pygame.Rect(0, 0, 0, 0))
    if _brushpath_open and shape_style_enabled and brushpath is not None:
        _mk = get_markers(brushpath) if 'get_markers' in globals() else {"start": "none", "end": "none"}
        screen.blit(font_small.render("Markers", True, TEXT_COLOR), (x, y)); y += 18
        _mgap = MIN_ELEMENT_SPACING
        _mbw = (PANEL_W - 40 - _mgap) // 2
        _sr = pygame.Rect(x, y, _mbw, 24)
        _er = pygame.Rect(x + _mbw + _mgap, y, _mbw, 24)
        publish_rect(state, "marker_start_rect", _sr)
        publish_rect(state, "marker_end_rect", _er)
        open_start = (state.get("marker_dropdown") == "start")
        open_end = (state.get("marker_dropdown") == "end")
        _button(_sr, "Start: " + str(_mk["start"]).replace("_", " ").title(),
                active=open_start, show_caret=True)
        _button(_er, "End: " + str(_mk["end"]).replace("_", " ").title(),
                active=open_end, show_caret=True)
        y += 24 + MIN_ELEMENT_SPACING
        if brushpath_is_closed(brushpath):
            hint = font_small.render("Closed paths have no marker ends", True, MUTED_COLOR)
            screen.blit(hint, (x, y)); y += 18
    else:
        publish_rect(state, "marker_start_rect", pygame.Rect(0, 0, 0, 0))
        publish_rect(state, "marker_end_rect", pygame.Rect(0, 0, 0, 0))

    # Appearance: object opacity and drop shadow.
    APPEAR_KEYS = ("obj_opacity_rect", "shadow_toggle_rect",
                   "shadow_blur_minus_rect", "shadow_blur_plus_rect")
    for _k in APPEAR_KEYS:
        state.setdefault(_k, pygame.Rect(0, 0, 0, 0))
    _appear_open = False
    if shape_style_enabled and brushpath is not None:
        y, _appear_open = draw_section_header(
            screen, font_small, mouse_pos, state, x, y,
            "selection_appearance", "Appearance", width=PANEL_W - 40)
    else:
        clear_section(state, "selection_appearance")
    if _appear_open and shape_style_enabled and brushpath is not None:
        _app = get_appearance(brushpath)
        # Object opacity: draggable numeric field, not a click-to-jump bar.
        op_rect = pygame.Rect(x, y, PANEL_W - 40, DRAG_FIELD_H)
        publish_rect(state, "obj_opacity_rect", op_rect)
        draw_drag_field(
            screen, op_rect, clamp(_app["opacity"], 0.0, 1.0), 0.0, 1.0,
            f"{int(round(_app['opacity'] * 100))}%", font_small,
            mouse_pos=mouse_pos, label="Opacity",
        )
        y += DRAG_FIELD_H + MIN_ELEMENT_SPACING
        # Drop shadow toggle + blur stepper.
        sh_on = _app["shadow"] is not None
        sh_r = pygame.Rect(x, y, PANEL_W - 40, 24)
        publish_rect(state, "shadow_toggle_rect", sh_r)
        _button(sh_r, "Shadow: ON" if sh_on else "Shadow: OFF", active=sh_on)
        _queue_tip(sh_r, None, "Toggle drop shadow")
        y += 24 + MIN_ELEMENT_SPACING
        if sh_on:
            blur_val = int(round(float(_app["shadow"].get("blur", 4.0))))
            screen.blit(font_small.render(f"Shadow blur {blur_val}px", True, MUTED_COLOR),
                        (x, y)); y += 16
            bmw = (PANEL_W - 40 - MIN_ELEMENT_SPACING) // 2
            minus_r = pygame.Rect(x, y, bmw, 22)
            plus_r = pygame.Rect(x + bmw + MIN_ELEMENT_SPACING, y, bmw, 22)
            publish_rect(state, "shadow_blur_minus_rect", minus_r)
            publish_rect(state, "shadow_blur_plus_rect", plus_r)
            _button(minus_r, "- Blur")
            _button(plus_r, "+ Blur")
            # Reserve the stepper row: the next section draws its "Color" header
            # at y, which otherwise lands on top of these two buttons.
            y += 22 + MIN_ELEMENT_SPACING
    else:
        for _k in APPEAR_KEYS:
            state[_k] = pygame.Rect(0, 0, 0, 0)

    return {
        "y": y,
        "brushpath": brushpath,
        "eff_sc": eff_sc,
        "eff_sw": eff_sw,
        "component_brushpath_enabled": component_brushpath_enabled,
        "point_width_enabled": point_width_enabled,
        "width_enabled": width_enabled,
        "shape_style_enabled": shape_style_enabled,
        "stroke_color_enabled": stroke_color_enabled,
        "fill_enabled": fill_enabled,
        "color_target": color_target,
        "has_fill_now": False,
        "comp_style_target": comp_style_target,
        "point_style_target": point_style_target,
        "fill_pat": locals().get("fill_pat"),
        "fill_grad": locals().get("fill_grad"),
        "cur_color": locals().get("cur_color"),
        "display_color": locals().get("display_color"),
        "fill_color": locals().get("fill_color"),
    }


def _part_c2(c):
    """Compat ctx-bag wrapper; core logic lives in render_color_section."""
    _sync_in(c)
    out = render_color_section(
        c.screen, c.fonts, c.mouse_pos, c.state, c.x, c.y, c._button, c._queue_tip, c.help_lines,
        c.sel_brushpaths, c.sel_count, c.submode, c.sel_brushpath,
    )
    if isinstance(out, dict):
        for k, v in out.items():
            setattr(c, k, v)
    _sync_out(c)
    if isinstance(out, dict):
        for k, v in out.items():
            setattr(c, k, v)
    # Brushpath mode keeps the picker folded by default so wave parameters are
    # immediately visible; transform mode keeps it open for quick restyling.
    _color_key = "curve_color" if c.submode == "brushpath" else "selection_color"
    c.y, _color_open = draw_section_header(
        c.screen, c.fonts[1], c.mouse_pos, c.state, c.x, c.y,
        _color_key, "Color", width=PANEL_W - 40)
    if _color_open:
        _part_c2_mid(c)
    # preserve mid-computed values across frame sync
    _mid_keys = (
        'fill_pat', 'fill_grad', 'cur_color', 'display_color', 'fill_color',
        'has_fill_now', 'ph', 'ps', 'pv', 'h', 's', 'vcol',
        'stroke_color_enabled', 'fill_enabled', 'component_brushpath_enabled',
        'point_width_enabled', 'width_enabled', 'shape_style_enabled',
        'color_target', 'comp_style_target', 'point_style_target',
        'brushpath', 'eff_sc', 'eff_sw',
    )
    _mid_vals = {k: getattr(c, k, None) for k in _mid_keys}
    _sync_in(c)
    _sync_out(c)
    for k, v in _mid_vals.items():
        if v is not None:
            setattr(c, k, v)
    if _color_open:
        from views.panel_select_parts_c2 import _part_c2_tail
        _part_c2_tail(c)
        _sync_in(c)
        _sync_out(c)
    else:
        # The tail (SV/hue picker, swatches, stats) belongs to the Color group
        # too, so clear every rect it can publish when the group is folded.
        clear_rects(c.state, (
            "tab_stroke_rect", "tab_fill_rect", "nofill_rect",
            "fill_type_prev_rect", "fill_type_next_rect",
            "fill_stop_rects", "fill_stop_add_rect", "fill_stop_remove_rect",
            "fill_stop_pos_rect",
            "pattern_type_rect", "pattern_size_minus_rect", "pattern_size_plus_rect",
            "sv_rect", "hue_rect", "alpha_rect",
            "stroke_swatch_rects", "fill_swatch_rects",
        ))

def render_color_picker_section(screen, fonts, mouse_pos, state, x, y, _button, _queue_tip, help_lines,
                                sel_brushpaths, sel_count, submode, sel_brushpath,
                                stroke_color_enabled=True, fill_enabled=True,
                                component_brushpath_enabled=False, point_width_enabled=False,
                                width_enabled=False, shape_style_enabled=True,
                                color_target='stroke', has_fill_now=False,
                                comp_style_target=None, point_style_target=None,
                                brushpath=None, eff_sc=None, eff_sw=None):
    """Explicit-contract render for color picker section."""
    font, font_small, font_title = fonts

    if submode == "nodes":
            if point_width_enabled:
                screen.blit(font_small.render("Stroke width applies to the selected node (segments between nodes)", True, MUTED_COLOR), (x, y)); y += 18
            else:
                screen.blit(font_small.render("Select a node to set its stroke width", True, MUTED_COLOR), (x, y)); y += 18
    elif submode == "brushpath" and not component_brushpath_enabled:
            screen.blit(font_small.render("Select a curve to edit its brushpath", True, MUTED_COLOR), (x, y)); y += 18
    elif submode == "brushpath" and component_brushpath_enabled:
            screen.blit(font_small.render("Stroke applies to the selected brushpath", True, MUTED_COLOR), (x, y)); y += 18

    # --- Modern color picker (grouped under the collapsible Color header) ---
    # target tabs
    tab_w = (PANEL_W - 40 - MIN_ELEMENT_SPACING) // 2
    tab_stroke = pygame.Rect(x, y, tab_w, 26)
    tab_fill = pygame.Rect(x + tab_w + MIN_ELEMENT_SPACING, y, tab_w, 26)
    publish_rect(state, "tab_stroke_rect", tab_stroke if stroke_color_enabled else pygame.Rect(0,0,0,0))
    publish_rect(state, "tab_fill_rect", tab_fill if fill_enabled else pygame.Rect(0,0,0,0))
    for rect, label, key in ((tab_stroke, "Stroke", "stroke"), (tab_fill, "Fill", "fill")):
            enabled_tab = stroke_color_enabled if key == "stroke" else fill_enabled
            active = (color_target == key) and enabled_tab
            _button(rect, label, active=active, enabled=enabled_tab)
    y += 26 + MIN_ELEMENT_SPACING

    # current color for target
    fill_grad = None
    fill_pat = None
    fill_grad_stop = int(state.get("fill_gradient_stop", 0) or 0)
    if color_target == "stroke":
            cur_color = eff_sc if stroke_color_enabled else (brushpath.get("stroke_color", (0.1, 0.1, 0.15)) if brushpath else (0.1,0.1,0.15))
            cur_color = cur_color or (0.1, 0.1, 0.15)
            display_color = cur_color
    else:
            fill_grad = get_fill_gradient(brushpath) if (brushpath is not None and 'get_fill_gradient' in globals()) else (brushpath.get("fill_gradient") if isinstance(brushpath, dict) and isinstance(brushpath.get("fill_gradient"), dict) and brushpath.get("fill_gradient", {}).get("type") in ("linear","radial") else None)
            fill_pat = get_fill_pattern(brushpath) if (brushpath is not None and 'get_fill_pattern' in globals()) else (brushpath.get("fill_pattern") if isinstance(brushpath, dict) else None)
            if fill_grad is not None:
                stops_n = 0
                try:
                    if 'get_gradient_stops' in globals() and callable(globals().get('get_gradient_stops')):
                        stops_n = len(get_gradient_stops(fill_grad) or [])
                    else:
                        stops_n = len(fill_grad.get("stops") or [])
                except Exception:
                    stops_n = len(fill_grad.get("stops") or [])
                if stops_n <= 0:
                    fill_grad_stop = 0
                else:
                    fill_grad_stop = max(0, min(fill_grad_stop, stops_n - 1))
                state["fill_gradient_stop"] = fill_grad_stop
                cur_color = get_gradient_stop_color(fill_grad, fill_grad_stop) if 'get_gradient_stop_color' in globals() else (1.0,1.0,1.0,1.0)
            else:
                cur_color = brushpath.get("fill_color", None) if brushpath else None
            display_color = cur_color if cur_color is not None else (1.0, 1.0, 1.0)
    h, s, vcol = rgb_to_hsv(*display_color)
    # keep picker state in sync if not dragging
    if not state.get("picker_drag_sv") and not state.get("picker_drag_hue"):
            state["picker_h"] = h
            state["picker_s"] = s
            state["picker_v"] = vcol
    ph = state.get("picker_h", h)
    ps = state.get("picker_s", s)
    pv = state.get("picker_v", vcol)

    # preview + hex + no-fill
    preview = pygame.Rect(x, y, 34, 34)
    pygame.draw.rect(screen, SURFACE, preview, border_radius=RADIUS_MD)
    inner = preview.inflate(-6, -6)
    has_fill_now = (cur_color is not None) or (color_target == "fill" and (fill_grad is not None or fill_pat is not None))
    if color_target == "fill" and not has_fill_now:
            pygame.draw.rect(screen, SURFACE_SUBTLE, inner, border_radius=RADIUS_SM)
            pygame.draw.line(screen, NO_SWATCH_COLOR, inner.topleft, inner.bottomright, BORDER_WIDTH_ACTIVE)
            hex_txt = "None"
    else:
            if color_target == "fill" and fill_pat is not None:
                # pattern preview: striped thumbnail in the pattern colours
                pg = fill_pat.get("fg") or (0.2, 0.3, 0.5, 1.0)
                pbg = fill_pat.get("bg")
                if pbg:
                    pygame.draw.rect(screen, to_screen_rgb(pbg), inner, border_radius=RADIUS_SM)
                else:
                    pygame.draw.rect(screen, SURFACE_SUBTLE, inner, border_radius=RADIUS_SM)
                fg_screen = to_screen_rgb(pg)
                for off in range(-inner.h, inner.w, 8):
                    pygame.draw.line(screen, fg_screen,
                                     (inner.x + off, inner.bottom - 1),
                                     (inner.x + off + inner.h, inner.y), 2)
            elif color_target == "fill" and fill_grad is not None:
                # gradient preview (multi-stop)
                stops = get_gradient_stops(fill_grad) if 'get_gradient_stops' in globals() else (fill_grad.get("stops") or [])
                for ix in range(inner.w):
                    t = ix / max(1, inner.w - 1)
                    sc = (0.0, 0.0, 0.0, 1.0)
                    try:
                        ordered = sorted(stops, key=lambda s: float((s or {}).get("pos", 0.0))) if stops else []
                        if not ordered:
                            sc = (0.0, 0.0, 0.0, 1.0)
                        elif t <= float(ordered[0].get("pos", 0.0)):
                            sc = color_rgba(ordered[0].get("color"), (0, 0, 0, 1))
                        elif t >= float(ordered[-1].get("pos", 1.0)):
                            sc = color_rgba(ordered[-1].get("color"), (1, 1, 1, 1))
                        else:
                            sc = color_rgba(ordered[-1].get("color"), (1, 1, 1, 1))
                            for a, b in zip(ordered, ordered[1:]):
                                pa = float(a.get("pos", 0.0)); pb = float(b.get("pos", 1.0))
                                if pa <= t <= pb:
                                    lt = 0.0 if pb - pa <= 1e-9 else (t - pa) / (pb - pa)
                                    ca = color_rgba(a.get("color"), (0, 0, 0, 1))
                                    cb = color_rgba(b.get("color"), (1, 1, 1, 1))
                                    sc = tuple(ca[k] + (cb[k] - ca[k]) * lt for k in range(4))
                                    break
                    except Exception:
                        sc = (0.0, 0.0, 0.0, 1.0)
                    a = float(sc[3]) if len(sc) >= 4 else 1.0
                    bgv = 235 if (ix // 6) % 2 == 0 else 210
                    r = int((sc[0] * a + (bgv / 255.0) * (1 - a)) * 255)
                    g = int((sc[1] * a + (bgv / 255.0) * (1 - a)) * 255)
                    b = int((sc[2] * a + (bgv / 255.0) * (1 - a)) * 255)
                    pygame.draw.line(screen, (r, g, b), (inner.x + ix, inner.y), (inner.x + ix, inner.bottom - 1))
            else:
                rgb_show = to_screen_rgb(color_rgb(display_color))
                pygame.draw.rect(screen, rgb_show, inner, border_radius=RADIUS_SM)
            hex_txt = rgb_to_hex(display_color)
    pygame.draw.rect(screen, BUTTON_BORDER, preview, 1, border_radius=RADIUS_MD)
    screen.blit(font_small.render(hex_txt, True, TEXT_COLOR), (x + 42, y + 9))

    return {
        "y": y,
        "fill_pat": fill_pat,
        "fill_grad": fill_grad,
        "cur_color": cur_color,
        "display_color": display_color,
        "fill_color": locals().get("fill_color"),
        "has_fill_now": has_fill_now,
        "ph": ph, "ps": ps, "pv": pv,
        "h": h, "s": s, "vcol": vcol,
    }


def _part_c2_mid(c):
    """Compat ctx-bag wrapper; core logic lives in render_color_picker_section."""
    out = render_color_picker_section(
        c.screen, c.fonts, c.mouse_pos, c.state, c.x, c.y, c._button, c._queue_tip, c.help_lines,
        c.sel_brushpaths, c.sel_count, c.submode, c.sel_brushpath,
        getattr(c, 'stroke_color_enabled', True), getattr(c, 'fill_enabled', True),
        getattr(c, 'component_brushpath_enabled', False), getattr(c, 'point_width_enabled', False),
        getattr(c, 'width_enabled', False), getattr(c, 'shape_style_enabled', True),
        getattr(c, 'color_target', 'stroke'), getattr(c, 'has_fill_now', False),
        getattr(c, 'comp_style_target', None), getattr(c, 'point_style_target', None),
        getattr(c, 'brushpath', None), getattr(c, 'eff_sc', None), getattr(c, 'eff_sw', None),
    )
    if isinstance(out, dict):
        for k, v in out.items():
            setattr(c, k, v)



def render_help_lines(state, sel_count, submode):
    """Explicit-contract help lines for selection panel."""
    if state.get("redrawing_curve"):
        return [
            "Draw to redraw selected brushpath.",
            "Start/end stay fixed.",
            "Release mouse to replace the brushpath.",
        ]
    if sel_count == 0:
        return [
            "Click brushpath to select.",
            "Shift+click: multi-select.",
            "N: cycle Transform/Nodes/Curve.",
            "Shortcuts: Ctrl+Z/Ctrl+Y, C, Esc",
        ]
    if sel_count > 1:
        return [
            f"{sel_count} shapes selected.",
            "Shift+click: toggle selection.",
            "Drag/handles: move or transform.",
            "N: cycle Transform/Nodes/Curve.",
            "Delete: remove selected.",
        ]
    if submode == "transform":
        return [
            "Drag inside box to move.",
            "Drag handles to scale/rotate.",
            "N: cycle Transform/Nodes/Curve.",
            "Delete: remove selected.",
        ]
    if submode == "nodes":
        return [
            "Drag nodes and inner controls to edit.",
            "Smooth joins mirror inner controls.",
            "N: cycle Transform/Nodes/Curve.",
            "Delete: remove selected.",
        ]
    return [
        "Click a curve/component to select.",
        "Shift+click to select multiple curves.",
        "Select multiple curves, then use Join.",
        "Redraw/Split edit the active curve.",
        "N: cycle Transform/Nodes/Curve.",
    ]


def _part_d(c):
    """Compat ctx-bag wrapper; core logic lives in render_help_lines."""
    _sync_in(c)
    c.help_lines = render_help_lines(c.state, c.sel_count, c.submode)
    _sync_out(c)