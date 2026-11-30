"""MVC View package: rendering, panel, toolbar, widgets, menu."""

from views import widgets, icons, toolbar, canvas, canvas_extra, canvas_extra2, canvas_extra3, panel, menu, dialogs  # noqa: F401

_PLUMBING = {'_m', '_n', '_mod', '_name', '_SUBS', '_PLUMBING', 'cfg', 'math', 'copy', 'pygame', 'cairo', '_models', '_views', '_m_geometry', '_m_brushpaths', '_m_waves', '_v_canvas', '_v_canvas_extra', '_v_canvas_extra2', '_v_canvas_extra3', 'geometry', 'brushpaths', 'waves', 'interaction', 'canvas', 'canvas_extra', 'canvas_extra2', 'canvas_extra3', 'panel', 'toolbar', 'widgets', 'icons', 'menu', 'dialogs', 'app_controller', 'coordinates'}
_SUBS = (widgets, icons, toolbar, canvas, canvas_extra, canvas_extra2, canvas_extra3, panel, menu, dialogs)
for _m in _SUBS:
    for _n in dir(_m):
        if _n.startswith('__') or _n in _PLUMBING:
            continue
        globals()[_n] = getattr(_m, _n)
# cross-populate submodules with all view+model names
import models as _models
for _m in _SUBS:
    for _src in (_models,):
        for _n in dir(_src):
            if _n.startswith('__') or _n in _PLUMBING:
                continue
            _m.__dict__.setdefault(_n, getattr(_src, _n))
    for _n, _v in list(globals().items()):
        if _n.startswith('__') or _n in _PLUMBING:
            continue
        _m.__dict__.setdefault(_n, _v)
