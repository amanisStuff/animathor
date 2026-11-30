"""Model: brushpath data structures and operations."""

import math

from bezier import brushpath_to_beziers, fit_single_cubic_bezier, cubic_bezier_point, cubic_bezier_derivative

import models.geometry as _dep
_PLUMBING = {'_m', '_n', '_mod', '_name', 'cfg', 'math', 'copy', 'pygame', 'cairo', '_models', '_views', '_m_geometry', '_m_brushpaths', '_m_waves', '_v_canvas', 'geometry', 'brushpaths', 'waves', 'interaction', 'canvas', 'panel', 'toolbar', 'widgets', 'dialogs', 'app_controller', 'coordinates'}
for _n in dir(_dep):
    if _n.startswith('__') or _n in _PLUMBING:
        continue
    globals().setdefault(_n, getattr(_dep, _n))



_INNER_EPS = 1e-9


def _normalize_angle(angle_rad):
    """Normalize radians to (-pi, pi] so polar controls compare consistently."""
    value = (float(angle_rad) + math.pi) % (2.0 * math.pi) - math.pi
    if value <= -math.pi:
        value += 2.0 * math.pi
    return value


def _seg_points(seg):
    """Return the four point tuples for a cubic segment, including flat legacy form."""
    if seg is None:
        return None
    try:
        if len(seg) == 8 and all(isinstance(v, (int, float)) for v in seg):
            return tuple((float(seg[i]), float(seg[i + 1])) for i in range(0, 8, 2))
        if len(seg) == 4:
            return tuple((float(pt[0]), float(pt[1])) for pt in seg)
    except (TypeError, ValueError, IndexError):
        return None
    return None


def _polar_from_point(owner, handle):
    """Return ``(angle_rad, length)`` for an inner control relative to its owner."""
    dx = float(handle[0]) - float(owner[0])
    dy = float(handle[1]) - float(owner[1])
    length = math.hypot(dx, dy)
    if length <= _INNER_EPS:
        return (0.0, 0.0)
    return (_normalize_angle(math.atan2(dy, dx)), length)


def _point_from_polar(owner, polar):
    """Convert a relative ``(angle_rad, length)`` inner control to an absolute point."""
    if polar is None:
        return (float(owner[0]), float(owner[1]))
    angle = float(polar[0])
    length = float(polar[1])
    if length <= _INNER_EPS:
        return (float(owner[0]), float(owner[1]))
    return (
        float(owner[0]) + length * math.cos(angle),
        float(owner[1]) + length * math.sin(angle),
    )


def _opposite_polar(polar):
    """Mirror an inner control by equal length and opposite angle."""
    angle, length = float(polar[0]), float(polar[1])
    if length <= _INNER_EPS:
        return (0.0, 0.0)
    return (_normalize_angle(angle + math.pi), length)


def _polar_value(value):
    if value is None:
        return None
    try:
        return (float(value[0]), float(value[1]))
    except (TypeError, ValueError, IndexError):
        return None


def _normalize_inner_controls(inner_controls):
    records = []
    for record in inner_controls or []:
        if isinstance(record, dict):
            c1 = _polar_value(record.get("c1"))
            c2 = _polar_value(record.get("c2"))
        else:
            c1 = c2 = None
        records.append({
            "c1": c1 if c1 is not None else (0.0, 0.0),
            "c2": c2 if c2 is not None else (0.0, 0.0),
        })
    return records


def _controls_from_segs(segs):
    """Derive canonical polar inner controls from the absolute compatibility view."""
    records = []
    for seg in segs or []:
        points = _seg_points(seg)
        if points is None:
            records.append({"c1": (0.0, 0.0), "c2": (0.0, 0.0)})
            continue
        p0, c1, c2, p3 = points
        records.append({
            "c1": _polar_from_point(p0, c1),
            "c2": _polar_from_point(p3, c2),
        })
    return records


def _segs_from_controls(segs_or_owners, inner_controls):
    """Rebuild the absolute compatibility view from polar inner controls."""
    records = _normalize_inner_controls(inner_controls)
    out = []
    for i, seg in enumerate(segs_or_owners or []):
        points = _seg_points(seg)
        if points is None or i >= len(records):
            out.append(seg)
            continue
        p0, old_c1, old_c2, p3 = points
        record = records[i]
        c1 = _point_from_polar(p0, record["c1"])
        c2 = _point_from_polar(p3, record["c2"])
        out.append((p0, c1, c2, p3))
    return out


def _sync_inner_controls(brushpath):
    """Refresh polar controls after any absolute-segment mutation."""
    segs = brushpath.get("segs")
    if segs is not None:
        controls = _controls_from_segs(segs)
        if brushpath.get("inner_controls") != controls:
            brushpath["inner_controls"] = controls
    return brushpath


def inner_controls_from_segs(segs):
    """Public conversion helper for old absolute geometry."""
    return _controls_from_segs(segs)


def segs_from_inner_controls(segs_or_owners, inner_controls):
    """Public conversion helper for canonical polar records."""
    return _segs_from_controls(segs_or_owners, inner_controls)


def normalize_inner_controls(inner_controls):
    """Public normalizer for persisted or caller-supplied polar records."""
    return _normalize_inner_controls(inner_controls)


def inner_controls_of(brushpath):
    """Return the canonical polar inner controls for *brushpath*."""
    if not isinstance(brushpath, dict):
        return _controls_from_segs(brushpath)
    _sync_inner_controls(brushpath)
    return brushpath.get("inner_controls") or []


def set_inner_controls(brushpath, inner_controls):
    """Return a copy with canonical polar controls and synchronized absolute segs."""
    if not isinstance(brushpath, dict):
        return brushpath
    out = dict(brushpath)
    controls = _normalize_inner_controls(inner_controls)
    out["inner_controls"] = controls
    out["segs"] = _segs_from_controls(out.get("segs") or [], controls)
    _sync_component_segs(out)
    return out


def set_inner_control(brushpath, seg_index, slot, polar):
    """Return a copy with one polar control changed; *slot* is ``c1`` or ``c2``."""
    if slot not in ("c1", "c2") or not isinstance(brushpath, dict):
        return brushpath
    controls = [dict(record) for record in inner_controls_of(brushpath)]
    if not (0 <= seg_index < len(controls)):
        return brushpath
    value = _polar_value(polar)
    if value is None:
        return brushpath
    controls[seg_index][slot] = value
    return set_inner_controls(brushpath, controls)


