"""Controller: shape-state/library helpers (extracted from app_controller for SRP)."""
import copy

from models.geometry import combined_bbox
from models.brushpaths import translate_brushpath


def _brushpath_kind_label(brushpath):
    """Short human-readable kind for a brushpath, used in the layer list."""
    if not isinstance(brushpath, dict):
        return "Path"
    if brushpath.get("is_group"):
        return "Group"
    if brushpath.get("shape_kind"):
        return str(brushpath["shape_kind"]).capitalize()
    if brushpath.get("text"):
        return "Text"
    if brushpath.get("fill_color") is not None and brushpath.get("stroke_width", 3.0) == 0:
        return "Shape"
    return "Path"


def _capture_shape_state(brushpaths, sel, shape_states, counter):
    """Save the selected brushpaths as a new shape state in the library.

    Geometry is normalized to the selection bbox top-left so instances can be
    placed by translation alone. Returns ``(state_id, next_counter)``.
    """
    counter = int(counter) + 1
    sid = f"shape{counter}"
    def_brushpaths = []
    idxs = [i for i in sel if 0 <= i < len(brushpaths) and isinstance(brushpaths[i], dict)]
    for i in idxs:
        st = copy.deepcopy(brushpaths[i])
        for k in ("symbol_id", "symbol_is_master", "symbol_instance_id",
                  "shape_state_id", "shape_state_is_master", "shape_state_instance_id"):
            st.pop(k, None)
        def_brushpaths.append(st)
    bb = combined_bbox(brushpaths, idxs) if idxs else None
    ox, oy = (float(bb[0]), float(bb[1])) if bb else (0.0, 0.0)
    norm_def = []
    for st in def_brushpaths:
        norm_def.append(translate_brushpath(st, -ox, -oy))
    shape_states[sid] = {"name": f"Shape State {counter}", "brushpaths": norm_def, "origin": [ox, oy]}
    for i in idxs:
        brushpaths[i]["shape_state_id"] = sid
        brushpaths[i]["shape_state_is_master"] = True
        brushpaths[i]["shape_state_instance_id"] = f"{sid}:master"
    return sid, counter


def _insert_shape_state(brushpaths, shape_states, counter, sel):
    """Insert a library shape state as new asset brushpaths. Returns ``(indices, counter)``."""
    sid = None
    for i in sorted(sel):
        if 0 <= i < len(brushpaths) and isinstance(brushpaths[i], dict) and brushpaths[i].get("shape_state_id"):
            sid = brushpaths[i].get("shape_state_id")
            break
    if sid is None and shape_states:
        sid = list(shape_states.keys())[-1]
    sdef = shape_states.get(sid) if sid else None
    def_brushpaths = (sdef or {}).get("brushpaths") if isinstance(sdef, dict) else None
    indices = []
    if not (sid and isinstance(def_brushpaths, list) and def_brushpaths):
        return indices, counter
    counter = int(counter) + 1
    inst_id = f"{sid}:i{counter}"
    base = len(brushpaths)
    offx = offy = 24.0
    idxs = [i for i in sel if 0 <= i < len(brushpaths)]
    if idxs:
        bb = combined_bbox(brushpaths, idxs)
        if bb:
            offx = (bb[2] - bb[0]) * 0.2 + 24.0
            offy = (bb[3] - bb[1]) * 0.2 + 24.0
    origin = sdef.get("origin") if isinstance(sdef, dict) else None
    try:
        ox = float(origin[0]) if isinstance(origin, (list, tuple)) and len(origin) > 0 else 0.0
        oy = float(origin[1]) if isinstance(origin, (list, tuple)) and len(origin) > 1 else 0.0
    except Exception:
        ox = oy = 0.0
    for st in copy.deepcopy(def_brushpaths):
        if not isinstance(st, dict):
            continue
        nst = translate_brushpath(st, ox + offx, oy + offy)
        nst["shape_state_id"] = sid
        nst["shape_state_is_master"] = False
        nst["shape_state_instance_id"] = inst_id
        brushpaths.append(nst)
        indices.append(base)
        base += 1
    return indices, counter


def _delete_shape_state(shape_states, sid, brushpaths):
    """Remove a library state and detach brushpaths that reference it."""
    if sid and sid in shape_states:
        del shape_states[sid]
    touched = False
    for i in range(len(brushpaths)):
        st = brushpaths[i]
        if isinstance(st, dict) and st.get("shape_state_id") == sid:
            for k in ("shape_state_id", "shape_state_is_master", "shape_state_instance_id"):
                st.pop(k, None)
            touched = True
    return touched
