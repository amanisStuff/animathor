"""effects wave apply."""
import copy, math, pygame
import config as cfg

from models.waves import (
    WAVE_SHAPE_LABELS,
    _get_distortion_styles,
    _remove_distortion_style,
    default_noise_params,
    default_repeat_params,
    default_thickness_params,
    default_wave_params,
)
from models.waves_extra import (
    _custom_smooth_samples,
    _custom_wave_paint,
    _smooth_repeat_points,
    bake_component_distortion,
)


from controllers.panel.wave_hits import _b3_wave_hits, _b3_wave_sliders
from controllers.panel.color_target import _b3_color
def effects_wave_part3_typed(tools, selection, document, ui, state, event, ctx,
                      brushpath_components, get_distortion_style,
                      set_distortion_style, push_undo):
    _matched = False
    if tools.tool_mode == "edit" and selection.selection_submode == "brushpath" and selection.selected_brushpath and selection.selected_brushpath[0] in selection.selected_shapes:
        _matched = True
        _w_hit = False
        wi = int(state.get("wave_active_index", 0) or 0)
        # noise profile selector (flat/custom)
        for key, r in (state.get("noise_profile_rects") or {}).items():
            if r.collidepoint(event.pos):
                si, comp_i = selection.selected_brushpath
                if 0 <= si < len(document.brushpaths):
                    comps = brushpath_components(document.brushpaths[si])
                    if 0 <= comp_i < len(comps):
                        comps[comp_i] = dict(comps[comp_i])
                        w = get_distortion_style(comps[comp_i], wi)
                        if w.get("type") == "noise":
                            w["profile"] = key
                            set_distortion_style(comps[comp_i], w, wi)
                            document.brushpaths[si]["components"] = comps
                            if key == "custom":
                                state["wave_custom_draw"] = True
                                state["wave_custom_finished"] = False
                                state["wave_formula_focus"] = False
                                ui.wave_formula_focus = False
                            else:
                                state["wave_custom_draw"] = False
                                state["wave_custom_finished"] = False
                _w_hit = True
                break
        # noise "apply to" toggles (X/Y/Rotate/Length), combinable
        _w_hit = _b3_wave_hits(ctx, event, _w_hit)
        _w_hit = _b3_wave_sliders(ctx, event, _w_hit)
        _w_hit = _b3_color(ctx, event, _w_hit)
    return _matched



def handle_b_part3(ctx, event):
    s = getattr(ctx, '_app_state', None)
    if s is None:
        from controllers.app_state import AppState
        s = AppState()
        s.tools.tool_mode = getattr(ctx, 'tool_mode', 'draw')
        s.selection.selection_submode = getattr(ctx, 'selection_submode', 'transform')
        s.selection.selected_shapes = getattr(ctx, 'selected_shapes', set())
        s.selection.selected_brushpath = getattr(ctx, 'selected_brushpath', None)
        s.document.brushpaths = getattr(ctx, 'brushpaths', [])
        s.ui.wave_formula_focus = getattr(ctx, 'wave_formula_focus', False)
    return effects_wave_part3_typed(
        s.tools, s.selection, s.document, s.ui, ctx.state, event, ctx,
        ctx._brushpath_components, ctx._get_distortion_style,
        ctx._set_distortion_style, ctx.push_undo,
    )