def new_brushpath(segs, stroke_color=(0.1, 0.1, 0.15), stroke_width=3.0, fill_color=None, corner_nodes=None, algorithm="fit", inner_controls=None):
    """Create a brushpath: the drawn geometry, carrying its stroke (colour + width)."""
    if inner_controls is None:
        controls = _controls_from_segs(segs)
        stored_segs = segs
    else:
        controls = _normalize_inner_controls(inner_controls)
        stored_segs = _segs_from_controls(segs, controls)
    out = {
        "segs": stored_segs,
        "inner_controls": controls,
        "stroke_color": stroke_color,
        "stroke_width": float(stroke_width),
        "fill_color": fill_color,
        # Anchors where two *brushpaths* were joined (merge/closure). These are corners.
        # Internal joins inside one drawn brushpath remain smooth (symmetric handles).
        "corner_nodes": set(corner_nodes or ()),
        "algorithm": algorithm or "fit",
        "hidden_segs": set(),
        # Stroke defaults preserve the original round/solid appearance.
        "line_cap": "round",
        "line_join": "round",
        "miter_limit": 10.0,
        "dash": None,
        # Appearance: defaults keep existing artwork pixel-identical.
        "opacity": 1.0,
        "blend_mode": "normal",
        "shadow": None,
        # Organization: defaults keep existing artwork visible and editable.
        "hidden": False,
        "locked": False,
    }
    # OBB is set on selection, not creation.
    return out

def segs_of(brushpath):
    if isinstance(brushpath, dict):
        segs = brushpath.get("segs")
        if segs is not None:
            _sync_inner_controls(brushpath)
        return segs
    return brushpath

def _corners(brushpath):
    if isinstance(brushpath, dict):
        return set(brushpath.get("corner_nodes", ()))
    return set()

def _set_corners(brushpath, corners):
    if isinstance(brushpath, dict):
        out = dict(brushpath)
        out["corner_nodes"] = set(corners)
        return out
    return brushpath

def _shift_corners(corners, delta):
    return {(i + delta, name) for (i, name) in corners}

def brushpath_start(brushpath):
    segs = segs_of(brushpath)
    return segs[0][0]

def brushpath_end(brushpath):
    segs = segs_of(brushpath)
    return segs[-1][3]

def _pt_key(pt, eps=6.0):
    return (round(pt[0] / eps), round(pt[1] / eps))

def _build_endpoint_graph(brushpaths, eps=6.0):
    nodes = {}
    for brushpath in brushpaths:
        segs = segs_of(brushpath)
        if not segs:
            continue
        a = brushpath_start(brushpath)
        b = brushpath_end(brushpath)
        ka = _pt_key(a, eps)
        kb = _pt_key(b, eps)
        if ka not in nodes:
            nodes[ka] = {"pt": a, "degree": 0, "adj": set()}
        if kb not in nodes:
            nodes[kb] = {"pt": b, "degree": 0, "adj": set()}
        nodes[ka]["pt"] = a
        nodes[kb]["pt"] = b
        nodes[ka]["degree"] += 1
        nodes[kb]["degree"] += 1
        if ka != kb:
            nodes[ka]["adj"].add(kb)
            nodes[kb]["adj"].add(ka)
    return nodes

def _open_node_keys(brushpaths, eps=6.0):
    nodes = _build_endpoint_graph(brushpaths, eps=eps)
    visited = set()
    open_nodes = set()
    for start in nodes:
        if start in visited:
            continue
        stack = [start]
        comp = []
        visited.add(start)
        while stack:
            cur = stack.pop()
            comp.append(cur)
            for nb in nodes[cur]["adj"]:
                if nb not in visited:
                    visited.add(nb)
                    stack.append(nb)
        is_closed_component = all(nodes[n]["degree"] >= 2 for n in comp)
        if not is_closed_component:
            open_nodes.update(comp)
    return open_nodes, nodes

def brushpath_endpoints(brushpaths, include_closed=False):
    pts = []
    if include_closed:
        for brushpath in brushpaths:
            if segs_of(brushpath):
                pts.append(brushpath_start(brushpath))
                pts.append(brushpath_end(brushpath))
        return pts
    open_nodes, nodes = _open_node_keys(brushpaths)
    for k in open_nodes:
        pts.append(nodes[k]["pt"])
    return pts

def redraw_curve_segment(brushpath, seg_index, drawn_points):
    """Replace one curve segment by refitting drawn points to a single cubic.
    Keeps the original segment endpoints to preserve connectivity and point count."""
    segs = list(segs_of(brushpath))
    if not (0 <= seg_index < len(segs)) or len(drawn_points) < 2:
        return brushpath
    orig = segs[seg_index]
    p0, p3 = orig[0], orig[3]
    pts = list(drawn_points)
    # ensure fit respects original segment endpoints
    pts[0] = p0
    pts[-1] = p3
    fitted = fit_single_cubic_bezier(pts)
    if not fitted:
        return brushpath
    new_seg = list(fitted[0])
    new_seg[0] = p0
    new_seg[3] = p3
    segs[seg_index] = tuple(new_seg)
    out = _copy_brushpath(brushpath) if isinstance(brushpath, dict) else new_brushpath(segs)
    if isinstance(out, dict):
        out["segs"] = segs
        _sync_component_segs(out)
        try:
            out["obb"] = compute_brushpath_obb(out)
        except Exception:
            pass
    return out

def _component_ranges(brushpath):
    comps = _brushpath_components(brushpath)
    ranges = []
    start = 0
    for c in comps:
        segs = c.get("segs") or []
        count = len(segs)
        ranges.append((start, start + count))
        start += count
    return ranges

def _sync_component_segs(brushpath):
    """Keep each component's seg list in sync with the brushpath's top-level segs.

    Node edits and transforms mutate only top-level `brushpath["segs"]`; without this,
    materialized components (e.g. after adding a distortion style) keep stale seg
    copies that can desync range-based sampling/operations. Safe no-op when the
    component structure does not match the top-level seg layout."""
    if not isinstance(brushpath, dict):
        return brushpath
    comps = brushpath.get("components")
    if not comps:
        return brushpath
    segs = brushpath.get("segs") or []
    ranges = []
    start = 0
    for c in comps:
        count = len((c.get("segs") or []))
        ranges.append((start, start + count))
        start += count
    if start != len(segs):
        return brushpath
    for c, (s0, s1) in zip(comps, ranges):
        c["segs"] = list(segs[s0:s1])
    return brushpath

def _effective_component_style(brushpath, comp_i):
    comps = _brushpath_components(brushpath)
    base_sc = brushpath.get("stroke_color", (0.1, 0.1, 0.15)) if isinstance(brushpath, dict) else (0.1, 0.1, 0.15)
    base_sw = brushpath.get("stroke_width", 3.0) if isinstance(brushpath, dict) else 3.0
    if 0 <= comp_i < len(comps):
        c = comps[comp_i]
        if "stroke_color" in c and c["stroke_color"] is not None:
            base_sc = c["stroke_color"]
        if "stroke_width" in c and c["stroke_width"] is not None:
            base_sw = c["stroke_width"]
    return base_sc, float(base_sw)

def _brushpath_has_component_styles(brushpath):
    comps = _brushpath_components(brushpath) if isinstance(brushpath, dict) else []
    for c in comps:
        if "stroke_color" in c or "stroke_width" in c:
            return True
    return False

def _brushpath_has_varying_widths(brushpath):
    comps = _brushpath_components(brushpath) if isinstance(brushpath, dict) else []
    if len(comps) <= 1:
        return False
    widths = []
    for i in range(len(comps)):
        _, sw = _effective_component_style(brushpath, i)
        widths.append(round(float(sw), 4))
    return len(set(widths)) > 1

def _component_index_for_seg(brushpath, seg_i):
    ranges = _component_ranges(brushpath)
    for ci, (s0, s1) in enumerate(ranges):
        if s0 <= seg_i < s1:
            return ci
    return 0

def _point_width_key(seg_i, node_name):
    return f"{int(seg_i)}:{node_name}"

def get_point_width(brushpath, seg_i, node_name):
    """Width at an anchor point (p0/p3). Returns float or None if not set."""
    if not isinstance(brushpath, dict):
        return None
    pw = brushpath.get("point_widths") or {}
    if not pw:
        return None
    # direct
    k = _point_width_key(seg_i, node_name)
    if k in pw:
        try:
            return float(pw[k])
        except Exception:
            return None
    # shared anchor: p3 of seg_i-1 == p0 of seg_i
    segs = segs_of(brushpath)
    if node_name == "p0" and seg_i > 0:
        k2 = _point_width_key(seg_i - 1, "p3")
        if k2 in pw:
            try:
                return float(pw[k2])
            except Exception:
                return None
    elif node_name == "p3" and seg_i + 1 < len(segs):
        k2 = _point_width_key(seg_i + 1, "p0")
        if k2 in pw:
            try:
                return float(pw[k2])
            except Exception:
                return None
    # closed shape wrap
    if segs and _is_closed_segs(segs, 6.0):
        if node_name == "p0" and seg_i == 0:
            k2 = _point_width_key(len(segs) - 1, "p3")
            if k2 in pw:
                try:
                    return float(pw[k2])
                except Exception:
                    return None
        elif node_name == "p3" and seg_i == len(segs) - 1:
            k2 = _point_width_key(0, "p0")
            if k2 in pw:
                try:
                    return float(pw[k2])
                except Exception:
                    return None
    return None


WIDTH_PROFILES = ("uniform", "taper_in", "taper_out", "taper_both", "pressure")


def _width_profile_factor(profile, t):
    """Return width multiplier 0..1 at normalized position t in [0,1]."""
    t = max(0.0, min(1.0, float(t)))
    if profile == "uniform":
        return 1.0
    if profile == "taper_in":
        return 0.15 + 0.85 * t
    if profile == "taper_out":
        return 1.0 - 0.85 * t
    if profile == "taper_both":
        return 0.15 + 0.85 * (1.0 - abs(2.0 * t - 1.0))
    if profile == "pressure":
        # Pressure-like: thin ends, thick middle (smooth bell-like triangle).
        return 0.12 + 0.88 * (1.0 - abs(2.0 * t - 1.0))
    return 1.0


def apply_width_profile(brushpath, profile, base_width=None):
    """Apply a variable-width profile to ``brushpath`` using per-anchor point widths.

    Returns a shallow-copied brushpath for dict brushpaths. ``uniform`` clears
    ``point_widths``. Other profiles set widths along the path from start to end.
    """
    if profile not in WIDTH_PROFILES:
        return brushpath
    if not isinstance(brushpath, dict):
        return brushpath
    segs = segs_of(brushpath)
    if not segs:
        return brushpath
    out = _copy_brushpath(brushpath)
    if base_width is None:
        try:
            base_width = float(out.get("stroke_width", 3.0) or 3.0)
        except Exception:
            base_width = 3.0
    base_width = max(0.5, float(base_width))
    if profile == "uniform":
        out.pop("point_widths", None)
        out["width_profile"] = "uniform"
        return out

    n = len(segs)
    # Anchor positions along path in drawing order: p0 of each seg, then p3 of last.
    anchors = [(i, "p0") for i in range(n)] + [(n - 1, "p3")]
    m = len(anchors)
    if m <= 1:
        out.pop("point_widths", None)
        out["width_profile"] = profile
        return out
    pw = {}
    for idx, (seg_i, an) in enumerate(anchors):
        t = idx / (m - 1)
        w = max(0.5, base_width * _width_profile_factor(profile, t))
        for k in _point_width_keys_for(seg_i, an, segs):
            pw[k] = w
    out["point_widths"] = pw
    out["width_profile"] = profile
    return out


def _point_width_keys_for(seg_i, node_name, segs):
    """Key strings that represent the same physical anchor as (seg_i, node_name)."""
    keys = {_point_width_key(seg_i, node_name)}
    n = len(segs) if segs else 0
    if node_name == "p0" and seg_i > 0:
        keys.add(_point_width_key(seg_i - 1, "p3"))
    elif node_name == "p3" and seg_i + 1 < n:
        keys.add(_point_width_key(seg_i + 1, "p0"))
    if segs and _is_closed_segs(segs, 6.0):
        if node_name == "p0" and seg_i == 0:
            keys.add(_point_width_key(n - 1, "p3"))
        elif node_name == "p3" and seg_i == n - 1:
            keys.add(_point_width_key(0, "p0"))
    return keys

def set_point_width(brushpath, seg_i, node_name, width):
    """Set width at an anchor point and sync shared/closed anchors."""
    if not isinstance(brushpath, dict):
        return
    segs = segs_of(brushpath)
    if not (0 <= seg_i < len(segs)) or node_name not in ("p0", "p3"):
        return
    pw = dict(brushpath.get("point_widths") or {})
    keys = _point_width_keys_for(seg_i, node_name, segs)
    w = max(0.5, float(width))
    for k in keys:
        pw[k] = w
    brushpath["point_widths"] = pw
    # Manual edits break any named profile; clear marker so UI reflects custom state.
    brushpath.pop("width_profile", None)

def _segment_endpoint_widths(brushpath, seg_i):
    """(w_start, w_end) for segment, considering point widths and component fallback."""
    ci = _component_index_for_seg(brushpath, seg_i)
    _, base_w = _effective_component_style(brushpath, ci)
    w0 = get_point_width(brushpath, seg_i, "p0")
    w1 = get_point_width(brushpath, seg_i, "p3")
    return (float(w0) if w0 is not None else float(base_w),
            float(w1) if w1 is not None else float(base_w))

def _brushpath_needs_variable_width(brushpath, seg_indices=None):
    if not isinstance(brushpath, dict):
        return False
    segs = segs_of(brushpath)
    if seg_indices is None:
        seg_indices = range(len(segs))
    for i in seg_indices:
        if 0 <= i < len(segs):
            ws, we = _segment_endpoint_widths(brushpath, i)
            if abs(ws - we) > 1e-6:
                return True
    if brushpath.get("point_widths"):
        return True
    return False

def redraw_brushpath_component(brushpath, comp_index, drawn_points):
    """Redraw an original brushpath component with its saved settings."""
    if not isinstance(brushpath, dict):
        return brushpath
    comps = _brushpath_components(brushpath)
    if not (0 <= comp_index < len(comps)):
        return brushpath
    comp = comps[comp_index]
    raw_points = list(drawn_points) if drawn_points else list(comp.get("raw_points") or [])
    if len(raw_points) < 2:
        return brushpath
    max_pts = int(comp.get("draw_max_points", 4))
    algorithm = comp.get("algorithm", brushpath.get("algorithm", "fit"))
    new_segs = brushpath_to_beziers(
        raw_points, simplify_epsilon=2.5, tension=0.0,
        max_points=max_pts, algorithm=algorithm,
    )
    if not new_segs:
        return brushpath
    ranges = _component_ranges(brushpath)
    if comp_index >= len(ranges):
        return brushpath
    s0, s1 = ranges[comp_index]
    all_segs = list(segs_of(brushpath))
    n_old = len(all_segs)
    new_segs = [tuple(s) for s in new_segs]

    # Preserve connectivity and corner status at component boundaries.
    start_corner = is_corner_node(brushpath, s0, "p0") if s0 < n_old else False
    end_corner = is_corner_node(brushpath, s1 - 1, "p3") if s1 - 1 < n_old else False
    if s0 > 0:
        prev_end = all_segs[s0 - 1][3]
        ns = list(new_segs[0])
        ns[0] = tuple(prev_end)
        new_segs[0] = tuple(ns)
    if s1 < n_old:
        next_start = all_segs[s1][0]
        ns = list(new_segs[-1])
        ns[3] = tuple(next_start)
        new_segs[-1] = tuple(ns)
    # Closed-brushpath seam: if this component spans the whole brushpath, keep loop closed.
    if s0 == 0 and s1 == n_old and n_old >= 1 and len(new_segs) >= 1:
        first_p = new_segs[0][0]
        ns = list(new_segs[-1])
        ns[3] = tuple(first_p)
        new_segs[-1] = tuple(ns)

    delta = len(new_segs) - (s1 - s0)
    old_corners = set(_corners(brushpath))
    new_corners = set()
    for (si, name) in old_corners:
        if si < s0:
            new_corners.add((si, name))
        elif si >= s1:
            new_corners.add((si + delta, name))
        else:
            # Anchors inside the replaced range: keep only boundary corners.
            if si == s0 and name == "p0" and start_corner:
                new_corners.add((s0, "p0"))
            elif si == s1 - 1 and name == "p3" and end_corner:
                new_corners.add((s0 + len(new_segs) - 1, "p3"))

    all_segs[s0:s1] = list(new_segs)
    out = _copy_brushpath(brushpath)
    out["segs"] = all_segs
    out["corner_nodes"] = new_corners

    comps2 = _brushpath_components(out)
    if 0 <= comp_index < len(comps2):
        comps2[comp_index] = dict(comps2[comp_index])
        comps2[comp_index]["segs"] = list(new_segs)
        comps2[comp_index]["raw_points"] = [tuple(p) for p in raw_points]
    out["components"] = comps2
    # clear hidden segs for simplicity after structural change
    out["hidden_segs"] = set()
    try:
        out["obb"] = compute_brushpath_obb(out)
    except Exception:
        pass
    return out

def _is_closed_segs(segs, eps=6.0):
    if not segs:
        return False
    return _pts_close(segs[0][0], segs[-1][3], eps)

def is_corner_node(brushpath, seg_index, point_name):
    """Return True if this anchor is a corner (join between two drawn brushpaths).

    Rule:
    - Points where two brushpaths were joined/closed are corners (independent handles).
    - Remaining anchors (smooth joins inside a brushpath) are symmetric (mirrored handles).
    """
    segs = segs_of(brushpath)
    if not segs:
        return False
    if point_name == "c1":
        node_name = "p0"
    elif point_name == "c2":
        node_name = "p3"
    else:
        node_name = point_name
    return (seg_index, node_name) in _corners(brushpath)

def translate_brushpath(brushpath, dx, dy):
    segs = segs_of(brushpath)
    moved = []
    for p0, c1, c2, p3 in segs:
        moved.append((
            (p0[0] + dx, p0[1] + dy),
            (c1[0] + dx, c1[1] + dy),
            (c2[0] + dx, c2[1] + dy),
            (p3[0] + dx, p3[1] + dy),
        ))
    if isinstance(brushpath, dict):
        out = dict(brushpath)
        out["segs"] = moved
        _sync_component_segs(out)
        obb = get_brushpath_obb(out)
        if obb is not None:
            out["obb"] = translate_obb(obb, dx, dy)
        return out
    return moved

def transform_brushpath(brushpath, cx, cy, angle_rad, scale_x, scale_y=None):
    """Scale and rotate brushpath around (cx,cy)."""
    if scale_y is None:
        scale_y = scale_x
    ca, sa = math.cos(angle_rad), math.sin(angle_rad)
    segs = segs_of(brushpath)
    moved = []
    for p0, c1, c2, p3 in segs:
        moved.append((
            apply_affine(p0, cx, cy, ca, sa, scale_x, scale_y),
            apply_affine(c1, cx, cy, ca, sa, scale_x, scale_y),
            apply_affine(c2, cx, cy, ca, sa, scale_x, scale_y),
            apply_affine(p3, cx, cy, ca, sa, scale_x, scale_y),
        ))
    if isinstance(brushpath, dict):
        out = dict(brushpath)
        out["segs"] = moved
        _sync_component_segs(out)
        obb = get_brushpath_obb(out)
        if obb is not None:
            out["obb"] = transform_obb_corners(
                obb, lambda pt: apply_affine(pt, cx, cy, ca, sa, scale_x, scale_y)
            )
        return out
    return moved

def scale_brushpath_local(brushpath, fixed_pt, ang, su, sv):
    """Scale brushpath in local axes (rotated by ang) keeping fixed_pt fixed."""
    ca, sa = math.cos(ang), math.sin(ang)
    fx, fy = fixed_pt
    def _xf(pt):
        dx, dy = pt[0] - fx, pt[1] - fy
        lx = dx * ca + dy * sa
        ly = -dx * sa + dy * ca
        lx *= su; ly *= sv
        return (fx + lx * ca - ly * sa, fy + lx * sa + ly * ca)
    segs = segs_of(brushpath)
    moved = [(_xf(p0), _xf(c1), _xf(c2), _xf(p3)) for (p0, c1, c2, p3) in segs]
    if isinstance(brushpath, dict):
        out = dict(brushpath); out["segs"] = moved
        _sync_component_segs(out)
        obb = get_brushpath_obb(out)
        if obb is not None:
            out["obb"] = scale_obb_local(obb, fixed_pt, ang, su, sv)
        return out
    return moved

def rotate_brushpath_around(brushpath, cx, cy, angle_rad):
    """Rotate brushpath around (cx,cy) by angle_rad."""
    ca, sa = math.cos(angle_rad), math.sin(angle_rad)
    def _xf(pt):
        dx, dy = pt[0] - cx, pt[1] - cy
        return (cx + dx * ca - dy * sa, cy + dx * sa + dy * ca)
    segs = segs_of(brushpath)
    moved = [(_xf(p0), _xf(c1), _xf(c2), _xf(p3)) for (p0, c1, c2, p3) in segs]
    if isinstance(brushpath, dict):
        out = dict(brushpath); out["segs"] = moved
        _sync_component_segs(out)
        obb = get_brushpath_obb(out)
        if obb is not None:
            out["obb"] = rotate_obb(obb, cx, cy, angle_rad)
        return out
    return moved

def skew_brushpath_local(brushpath, center_pt, ang, skew_x, skew_y):
    """Skew brushpath in local axes around center_pt.
    skew_x shears local X by local Y (x' = x + skew_x*y), skew_y shears Y by X.
    """
    ca, sa = math.cos(ang), math.sin(ang)
    cx, cy = center_pt
    def _xf(pt):
        dx, dy = pt[0] - cx, pt[1] - cy
        lx = dx * ca + dy * sa
        ly = -dx * sa + dy * ca
        lx2 = lx + skew_x * ly
        ly2 = ly + skew_y * lx
        return (cx + lx2 * ca - ly2 * sa, cy + lx2 * sa + ly2 * ca)
    segs = segs_of(brushpath)
    moved = [(_xf(p0), _xf(c1), _xf(c2), _xf(p3)) for (p0, c1, c2, p3) in segs]
    if isinstance(brushpath, dict):
        out = dict(brushpath); out["segs"] = moved
        _sync_component_segs(out)
        obb = get_brushpath_obb(out)
        if obb is not None:
            out["obb"] = skew_obb_local(obb, center_pt, ang, skew_x, skew_y)
        return out
    return moved

def mirror_brushpath(brushpath, cx, cy, axis="h"):
    """Mirror (flip) brushpath across a vertical (axis='h') or horizontal (axis='v') line through (cx,cy)."""
    segs = segs_of(brushpath)
    if axis == "v":
        def _xf(pt):
            return (pt[0], 2 * cy - pt[1])
    else:
        def _xf(pt):
            return (2 * cx - pt[0], pt[1])
    moved = [(_xf(p0), _xf(c1), _xf(c2), _xf(p3)) for (p0, c1, c2, p3) in segs]
    if isinstance(brushpath, dict):
        out = _copy_brushpath(brushpath)
        out["segs"] = moved
        _sync_component_segs(out)
        obb = get_brushpath_obb(out)
        if obb is not None:
            out["obb"] = mirror_obb(obb, cx, cy, axis)
        # segment geometry is mirrored but topology/indices are unchanged
        return out
    return moved

def _anchor_handle_slots(seg_list, seg_index, node_name, closed):
    """Slots [(seg_index, 'c1'|'c2')] for handles attached to an anchor."""
    n = len(seg_list)
    slots = []
    if node_name == "p0":
        slots.append((seg_index, "c1"))
        if seg_index > 0:
            slots.append((seg_index - 1, "c2"))
        elif closed and n > 1:
            slots.append((n - 1, "c2"))
    elif node_name == "p3":
        slots.append((seg_index, "c2"))
        if seg_index < n - 1:
            slots.append((seg_index + 1, "c1"))
        elif closed and n > 1:
            slots.append((0, "c1"))
    return slots

def set_brushpath_point(brushpath, seg_index, point_name, new_pos):
    segs = segs_of(brushpath)
    idx_map = {"p0": 0, "c1": 1, "c2": 2, "p3": 3}
    j = idx_map[point_name]
    seg_list = [list(s) for s in segs]
    old_pt = tuple(seg_list[seg_index][j])
    new_pt = (float(new_pos[0]), float(new_pos[1]))
    seg_list[seg_index][j] = new_pt

    closed = _is_closed_segs(segs)
    n = len(seg_list)

    if point_name in ("p0", "p3"):
        # Anchor moved: handles attached to this anchor follow it.
        dx = new_pt[0] - old_pt[0]
        dy = new_pt[1] - old_pt[1]
        for si, hname in _anchor_handle_slots(seg_list, seg_index, point_name, closed):
            hj = 1 if hname == "c1" else 2
            h = seg_list[si][hj]
            seg_list[si][hj] = (h[0] + dx, h[1] + dy)

        # Keep adjacent segment anchors joined
        if point_name == "p3" and seg_index + 1 < n:
            seg_list[seg_index + 1][0] = new_pt
        elif point_name == "p0" and seg_index > 0:
            seg_list[seg_index - 1][3] = new_pt
        elif point_name == "p0" and seg_index == 0 and closed and n > 1:
            seg_list[-1][3] = new_pt
        elif point_name == "p3" and seg_index == n - 1 and closed and n > 1:
            seg_list[0][0] = new_pt

        # Symmetric anchors keep their two handles mirrored across the anchor.
        # Corner anchors (joins between drawn brushpaths) keep independent handles.
        if not is_corner_node(brushpath, seg_index, point_name):
            slots = _anchor_handle_slots(seg_list, seg_index, point_name, closed)
            if len(slots) >= 2:
                (s1, h1), (s2, h2) = slots[0], slots[1]
                j1 = 1 if h1 == "c1" else 2
                j2 = 1 if h2 == "c1" else 2
                seg_list[s2][j2] = _mirror_handle(new_pt, seg_list[s1][j1])

    elif point_name in ("c1", "c2"):
        # Handle moved. For symmetric anchors, mirror the opposite handle.
        node_name = "p0" if point_name == "c1" else "p3"
        anchor = tuple(seg_list[seg_index][0 if node_name == "p0" else 3])
        anchor = (float(anchor[0]), float(anchor[1]))
        if not is_corner_node(brushpath, seg_index, node_name):
            slots = _anchor_handle_slots(seg_list, seg_index, node_name, closed)
            my = (seg_index, point_name)
            for si, hname in slots:
                if (si, hname) == my:
                    continue
                hj = 1 if hname == "c1" else 2
                seg_list[si][hj] = _mirror_handle(anchor, new_pt)
                break

    new_segs = [tuple(s) for s in seg_list]
    if isinstance(brushpath, dict):
        out = dict(brushpath)
        out["segs"] = new_segs
        _sync_component_segs(out)
        try:
            out["obb"] = compute_brushpath_obb(out)
        except Exception:
            pass
        return out
    return new_segs

def reverse_brushpath(brushpath):
    segs = segs_of(brushpath)
    rev = []
    for p0, c1, c2, p3 in reversed(segs):
        rev.append((p3, c2, c1, p0))
    if isinstance(brushpath, dict):
        out = _copy_brushpath(brushpath)
        out["segs"] = rev
        n = len(segs)
        out["corner_nodes"] = {
            (n - 1 - i, "p3" if name == "p0" else "p0")
            for (i, name) in _corners(brushpath)
        }
        # reverse components to match segment order
        comps = out.get("components") or []
        if comps:
            rev_comps = []
            for c in reversed(comps):
                rc = dict(c)
                csegs = c.get("segs") or []
                if csegs:
                    rc["segs"] = [(p3, c2, c1, p0) for (p0, c1, c2, p3) in reversed(csegs)]
                else:
                    rc["segs"] = []  # will be inconsistent, but fallback
                rev_comps.append(rc)
            out["components"] = rev_comps
        # hidden segs mapped
        hidden = set(out.get("hidden_segs", set()))
        out["hidden_segs"] = {n - 1 - i for i in hidden}
        # start/end swap when the direction flips
        ce = _cut_ends(out)
        if ce:
            swapped = {}
            if "end" in ce:
                swapped["start"] = ce["end"]
            if "start" in ce:
                swapped["end"] = ce["start"]
            out["cut_ends"] = swapped
        return out
    return rev

def _pts_close(a, b, eps=6.0):
    return math.hypot(a[0] - b[0], a[1] - b[1]) <= eps

def _with_segs(brushpath, segs):
    if isinstance(brushpath, dict):
        out = dict(brushpath)
        out["segs"] = segs
        _sync_component_segs(out)
        try:
            out["obb"] = compute_brushpath_obb(out)
        except Exception:
            pass
        return out
    return segs

def _copy_brushpath(brushpath):
    if not isinstance(brushpath, dict):
        return list(brushpath)
    out = dict(brushpath)
    out["segs"] = list(segs_of(brushpath))
    if "corner_nodes" in out:
        out["corner_nodes"] = set(out.get("corner_nodes", set()))
    if "hidden_segs" in out:
        out["hidden_segs"] = set(out.get("hidden_segs", set()))
    if "cut_ends" in out:
        out["cut_ends"] = dict(out.get("cut_ends") or {})
    if "components" in out:
        out["components"] = [dict(c) for c in (out.get("components") or [])]
    if "fill_gradient" in out and out.get("fill_gradient") is not None:
        try:
            import copy as _copy
            out["fill_gradient"] = _copy.deepcopy(out.get("fill_gradient"))
        except Exception:
            out["fill_gradient"] = out.get("fill_gradient")
    if "obb" in out and isinstance(out["obb"], dict):
        obb = dict(out["obb"])
        if "corners" in obb and obb["corners"] is not None:
            obb["corners"] = [tuple(p) for p in obb["corners"]]
        out["obb"] = obb
    return out

def _cut_ends(brushpath):
    """Endpoint flags set by the razor: {"start"/"end": "cut"|"seam"}."""
    if isinstance(brushpath, dict):
        return dict(brushpath.get("cut_ends") or {})
    return {}

def close_shape_if_needed(brushpath, eps=6.0):
    """If a path's endpoints are within eps, make them exactly identical.

    Closing a path joins the two ends, so the closure anchor is marked as a corner.
    Razor-cut ends are left open: closing them would undo the cut.
    """
    if _cut_ends(brushpath):
        return brushpath
    segs = segs_of(brushpath)
    if not segs:
        return brushpath
    start = segs[0][0]
    end = segs[-1][3]
    if not _pts_close(start, end, eps):
        return brushpath
    segs2 = list(segs)
    if start != end:
        last = segs2[-1]
        segs2[-1] = (last[0], last[1], last[2], (float(start[0]), float(start[1])))
    out = _with_segs(brushpath, segs2)
    n = len(segs2)
    corners = _corners(out) | {(0, "p0"), (n - 1, "p3")}
    return _set_corners(out, corners)

def _brushpath_components(brushpath):
    if isinstance(brushpath, dict) and brushpath.get("components"):
        return [dict(c) for c in (brushpath.get("components") or [])]
    # fallback: treat whole brushpath as one component
    if isinstance(brushpath, dict):
        return [{
            "raw_points": list(brushpath.get("raw_points", [])) if brushpath.get("raw_points") else [],
            "draw_max_points": int(brushpath.get("draw_max_points", 4)),
            "algorithm": brushpath.get("algorithm", "fit"),
            "segs": list(segs_of(brushpath)),
        }]
    return [{"raw_points": [], "draw_max_points": 4, "algorithm": "fit", "segs": list(segs_of(brushpath))}]

def join_brushpaths(brushpaths, eps=6.0):
    paths = [s for s in brushpaths if segs_of(s)]
    changed = True
    while changed:
        changed = False
        n = len(paths)
        for i in range(n):
            a = paths[i]
            a_segs = segs_of(a)
            if not a_segs:
                continue
            a_start, a_end = a_segs[0][0], a_segs[-1][3]
            for j in range(i + 1, n):
                b = paths[j]
                b_segs = segs_of(b)
                if not b_segs:
                    continue
                b_start, b_end = b_segs[0][0], b_segs[-1][3]
                ca, cb = _cut_ends(a), _cut_ends(b)
                merged = None
                merged_comps = None
                merged_ends = None
                if "end" not in ca and "start" not in cb and _pts_close(a_end, b_start, eps):
                    # A followed by B
                    b2 = list(b_segs)
                    b2[0] = (a_end, b2[0][1], b2[0][2], b2[0][3])
                    na = len(a_segs)
                    corners = _corners(a) | _shift_corners(_corners(b), na) | {(na - 1, "p3"), (na, "p0")}
                    merged = _set_corners(_with_segs(a, list(a_segs) + b2), corners)
                    merged_comps = _brushpath_components(a) + _brushpath_components(b)
                    merged_ends = {"start": ca.get("start"), "end": cb.get("end")}
                elif "end" not in ca and "end" not in cb and _pts_close(a_end, b_end, eps):
                    # A followed by reversed B
                    rb = reverse_brushpath(b)
                    rb_segs = list(segs_of(rb))
                    rb_segs[0] = (a_end, rb_segs[0][1], rb_segs[0][2], rb_segs[0][3])
                    na = len(a_segs)
                    corners = _corners(a) | _shift_corners(_corners(rb), na) | {(na - 1, "p3"), (na, "p0")}
                    merged = _set_corners(_with_segs(a, list(a_segs) + rb_segs), corners)
                    merged_comps = _brushpath_components(a) + _brushpath_components(rb)
                    merged_ends = {"start": ca.get("start"), "end": cb.get("start")}
                elif "start" not in ca and "end" not in cb and _pts_close(a_start, b_end, eps):
                    # B followed by A
                    a2 = list(a_segs)
                    a2[0] = (b_end, a2[0][1], a2[0][2], a2[0][3])
                    nb = len(b_segs)
                    corners = _corners(b) | _shift_corners(_corners(a), nb) | {(nb - 1, "p3"), (nb, "p0")}
                    merged = _set_corners(_with_segs(b, list(b_segs) + a2), corners)
                    merged_comps = _brushpath_components(b) + _brushpath_components(a)
                    merged_ends = {"start": cb.get("start"), "end": ca.get("end")}
                elif "start" not in ca and "start" not in cb and _pts_close(a_start, b_start, eps):
                    # Reversed B followed by A
                    rb = reverse_brushpath(b)
                    rb_segs = list(segs_of(rb))
                    a2 = list(a_segs)
                    a2[0] = (rb_segs[-1][3], a2[0][1], a2[0][2], a2[0][3])
                    nb = len(rb_segs)
                    corners = _corners(rb) | _shift_corners(_corners(a), nb) | {(nb - 1, "p3"), (nb, "p0")}
                    merged = _set_corners(_with_segs(rb, rb_segs + a2), corners)
                    merged_comps = _brushpath_components(rb) + _brushpath_components(a)
                    merged_ends = {"start": cb.get("end"), "end": ca.get("end")}
                if merged is not None:
                    if isinstance(merged, dict) and merged_comps is not None:
                        merged["components"] = merged_comps
                        # hidden segs offsets across merges are complex; reset for safety
                        merged["hidden_segs"] = set()
                    if isinstance(merged, dict):
                        ends = {k: v for k, v in (merged_ends or {}).items() if v}
                        if ends:
                            merged["cut_ends"] = ends
                        else:
                            merged.pop("cut_ends", None)
                    paths[i] = close_shape_if_needed(merged, eps=eps)
                    paths.pop(j)
                    changed = True
                    break
            if changed:
                break
    for i in range(len(paths)):
        paths[i] = close_shape_if_needed(paths[i], eps=eps)
    return paths

def _brushpath_has_wave(brushpath):
    for comp in _brushpath_components(brushpath):
        if _component_wave_enabled(comp):
            return True
    return False

def _brushpath_has_distortion(brushpath):
    return _brushpath_has_wave(brushpath)



def join_components_in_brushpath(brushpath, comp_indices):
    """Merge consecutive selected components of *brushpath* into single components.

    *comp_indices* is an iterable of component indices to join. Only runs of
    consecutive indices in component order are merged (e.g. selecting 0,1,3 joins
    0+1 but leaves 3 alone). Returns ``(new_brushpath, index_map)`` where
    ``index_map[old_i]`` is the component index in the returned brushpath. If
    nothing can be merged, returns ``(brushpath, None)``.
    """
    if not isinstance(brushpath, dict):
        return brushpath, None
    comps = _brushpath_components(brushpath)
    n = len(comps)
    wanted = sorted({int(i) for i in (comp_indices or []) if 0 <= int(i) < n})
    if len(wanted) < 2:
        return brushpath, None
    wanted_set = set(wanted)

    # Build contiguous runs that should be merged.
    runs = []
    i = 0
    while i < n:
        if i in wanted_set:
            j = i + 1
            while j < n and j in wanted_set:
                j += 1
            runs.append((i, j))  # [i, j)
            i = j
        else:
            runs.append((i, i + 1))
            i += 1

    if not any(e - s >= 2 for s, e in runs):
        return brushpath, None

    new_comps = []
    index_map = {}
    # Track global seg indices of internal join boundaries (end of seg i / start i+1)
    # created by merging components; these must become smooth/symmetrical interior nodes.
    join_junction_seg_indices = set()
    global_offset = 0
    for s, e in runs:
        if e - s == 1:
            index_map[s] = len(new_comps)
            segs_k = comps[s].get("segs") or []
            if not segs_k:
                ranges = _component_ranges(brushpath)
                if 0 <= s < len(ranges):
                    a, b = ranges[s]
                    segs_k = list(segs_of(brushpath))[a:b]
            global_offset += len(segs_k)
            new_comps.append(comps[s])
            continue
        # Merge components s..e-1.
        merged = dict(comps[s])
        merged_segs = []
        run_local_offset = 0
        for k in range(s, e):
            c = comps[k]
            segs_k = c.get("segs") or []
            if not segs_k:
                ranges = _component_ranges(brushpath)
                if 0 <= k < len(ranges):
                    a, b = ranges[k]
                    segs_k = list(segs_of(brushpath))[a:b]
            segs_k = list(segs_k)
            if merged_segs and segs_k:
                # Junction between previous and this component inside the merged run.
                join_junction_seg_indices.add(global_offset + run_local_offset - 1)
            merged_segs.extend(segs_k)
            run_local_offset += len(segs_k)
        merged["segs"] = merged_segs
        # A joined curve is a new structural unit; raw points from pre-split
        # pieces were cleared on split and can't represent the whole.
        merged["raw_points"] = []
        new_idx = len(new_comps)
        for k in range(s, e):
            index_map[k] = new_idx
        new_comps.append(merged)
        global_offset += run_local_offset

    out = _copy_brushpath(brushpath)
    out["components"] = new_comps
    # Keep top-level segs consistent with components.
    all_segs = []
    for c in new_comps:
        all_segs.extend(list(c.get("segs") or []))
    if all_segs:
        out["segs"] = all_segs
    # Enforce symmetry at internal join junctions: nodes that are not end/start
    # of a curve must be symmetrical. Joining makes former endpoints interior, so
    # mirror handles at the join (shape may change, which is acceptable).
    corners = set(_corners(out))
    segs_list = [list(s) for s in segs_of(out)]
    n_segs = len(segs_list)
    for i in sorted(join_junction_seg_indices):
        if i < 0 or i + 1 >= n_segs:
            continue
        # Junction between seg i (p3/c2) and seg i+1 (p0/c1).
        corners.discard((i, "p3"))
        corners.discard((i + 1, "p0"))
        anchor = segs_list[i][3]
        # Keep left outgoing handle, mirror it to the right incoming handle.
        segs_list[i + 1][1] = _mirror_handle(anchor, segs_list[i][2])
        segs_list[i + 1][0] = anchor
        segs_list[i][3] = anchor
    if join_junction_seg_indices:
        out["segs"] = [tuple(s) for s in segs_list]
        # keep component segs consistent
        pos = 0
        for c in new_comps:
            k = len(c.get("segs") or [])
            c["segs"] = list(out["segs"][pos:pos + k])
            pos += k
        out["components"] = new_comps
        out = _set_corners(out, corners)
    # Structural change: clear hidden segs for safety (consistent with redraw).
    out["hidden_segs"] = set()
    # Point widths are keyed by segment indices; after a structural merge of
    # components the global seg layout is unchanged, so keep them as-is.
    return out, index_map


# ---------------------------------------------------------------------------
# Path editing commands (close/open, anchor conversion, add/delete anchor)
# ---------------------------------------------------------------------------

def _mirror_anchor(anchor, handle):
    return (2.0 * anchor[0] - handle[0], 2.0 * anchor[1] - handle[1])


def set_path_closed(brushpath, closed=True):
    """Explicitly close or open a path.

    Closing appends a straight segment back to the start (or marks the exact
    closure corners when the endpoints already coincide). Opening removes the
    closing segment so the two endpoints are distinct again. All operations
    return a new brushpath; the input is never mutated.
    """
    segs = segs_of(brushpath)
    if not segs:
        return brushpath
    already_closed = _is_closed_segs(segs)
    if bool(closed) == already_closed:
        return brushpath

    corners = set(_corners(brushpath))
    hidden = set(brushpath.get("hidden_segs", ())) if isinstance(brushpath, dict) else set()
    if closed:
        start = tuple(float(v) for v in segs[0][0])
        end = tuple(float(v) for v in segs[-1][3])
        new_segs = list(segs)
        if end != start:
            new_segs.append((end, end, start, start))
        n = len(new_segs)
        corners |= {(0, "p0"), (n - 1, "p3")}
    else:
        if len(segs) <= 1:
            # A single segment has no closing edge to remove; keep geometry,
            # just mark the endpoints as deliberately open so auto-close
            # helpers leave it be.
            out = _with_segs(brushpath, list(segs))
            if isinstance(out, dict):
                out["cut_ends"] = {"start": "open", "end": "open"}
                out["corner_nodes"] = corners | {(0, "p0"), (len(segs) - 1, "p3")}
            return out
        new_segs = list(segs[:-1])
        n = len(new_segs)
        corners = {(i, name) for (i, name) in corners if i < n}
        corners |= {(0, "p0"), (n - 1, "p3")}
        hidden = {i for i in hidden if i < n}

    out = _with_segs(brushpath, new_segs)
    if isinstance(out, dict):
        out["corner_nodes"] = corners
        out["hidden_segs"] = hidden
        if closed:
            out.pop("cut_ends", None)
        else:
            out["cut_ends"] = {"start": "open", "end": "open"}
    return out


def set_node_smooth(brushpath, seg_index, node_name, smooth=True):
    """Convert an anchor between smooth (mirrored handles) and corner.

    ``node_name`` is ``"p0"`` or ``"p3"``. Smooth anchors have symmetric
    handles; corner anchors keep independent handles and are recorded in
    ``corner_nodes`` so dragging one handle never moves the other.
    """
    segs = segs_of(brushpath)
    if node_name not in ("p0", "p3") or not (0 <= seg_index < len(segs)):
        return brushpath
    seg_list = [list(s) for s in segs]
    closed = _is_closed_segs(segs)
    corners = set(_corners(brushpath))
    key = (seg_index, node_name)

    if smooth:
        corners.discard(key)
        slots = _anchor_handle_slots(seg_list, seg_index, node_name, closed)
        if len(slots) >= 2:
            anchor = tuple(float(v) for v in seg_list[seg_index][0 if node_name == "p0" else 3])
            (s1, h1), (s2, h2) = slots[0], slots[1]
            j1 = 1 if h1 == "c1" else 2
            j2 = 1 if h2 == "c1" else 2
            seg_list[s2][j2] = _mirror_anchor(anchor, seg_list[s1][j1])
    else:
        corners.add(key)

    out = _with_segs(brushpath, [tuple(s) for s in seg_list])
    if isinstance(out, dict):
        out["corner_nodes"] = corners
    return out


def add_anchor_at(brushpath, seg_index, t=0.5):
    """Insert a new anchor at parameter ``t`` along a segment (De Casteljau)."""
    segs = segs_of(brushpath)
    if not (0 <= seg_index < len(segs)):
        return brushpath
    t = max(0.0, min(1.0, float(t)))
    if t <= 1e-6 or t >= 1.0 - 1e-6:
        return brushpath
    seg = segs[seg_index]

    def lerp(a, b):
        return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)

    p0, c1, c2, p3 = seg
    a, b, c = lerp(p0, c1), lerp(c1, c2), lerp(c2, p3)
    d, e = lerp(a, b), lerp(b, c)
    f = lerp(d, e)
    left = (tuple(p0), a, d, f)
    right = (f, e, c, tuple(p3))
    new_segs = list(segs)
    new_segs[seg_index:seg_index + 1] = [left, right]

    def remap(values):
        out = set()
        for v in values:
            if isinstance(v, tuple) and len(v) == 2:
                i, name = v
                if i > seg_index or (i == seg_index and name == "p3"):
                    i += 1
                out.add((i, name))
            elif isinstance(v, int):
                out.add(v + 1 if v > seg_index else v)
            else:
                out.add(v)
        return out

    out = _with_segs(brushpath, new_segs)
    if isinstance(out, dict):
        out["corner_nodes"] = remap(_corners(brushpath))
        out["hidden_segs"] = remap(set(brushpath.get("hidden_segs", ())))
    return out


def delete_anchor(brushpath, seg_index, node_name="p0"):
    """Delete an anchor, merging the two adjacent curves into one."""
    segs = segs_of(brushpath)
    n = len(segs)
    if n < 2 or not (0 <= seg_index < n) or node_name not in ("p0", "p3"):
        return brushpath

    # Which segment is removed, and is it an interior join?
    if node_name == "p3":
        if seg_index == n - 1:
            remove = n - 1
        else:
            remove = seg_index + 1
    else:
        remove = seg_index
    interior = 0 < remove < n - 1

    new_segs = []
    for j, seg in enumerate(segs):
        if j == remove:
            if interior:
                prev = segs[remove - 1]
                new_segs.append((prev[0], prev[1], seg[2], seg[3]))
            continue
        new_segs.append(seg)

    corners = set()
    for (i, name) in _corners(brushpath):
        if i == remove:
            if name == "p3" and remove > 0:
                corners.add((remove - 1, "p3"))
            continue
        if i == remove - 1 and name == "p3" and interior:
            continue  # same physical anchor as (remove, "p0")
        corners.add((i - 1, name) if i > remove else (i, name))
    hidden = {i - 1 if i > remove else i
              for i in (brushpath.get("hidden_segs", ()) if isinstance(brushpath, dict) else ())
              if i != remove}

    out = _with_segs(brushpath, new_segs)
    if isinstance(out, dict):
        out["corner_nodes"] = corners
        out["hidden_segs"] = hidden
    return out

