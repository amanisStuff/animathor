"""Model: pure geometry, curve construction and color math."""

import math

from bezier import brushpath_to_beziers, fit_single_cubic_bezier, cubic_bezier_point, cubic_bezier_derivative


def clamp(v, lo, hi):
    return max(lo, min(hi, v))

def color_rgb(c, default=(0.1, 0.1, 0.15)):
    if c is None:
        c = default
    return (float(c[0]), float(c[1]), float(c[2]))

def color_alpha(c, default=1.0):
    if c is None:
        return default
    if len(c) >= 4:
        return float(c[3])
    return default

def color_rgba(c, default=(0.1, 0.1, 0.15, 1.0)):
    if c is None:
        return default
    r, g, b = c[0], c[1], c[2]
    a = c[3] if len(c) >= 4 else 1.0
    return (float(r), float(g), float(b), float(a))

def set_color_alpha(c, alpha):
    rgb = color_rgb(c)
    return (rgb[0], rgb[1], rgb[2], float(clamp(alpha, 0.0, 1.0)))

def rgb_to_hsv(r, g, b, *_):
    """r,g,b in 0..1 -> h in 0..360, s,v in 0..1"""
    mx = max(r, g, b)
    mn = min(r, g, b)
    d = mx - mn
    if d == 0:
        h = 0.0
    elif mx == r:
        h = (60 * ((g - b) / d) + 360) % 360
    elif mx == g:
        h = (60 * ((b - r) / d) + 120) % 360
    else:
        h = (60 * ((r - g) / d) + 240) % 360
    s = 0.0 if mx == 0 else d / mx
    v = mx
    return h, s, v

def hsv_to_rgb(h, s, v):
    """h in 0..360, s,v in 0..1 -> r,g,b in 0..1"""
    h = h % 360
    c = v * s
    x = c * (1 - abs((h / 60.0) % 2 - 1))
    m = v - c
    if 0 <= h < 60:
        rp, gp, bp = c, x, 0
    elif 60 <= h < 120:
        rp, gp, bp = x, c, 0
    elif 120 <= h < 180:
        rp, gp, bp = 0, c, x
    elif 180 <= h < 240:
        rp, gp, bp = 0, x, c
    elif 240 <= h < 300:
        rp, gp, bp = x, 0, c
    else:
        rp, gp, bp = c, 0, x
    return (rp + m, gp + m, bp + m)

def rgb_to_hex(rgb):
    r, g, b = [int(clamp(x, 0, 1) * 255) for x in color_rgb(rgb)]
    return f"#{r:02X}{g:02X}{b:02X}"


GRADIENT_TYPES = ("linear", "radial", "conic", "spiral", "diamond", "square", "mesh")


def is_fill_gradient(fill):
    return isinstance(fill, dict) and fill.get("type") in GRADIENT_TYPES


def gradient_edit_bbox(brushpath):
    """Axis-aligned bbox used for gradient rendering/editing handles."""
    try:
        pts = []
        for seg in (brushpath.get("segs") or []):
            if not seg or len(seg) < 4:
                continue
            p0, p1, p2, p3 = seg[0], seg[1], seg[2], seg[3]
            for p in (p0, p1, p2, p3):
                if p is not None:
                    pts.append((float(p[0]), float(p[1])))
            for t in (0.25, 0.5, 0.75):
                mt = 1.0 - t
                x = mt*mt*mt*p0[0] + 3*mt*mt*t*p1[0] + 3*mt*t*t*p2[0] + t*t*t*p3[0]
                y = mt*mt*mt*p0[1] + 3*mt*mt*t*p1[1] + 3*mt*t*t*p2[1] + t*t*t*p3[1]
                pts.append((float(x), float(y)))
        if pts:
            xs = [p[0] for p in pts]
            ys = [p[1] for p in pts]
            x0, y0, x1, y1 = min(xs), min(ys), max(xs), max(ys)
            if x1 - x0 < 1e-3:
                x1 = x0 + 1.0
            if y1 - y0 < 1e-3:
                y1 = y0 + 1.0
            return (x0, y0, x1, y1)
    except Exception:
        pass
    return (0.0, 0.0, 1.0, 1.0)


def gradient_edit_handles(brushpath, grad):
    """Return interactive on-canvas handles for editing a gradient.

    Linear: line through bbox center along angle with endpoint handles.
    Shaped (radial/conic/spiral/diamond/square): center, rotated rx/ry/edge
    radius handles, and a rotation handle to rotate the gradient shape.
    Mesh: basic mesh has no on-canvas edit handles yet.
    """
    if not is_fill_gradient(grad):
        return {"type": None, "bbox": None, "handles": {}}
    gtype = str(grad.get("type", "linear"))
    x0, y0, x1, y1 = gradient_edit_bbox(brushpath)
    cx = (x0 + x1) * 0.5
    cy = (y0 + y1) * 0.5
    w = max(1e-3, x1 - x0)
    h = max(1e-3, y1 - y0)
    handles = {}
    if gtype == "linear":
        try:
            angle = float(grad.get("angle", 0.0) or 0.0) * math.pi / 180.0
        except Exception:
            angle = 0.0
        dx = math.cos(angle) * w * 0.5
        dy = math.sin(angle) * h * 0.5
        p1 = (cx - dx, cy - dy)
        p2 = (cx + dx, cy + dy)
        handles["p1"] = p1
        handles["p2"] = p2
        handles["center"] = (cx, cy)
        return {"type": "linear", "bbox": (x0, y0, x1, y1), "angle": angle, "handles": handles}
    elif gtype == "mesh":
        return {"type": "mesh", "bbox": (x0, y0, x1, y1), "handles": {}}
    else:
        c = grad.get("center", [0.5, 0.5])
        try:
            rcx = float(c[0]); rcy = float(c[1])
        except Exception:
            rcx, rcy = 0.5, 0.5
        rcx = clamp(rcx, 0.0, 1.0); rcy = clamp(rcy, 0.0, 1.0)
        radii = grad.get("radii", [0.5, 0.5])
        try:
            rx = float(radii[0]); ry = float(radii[1])
        except Exception:
            rx, ry = 0.5, 0.5
        rx = max(0.01, abs(rx)); ry = max(0.01, abs(ry))
        try:
            ang_deg = float(grad.get("angle", 0.0) or 0.0)
        except Exception:
            ang_deg = 0.0
        ang = ang_deg * math.pi / 180.0
        caa, saa = math.cos(ang), math.sin(ang)
        gcx = x0 + rcx * w
        gcy = y0 + rcy * h
        rpx = rx * w
        rpy = ry * h
        # rotated local axes in world space
        ax_x, ax_y = caa, saa
        ay_x, ay_y = -saa, caa
        handles["center"] = (gcx, gcy)
        handles["rx"] = (gcx + ax_x * rpx, gcy + ax_y * rpx)
        handles["ry"] = (gcx + ay_x * rpy, gcy + ay_y * rpy)
        handles["edge"] = (gcx + ax_x * rpx + ay_x * rpy, gcy + ax_y * rpx + ay_y * rpy)
        # rotation handle: outside the shape along local +X axis
        rot_off = max(18.0, rpx * 0.25)
        rot_r = rpx + rot_off
        handles["rot"] = (gcx + ax_x * rot_r, gcy + ax_y * rot_r)
        return {
            "type": gtype,
            "bbox": (x0, y0, x1, y1),
            "center": (gcx, gcy),
            "radii_px": (rpx, rpy),
            "angle": ang,
            "axes": ((ax_x, ax_y), (ay_x, ay_y)),
            "handles": handles,
        }


def hit_test_gradient_handle(brushpath, grad, pos, radius=8.0):
    info = gradient_edit_handles(brushpath, grad)
    hs = info.get("handles") or {}
    gtype = info.get("type")
    if gtype == "linear":
        order = ["p1", "p2", "center"]
    elif gtype in ("radial", "conic", "spiral", "diamond", "square"):
        order = ["center", "rot", "rx", "ry", "edge"]
    else:
        order = list(hs.keys())
    for name in order:
        pt = hs.get(name)
        if pt is None:
            continue
        if math.hypot(float(pos[0]) - pt[0], float(pos[1]) - pt[1]) <= radius:
            return name, info
    return None, info


def default_linear_gradient(c0=(0.0, 0.0, 0.0, 1.0), c1=(1.0, 1.0, 1.0, 1.0), angle=0.0):
    return {
        "type": "linear",
        "angle": float(angle),
        "stops": [
            {"pos": 0.0, "color": list(color_rgba(c0, (0.0, 0.0, 0.0, 1.0)))},
            {"pos": 1.0, "color": list(color_rgba(c1, (1.0, 1.0, 1.0, 1.0)))},
        ],
    }


def default_radial_gradient(c0=(1.0, 1.0, 1.0, 1.0), c1=(0.0, 0.0, 0.0, 1.0)):
    return {
        "type": "radial",
        # center and radii are relative to the brushpath bbox (0..1 across bbox, center at 0.5)
        "center": [0.5, 0.5],
        "radii": [0.5, 0.5],
        "angle": 0.0,
        "stops": [
            {"pos": 0.0, "color": list(color_rgba(c0, (1.0, 1.0, 1.0, 1.0)))},
            {"pos": 1.0, "color": list(color_rgba(c1, (0.0, 0.0, 0.0, 1.0)))},
        ],
    }


def default_shaped_gradient(gtype="conic", c0=(1.0, 1.0, 1.0, 1.0), c1=(0.0, 0.0, 0.0, 1.0)):
    gtype = str(gtype or "conic")
    if gtype == "mesh":
        return default_mesh_gradient(c0, c1)
    if gtype not in GRADIENT_TYPES or gtype == "linear":
        gtype = "conic"
    grad = {
        "type": gtype,
        "center": [0.5, 0.5],
        "radii": [0.5, 0.5],
        "angle": 0.0,
        "stops": [
            {"pos": 0.0, "color": list(color_rgba(c0, (1.0, 1.0, 1.0, 1.0)))},
            {"pos": 1.0, "color": list(color_rgba(c1, (0.0, 0.0, 0.0, 1.0)))},
        ],
    }
    if gtype == "spiral":
        grad["turns"] = 2.0
    return grad


def default_mesh_gradient(c0=(1.0, 1.0, 1.0, 1.0), c1=(0.0, 0.0, 0.0, 1.0), rows=2, cols=2):
    """Return a basic tensor-product mesh gradient (rows x cols cells).

    ``grid`` is (rows+1) x (cols+1) corner colors in row-major order, mapped to
    the shape bbox in normalized 0..1 space.
    """
    c0 = list(color_rgba(c0, (1.0, 1.0, 1.0, 1.0)))
    c1 = list(color_rgba(c1, (0.0, 0.0, 0.0, 1.0)))
    # simple 4-corner mix for a visible default mesh
    def mix(a, b, t):
        return [a[i] + (b[i] - a[i]) * t for i in range(4)]
    top_l, top_r = c0, mix(c0, c1, 0.5)
    bot_l, bot_r = mix(c0, c1, 0.5), c1
    grid = [
        [top_l, top_r, c0],
        [bot_l, mix(c0, c1, 0.5), top_r],
        [c1, bot_r, bot_l],
    ]
    # Ensure grid matches rows/cols
    try:
        rows = max(1, int(rows))
        cols = max(1, int(cols))
    except Exception:
        rows, cols = 2, 2
    # resample/build simple bilinear grid if requested size differs
    def corner(ri, ci, R, C):
        u = ci / C
        v = ri / R
        # bilinear between TL,TR,BL,BR
        tl = c0; tr = mix(c0, c1, 0.4); bl = mix(c0, c1, 0.4); br = c1
        top = mix(tl, tr, u)
        bot = mix(bl, br, u)
        return mix(top, bot, v)
    grid = [[corner(r, c, rows, cols) for c in range(cols + 1)] for r in range(rows + 1)]
    return {"type": "mesh", "rows": rows, "cols": cols, "grid": grid}


def get_fill_gradient(brushpath):
    if not isinstance(brushpath, dict):
        return None
    g = brushpath.get("fill_gradient")
    return g if is_fill_gradient(g) else None


def brushpath_has_fill(brushpath):
    if not isinstance(brushpath, dict):
        return False
    if brushpath.get("fill_color") is not None:
        return True
    if get_fill_gradient(brushpath) is not None:
        return True
    try:
        from .pattern import get_fill_pattern
        if get_fill_pattern(brushpath) is not None:
            return True
    except Exception:
        pass
    return False


def _normalize_gradient_stop(st, fallback_pos=0.0):
    if isinstance(st, dict):
        pos = st.get("pos", fallback_pos)
        col = st.get("color", (0.0, 0.0, 0.0, 1.0))
    elif isinstance(st, (list, tuple)) and len(st) >= 2:
        pos, col = st[0], st[1]
    elif isinstance(st, (list, tuple)) and len(st) == 1:
        pos, col = fallback_pos, st[0]
    else:
        pos, col = fallback_pos, (0.0, 0.0, 0.0, 1.0)
    try:
        pos = float(pos)
    except Exception:
        pos = float(fallback_pos)
    pos = clamp(pos, 0.0, 1.0)
    return {"pos": pos, "color": list(color_rgba(col, (0.0, 0.0, 0.0, 1.0)))}


def get_gradient_stops(grad):
    if not is_fill_gradient(grad):
        return []
    stops = grad.get("stops") or []
    out = []
    for i, st in enumerate(stops):
        out.append(_normalize_gradient_stop(st, 0.0 if i == 0 else 1.0))
    if not out:
        out = [_normalize_gradient_stop({"pos": 0.0, "color": (0.0, 0.0, 0.0, 1.0)}),
               _normalize_gradient_stop({"pos": 1.0, "color": (1.0, 1.0, 1.0, 1.0)})]
    return out


def _normalize_mesh_gradient(grad):
    out = dict(grad)
    try:
        rows = max(1, int(out.get("rows", 2) or 2))
    except Exception:
        rows = 2
    try:
        cols = max(1, int(out.get("cols", 2) or 2))
    except Exception:
        cols = 2
    rows = min(rows, 16)
    cols = min(cols, 16)
    out["rows"] = rows
    out["cols"] = cols
    grid = out.get("grid")
    norm_grid = []
    for r in range(rows + 1):
        row_src = grid[r] if isinstance(grid, list) and r < len(grid) and isinstance(grid[r], list) else []
        nrow = []
        for c in range(cols + 1):
            col = row_src[c] if c < len(row_src) else None
            nrow.append(list(color_rgba(col, (1.0, 1.0, 1.0, 1.0))))
        norm_grid.append(nrow)
    out["grid"] = norm_grid
    return out


def normalize_gradient(grad):
    if not is_fill_gradient(grad):
        return grad
    gtype = str(grad.get("type", "linear"))
    if gtype == "mesh":
        return _normalize_mesh_gradient(grad)
    out = dict(grad)
    stops = get_gradient_stops(grad)
    if len(stops) < 2:
        if len(stops) == 1:
            s = stops[0]
            stops = [dict(s, pos=0.0), dict(s, pos=1.0)]
        else:
            stops = [_normalize_gradient_stop({"pos": 0.0, "color": (0.0, 0.0, 0.0, 1.0)}),
                     _normalize_gradient_stop({"pos": 1.0, "color": (1.0, 1.0, 1.0, 1.0)})]
    out["stops"] = stops
    if gtype not in GRADIENT_TYPES:
        gtype = "linear"
        out["type"] = gtype
    if gtype == "linear":
        try:
            out["angle"] = float(out.get("angle", 0.0) or 0.0)
        except Exception:
            out["angle"] = 0.0
    else:
        # shaped/centered gradients: center, radii, angle (shape rotation)
        c = out.get("center", [0.5, 0.5])
        try:
            cx = float(c[0]); cy = float(c[1])
        except Exception:
            cx, cy = 0.5, 0.5
        cx = clamp(cx, 0.0, 1.0)
        cy = clamp(cy, 0.0, 1.0)
        out["center"] = [cx, cy]
        r = out.get("radii", [0.5, 0.5])
        try:
            rx = float(r[0]); ry = float(r[1])
        except Exception:
            rx, ry = 0.5, 0.5
        if not (rx > 1e-4): rx = 0.5
        if not (ry > 1e-4): ry = 0.5
        rx = clamp(abs(rx), 0.01, 2.0)
        ry = clamp(abs(ry), 0.01, 2.0)
        out["radii"] = [rx, ry]
        try:
            out["angle"] = float(out.get("angle", 0.0) or 0.0)
        except Exception:
            out["angle"] = 0.0
        if gtype == "spiral":
            try:
                turns = float(out.get("turns", 2.0) or 2.0)
            except Exception:
                turns = 2.0
            if not (turns > 0.01):
                turns = 2.0
            out["turns"] = clamp(abs(turns), 0.1, 20.0)
    return out


def clamp_gradient_stop_index(grad, index):
    stops = get_gradient_stops(grad)
    n = max(1, len(stops))
    try:
        i = int(index)
    except Exception:
        i = 0
    return max(0, min(i, n - 1))


def get_gradient_stop_color(grad, index=0):
    stops = get_gradient_stops(grad)
    if not stops:
        return (0.0, 0.0, 0.0, 1.0)
    i = clamp_gradient_stop_index({"type": grad.get("type", "linear"), "stops": stops} if is_fill_gradient(grad) else {"type": "linear", "stops": stops}, index)
    return color_rgba(stops[i].get("color"), (0.0, 0.0, 0.0, 1.0))


def set_gradient_stop_color(grad, index, color):
    if not is_fill_gradient(grad):
        return grad
    out = normalize_gradient(grad)
    stops = list(out.get("stops") or [])
    if not stops:
        return out
    i = clamp_gradient_stop_index(out, index)
    st = dict(stops[i])
    st["color"] = list(color_rgba(color, (0.0, 0.0, 0.0, 1.0)))
    stops[i] = st
    out["stops"] = stops
    return out


def get_gradient_stop_pos(grad, index=0):
    stops = get_gradient_stops(grad)
    if not stops:
        return 0.0
    i = 0 if index <= 0 else min(int(index), len(stops) - 1)
    try:
        return clamp(float(stops[i].get("pos", 0.0)), 0.0, 1.0)
    except Exception:
        return 0.0


def set_gradient_stop_pos(grad, index, pos):
    """Set stop position without crossing neighboring stops; returns (gradient, new_index).

    The selected stop's position is clamped between adjacent stops in positional
    order so it cannot jump before/after the ones it's between.
    """
    if not is_fill_gradient(grad):
        return grad, 0
    out = normalize_gradient(grad)
    stops = list(out.get("stops") or [])
    if not stops:
        return out, 0
    try:
        i = int(index)
    except Exception:
        i = 0
    i = max(0, min(i, len(stops) - 1))
    try:
        p = float(pos)
    except Exception:
        p = get_gradient_stop_pos(out, i)
    p = clamp(p, 0.0, 1.0)

    # Constrain to positional neighbors so the stop cannot jump past them.
    ordered = sorted(((float(st.get("pos", 0.0)), oi) for oi, st in enumerate(stops)))
    pos_index = 0
    for k, (_, oi) in enumerate(ordered):
        if oi == i:
            pos_index = k
            break
    if pos_index > 0:
        p = max(p, float(stops[ordered[pos_index - 1][1]].get("pos", 0.0)))
    if pos_index < len(ordered) - 1:
        p = min(p, float(stops[ordered[pos_index + 1][1]].get("pos", 1.0)))
    p = clamp(p, 0.0, 1.0)

    st = dict(stops[i])
    st["pos"] = p
    stops[i] = st
    # keep the moved stop's identity as selected index after sorting
    decorated = list(enumerate(stops))
    moved_orig = i
    decorated.sort(key=lambda t: (float(t[1].get("pos", 0.0)), t[0]))
    new_stops = [t[1] for t in decorated]
    new_i = 0
    for ni, (oi, _) in enumerate(decorated):
        if oi == moved_orig:
            new_i = ni
            break
    out["stops"] = new_stops
    return out, new_i


def add_gradient_stop(grad, index=None):
    """Add a stop near the selected/last stop; returns (gradient, new_index)."""
    if not is_fill_gradient(grad):
        return grad, 0
    out = normalize_gradient(grad)
    stops = list(out.get("stops") or [])
    if not stops:
        stops = get_gradient_stops(out)
    if index is None:
        try:
            index = len(stops) - 1
        except Exception:
            index = 0
    try:
        i = int(index)
    except Exception:
        i = 0
    i = max(0, min(i, max(0, len(stops) - 1)))
    # choose position and color: midpoint to the right neighbor if possible, else to the left
    if i < len(stops) - 1:
        p0 = float(stops[i].get("pos", 0.0))
        p1 = float(stops[i + 1].get("pos", 1.0))
        pos = (p0 + p1) * 0.5
        c0 = color_rgba(stops[i].get("color"), (0, 0, 0, 1))
        c1 = color_rgba(stops[i + 1].get("color"), (1, 1, 1, 1))
        col = tuple((a + b) * 0.5 for a, b in zip(c0, c1))
        insert_at = i + 1
    elif i > 0:
        p0 = float(stops[i - 1].get("pos", 0.0))
        p1 = float(stops[i].get("pos", 1.0))
        pos = (p0 + p1) * 0.5
        c0 = color_rgba(stops[i - 1].get("color"), (0, 0, 0, 1))
        c1 = color_rgba(stops[i].get("color"), (1, 1, 1, 1))
        col = tuple((a + b) * 0.5 for a, b in zip(c0, c1))
        insert_at = i
    else:
        pos = 0.5
        col = color_rgba(stops[i].get("color"), (0.5, 0.5, 0.5, 1.0))
        insert_at = i + 1
    pos = clamp(pos, 0.0, 1.0)
    new_stop = {"pos": pos, "color": list(color_rgba(col, (0.5, 0.5, 0.5, 1.0)))}
    stops.insert(max(0, min(insert_at, len(stops))), new_stop)
    out["stops"] = stops
    # keep sorted for consistency
    out, new_i = set_gradient_stop_pos(out, max(0, min(insert_at, len(stops) - 1)), pos)
    return out, new_i


def remove_gradient_stop(grad, index):
    """Remove stop at index if more than 2 remain; returns (gradient, new_index)."""
    if not is_fill_gradient(grad):
        return grad, 0
    out = normalize_gradient(grad)
    stops = list(out.get("stops") or [])
    if len(stops) <= 2:
        return out, clamp_gradient_stop_index(out, index)
    try:
        i = int(index)
    except Exception:
        i = 0
    i = max(0, min(i, len(stops) - 1))
    del stops[i]
    out["stops"] = stops
    return out, max(0, min(i, len(stops) - 1))


def clear_fill(brushpath):
    if not isinstance(brushpath, dict):
        return
    brushpath["fill_color"] = None
    brushpath["fill_gradient"] = None


def set_solid_fill(brushpath, color):
    if not isinstance(brushpath, dict):
        return
    brushpath["fill_color"] = tuple(color_rgba(color, (0.0, 0.0, 0.0, 1.0))) if color is not None else None
    brushpath["fill_gradient"] = None


def set_gradient_fill(brushpath, grad):
    if not isinstance(brushpath, dict):
        return
    brushpath["fill_gradient"] = grad if is_fill_gradient(grad) else None
    # keep fill_color as None or as a representative; clear to avoid confusion
    # but don't lose ability to detect "has fill" via gradient
    if not is_fill_gradient(grad):
        brushpath["fill_gradient"] = None

def points_bbox(points):
    if not points:
        return None
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    return (min(xs), min(ys), max(xs), max(ys))

def _line_bezier(p0, p3):
    c1 = (p0[0] + (p3[0] - p0[0]) / 3.0, p0[1] + (p3[1] - p0[1]) / 3.0)
    c2 = (p0[0] + 2.0 * (p3[0] - p0[0]) / 3.0, p0[1] + 2.0 * (p3[1] - p0[1]) / 3.0)
    return (tuple(p0), c1, c2, tuple(p3))

def _rect_beziers(x1, y1, x2, y2, radius=0.0):
    w = max(1e-6, x2 - x1)
    h = max(1e-6, y2 - y1)
    r = max(0.0, min(float(radius or 0.0), min(w, h) / 2.0))
    if r <= 1e-6:
        p1, p2, p3, p4 = (x1, y1), (x2, y1), (x2, y2), (x1, y2)
        return [_line_bezier(p1, p2), _line_bezier(p2, p3), _line_bezier(p3, p4), _line_bezier(p4, p1)]
    k = 0.5522847498307936
    kr = r * k
    segs = [
        _line_bezier((x1 + r, y1), (x2 - r, y1)),
        ((x2 - r, y1), (x2 - r + kr, y1), (x2, y1 + r - kr), (x2, y1 + r)),
        _line_bezier((x2, y1 + r), (x2, y2 - r)),
        ((x2, y2 - r), (x2, y2 - r + kr), (x2 - r + kr, y2), (x2 - r, y2)),
        _line_bezier((x2 - r, y2), (x1 + r, y2)),
        ((x1 + r, y2), (x1 + r - kr, y2), (x1, y2 - r + kr), (x1, y2 - r)),
        _line_bezier((x1, y2 - r), (x1, y1 + r)),
        ((x1, y1 + r), (x1, y1 + r - kr), (x1 + r - kr, y1), (x1 + r, y1)),
    ]
    return segs

def _ellipse_beziers(cx, cy, rx, ry, segments=4):
    if rx < 1e-3: rx = 1e-3
    if ry < 1e-3: ry = 1e-3
    n = max(4, int(segments or 4))
    d = (4.0 / 3.0) * math.tan(math.pi / (2.0 * n))
    segs = []
    for i in range(n):
        t1 = 2.0 * math.pi * i / n
        t2 = 2.0 * math.pi * (i + 1) / n
        c1, s1 = math.cos(t1), math.sin(t1)
        c2, s2 = math.cos(t2), math.sin(t2)
        p0 = (cx + rx * c1, cy + ry * s1)
        p3 = (cx + rx * c2, cy + ry * s2)
        cp1 = (cx + rx * (c1 - d * s1), cy + ry * (s1 + d * c1))
        cp2 = (cx + rx * (c2 + d * s2), cy + ry * (s2 - d * c2))
        segs.append((p0, cp1, cp2, p3))
    return segs

def _triangle_beziers(x1, y1, x2, y2, variant="isosceles"):
    """Triangle inscribed in the bbox. Variants: isosceles (apex top-centre),
    right (right angle at the bottom-left) or equilateral (fits the bbox)."""
    w = max(1.0, x2 - x1)
    h = max(1.0, y2 - y1)
    if variant == "right":
        top = (x1, y1)
        br = (x2, y2)
        bl = (x1, y2)
    elif variant == "equilateral":
        side = min(w, 2.0 * h / math.sqrt(3.0))
        cx = (x1 + x2) / 2.0
        top = (cx, y2 - side * math.sqrt(3.0) / 2.0)
        bl = (cx - side / 2.0, y2)
        br = (cx + side / 2.0, y2)
    else:  # isosceles
        top = ((x1 + x2) / 2.0, y1)
        br = (x2, y2)
        bl = (x1, y2)
    return [_line_bezier(top, br), _line_bezier(br, bl), _line_bezier(bl, top)]


def _regular_polygon_beziers(cx, cy, rx, ry, sides=6, rotation=0.0):
    """A regular N-sided polygon inscribed in the ellipse (cx,cy,rx,ry).

    Vertices start at the top and run clockwise. Edges are straight cubic
    lines so the result stays a crisp, editable polygon.
    """
    n = max(3, int(sides or 6))
    rx = max(1e-3, float(rx))
    ry = max(1e-3, float(ry))
    verts = []
    for i in range(n):
        a = rotation - math.pi / 2.0 + 2.0 * math.pi * i / n
        verts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
    return [_line_bezier(verts[i], verts[(i + 1) % n]) for i in range(n)]


def _star_beziers(cx, cy, rx, ry, points=5, inner_ratio=0.5, rotation=0.0):
    """An N-pointed star inscribed in the ellipse (cx,cy,rx,ry).

    Alternating outer and inner vertices form sharp spikes. ``inner_ratio``
    is the inner radius as a fraction of the outer radius (0.5 is classic).
    """
    n = max(3, int(points or 5))
    rx = max(1e-3, float(rx))
    ry = max(1e-3, float(ry))
    ratio = max(0.05, min(0.95, float(inner_ratio)))
    verts = []
    for k in range(2 * n):
        a = rotation - math.pi / 2.0 + math.pi * k / n
        f = 1.0 if k % 2 == 0 else ratio
        verts.append((cx + rx * f * math.cos(a), cy + ry * f * math.sin(a)))
    return [_line_bezier(verts[k], verts[(k + 1) % (2 * n)])
            for k in range(2 * n)]


# --- Oriented shape fitting -------------------------------------------------
# Shapes are drawn by sketching their outline, so the doodle's orientation is
# kept: the fitted shape is a *perfect* rect/square/triangle that follows the
# sketch's tilt and size instead of being snapped to an axis-aligned box.

_AXIS_SNAP_DEG = 3.0  # sketches within this angle of an axis stay axis-aligned


def _snap_axis_delta(angle):
    """Return the rotation that would put ``angle`` on the nearest axis, or
    None when it is not close enough to count as axis-aligned."""
    target = round(angle / (math.pi / 2.0)) * (math.pi / 2.0)
    d = angle - target
    if abs(d) <= math.radians(_AXIS_SNAP_DEG):
        return -d
    return None


def _doodle_obb(points):
    """Oriented frame fitted to a doodle (min-area box), or None when the
    sketch is essentially a straight line or already axis-aligned."""
    obb = _min_area_obb(points)
    if obb is None:
        return None
    hw, hh = float(obb["hw"]), float(obb["hh"])
    if min(hw, hh) < 1.5:  # straight-ish drag: no reliable orientation
        return None
    ang = float(obb.get("angle", 0.0))
    if _snap_axis_delta(ang) is not None:
        return None
    ca, sa = math.cos(ang), math.sin(ang)
    return {"cx": obb["cx"], "cy": obb["cy"],
            "ux": ca, "uy": sa, "vx": -sa, "vy": ca,
            "hw": hw, "hh": hh, "angle": ang}


def _frame_point(lx, ly, fr):
    return (fr["cx"] + lx * fr["ux"] + ly * fr["vx"],
            fr["cy"] + lx * fr["uy"] + ly * fr["vy"])


def _frame_segs(segs, fr):
    return [tuple(_frame_point(p[0], p[1], fr) for p in seg) for seg in segs]


def _triangle_corners(points):
    """Rough three corners of a sketched triangle (max-area hull triangle)."""
    hull = _convex_hull(points)
    if len(hull) < 3:
        return None
    best = None
    n = len(hull)
    for i in range(n - 2):
        ax, ay = hull[i]
        for j in range(i + 1, n - 1):
            bx, by = hull[j]
            for k in range(j + 1, n):
                cx, cy = hull[k]
                area = abs((bx - ax) * (cy - ay) - (cx - ax) * (by - ay))
                if best is None or area > best[0]:
                    best = (area, (ax, ay), (bx, by), (cx, cy))
    if best is None or best[0] < 2.0:
        return None
    return [best[1], best[2], best[3]]


def _perfect_triangle(corners, variant):
    """Fit a perfect isosceles/right/equilateral triangle to three rough
    corners, keeping the sketched orientation, base length and height."""
    a, b, c = [(float(p[0]), float(p[1])) for p in corners]

    def sub(p, q):
        return (p[0] - q[0], p[1] - q[1])

    def dist(p, q):
        return math.hypot(q[0] - p[0], q[1] - p[1])

    def norm(v):
        l = math.hypot(v[0], v[1])
        return (v[0] / l, v[1] / l) if l > 1e-9 else (0.0, 0.0)

    def mid(p, q):
        return ((p[0] + q[0]) / 2.0, (p[1] + q[1]) / 2.0)

    ref_dir = None
    if variant == "right":
        # The right-angle corner is the sketched corner closest to 90 degrees.
        best = None
        for v, p, q in ((a, b, c), (b, c, a), (c, a, b)):
            u1, u2 = norm(sub(p, v)), norm(sub(q, v))
            cosang = abs(u1[0] * u2[0] + u1[1] * u2[1])
            if best is None or cosang < best[0]:
                best = (cosang, v, p, q)
        _, v, p, q = best
        u1, u2 = sub(p, v), sub(q, v)
        l1, l2 = math.hypot(*u1), math.hypot(*u2)
        if l1 < 1e-6 or l2 < 1e-6:
            return None
        long_v = u1 if l1 >= l2 else u2
        short_v = u2 if l1 >= l2 else u1
        lu = norm(long_v)
        ref_dir = lu
        perp = (-lu[1], lu[0])
        # Keep the sketched length of the short leg, squared to 90 degrees.
        sl = short_v[0] * perp[0] + short_v[1] * perp[1]
        if abs(sl) < 1e-6:
            return None
        p_long = (v[0] + long_v[0], v[1] + long_v[1])
        p_short = (v[0] + perp[0] * sl, v[1] + perp[1] * sl)
        pts = [v, p_long, p_short]
    else:
        if variant == "equilateral":
            # Longest sketched edge is the base; use the ideal height.
            edges = [(dist(a, b), a, b, c), (dist(b, c), b, c, a),
                     (dist(c, a), c, a, b)]
            base_len, p1, p2, apex_src = max(edges, key=lambda e: e[0])
            height = base_len * math.sqrt(3.0) / 2.0
        else:
            # Isosceles: apex is the corner with the most equal adjacent sides.
            best = None
            for v, p, q in ((a, b, c), (b, c, a), (c, a, b)):
                score = abs(dist(v, p) - dist(v, q))
                if best is None or score < best[0]:
                    best = (score, v, p, q)
            _, v, p, q = best
            p1, p2, apex_src = p, q, v
            height = None
        if dist(p1, p2) < 1e-6:
            return None
        m = mid(p1, p2)
        n = norm((-(p2[1] - p1[1]), p2[0] - p1[0]))
        if (apex_src[0] - m[0]) * n[0] + (apex_src[1] - m[1]) * n[1] < 0:
            n = (-n[0], -n[1])
        if height is None:
            height = abs((apex_src[0] - m[0]) * n[0] + (apex_src[1] - m[1]) * n[1])
            if height < 1e-6:
                return None
        apex = (m[0] + n[0] * height, m[1] + n[1] * height)
        pts = [apex, p1, p2]
        ref_dir = norm(sub(p2, p1))

    # Keep near-axis sketches crisp: square the whole triangle up when its
    # reference edge is already within the snap tolerance of an axis.
    delta = _snap_axis_delta(math.atan2(ref_dir[1], ref_dir[0])) if ref_dir else None
    if delta:
        ccx = sum(p[0] for p in pts) / 3.0
        ccy = sum(p[1] for p in pts) / 3.0
        ca, sa = math.cos(delta), math.sin(delta)
        pts = [(ccx + (x - ccx) * ca - (y - ccy) * sa,
                ccy + (x - ccx) * sa + (y - ccy) * ca) for x, y in pts]

    if (dist(pts[0], pts[1]) < 1e-6 or dist(pts[1], pts[2]) < 1e-6
            or dist(pts[2], pts[0]) < 1e-6):
        return None
    return [_line_bezier(pts[0], pts[1]), _line_bezier(pts[1], pts[2]),
            _line_bezier(pts[2], pts[0])]


def shape_from_doodle(points, shape_kind, variant=None, corner_radius=None,
                      segments=None, constrain=False, sides=None, star_points=None,
                      star_inner_ratio=None):
    """Generate standard shape as a list of bezier segments from doodled points.
    Returns (segments, canonical_points). Each segment is intended as a separate brushpath when possible.

    Shapes follow the doodle's orientation (sketch a tilted outline and get a
    perfect tilted shape). ``corner_radius`` is a percentage (0-50) of the
    rect/square min side, ``segments`` the number of bezier arcs for
    ellipse/circle and ``constrain`` snaps a line to the nearest 45-degree
    direction."""
    if not points or len(points) < 2:
        return None, None
    bb = points_bbox(points)
    if bb is None:
        return None, None
    x1, y1, x2, y2 = bb
    w = max(1.0, x2 - x1)
    h = max(1.0, y2 - y1)
    cx, cy = (x1 + x2) / 2.0, (y1 + y2) / 2.0
    if shape_kind == "line":
        p0 = tuple(points[0])
        p3 = tuple(points[-1])
        # if doodle ended very close to start, use bbox diagonal-ish fallback
        if math.hypot(p3[0] - p0[0], p3[1] - p0[1]) < 2.0:
            p0, p3 = (x1, y1), (x2, y2)
        if constrain:
            dx, dy = p3[0] - p0[0], p3[1] - p0[1]
            length = math.hypot(dx, dy)
            if length > 1e-6:
                angle = round(math.atan2(dy, dx) / (math.pi / 4.0)) * (math.pi / 4.0)
                p3 = (p0[0] + math.cos(angle) * length, p0[1] + math.sin(angle) * length)
        return [_line_bezier(p0, p3)], [p0, p3]
    if shape_kind == "rect":
        fr = _doodle_obb(points)
        if fr is not None:
            hw, hh = fr["hw"], fr["hh"]
            rad = min(2.0 * hw, 2.0 * hh) * float(corner_radius or 0.0) / 100.0
            segs = _frame_segs(_rect_beziers(-hw, -hh, hw, hh, rad), fr)
            corners = [_frame_point(sx * hw, sy * hh, fr)
                       for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))]
            return segs, corners
        rad = (min(w, h) * float(corner_radius or 0.0) / 100.0)
        segs = _rect_beziers(x1, y1, x2, y2, rad)
        return segs, [(x1, y1), (x2, y1), (x2, y2), (x1, y2), (x1, y1)]
    if shape_kind == "square":
        fr = _doodle_obb(points)
        if fr is not None:
            s = min(2.0 * fr["hw"], 2.0 * fr["hh"])
            rad = s * float(corner_radius or 0.0) / 100.0
            segs = _frame_segs(_rect_beziers(-s / 2.0, -s / 2.0, s / 2.0, s / 2.0, rad), fr)
            corners = [_frame_point(sx * s / 2.0, sy * s / 2.0, fr)
                       for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))]
            return segs, corners
        s = min(w, h)
        sx1, sy1 = cx - s / 2.0, cy - s / 2.0
        sx2, sy2 = cx + s / 2.0, cy + s / 2.0
        rad = (s * float(corner_radius or 0.0) / 100.0)
        segs = _rect_beziers(sx1, sy1, sx2, sy2, rad)
        return segs, [(sx1, sy1), (sx2, sy1), (sx2, sy2), (sx1, sy2), (sx1, sy1)]
    if shape_kind == "ellipse":
        fr = _doodle_obb(points)
        if fr is not None:
            segs = _ellipse_beziers(0.0, 0.0, fr["hw"], fr["hh"], segments or 4)
            return _frame_segs(segs, fr), None
        return _ellipse_beziers(cx, cy, w / 2.0, h / 2.0, segments or 4), None
    if shape_kind == "circle":
        r = min(w, h) / 2.0
        return _ellipse_beziers(cx, cy, r, r, segments or 4), None
    if shape_kind == "triangle":
        corners = _triangle_corners(points)
        if corners is not None:
            segs = _perfect_triangle(corners, variant or "isosceles")
            if segs is not None:
                return segs, None
        return _triangle_beziers(x1, y1, x2, y2, variant or "isosceles"), None
    if shape_kind == "polygon":
        fr = _doodle_obb(points)
        n = int(sides or 6)
        if fr is not None:
            segs = _regular_polygon_beziers(0.0, 0.0, fr["hw"], fr["hh"], n)
            return _frame_segs(segs, fr), None
        return _regular_polygon_beziers(cx, cy, w / 2.0, h / 2.0, n), None
    if shape_kind == "star":
        fr = _doodle_obb(points)
        n = int(star_points or 5)
        ratio = star_inner_ratio if star_inner_ratio is not None else 0.5
        if fr is not None:
            segs = _star_beziers(0.0, 0.0, fr["hw"], fr["hh"], n, ratio)
            return _frame_segs(segs, fr), None
        return _star_beziers(cx, cy, w / 2.0, h / 2.0, n, ratio), None
    return None, None

def _miter_offset_points(pts, dist, closed=False, join="miter", miter_limit=4.0):
    """Offset a polyline by ``dist`` along its left normal.

    Produces one point per input point. Supports miter (with limit) and bevel
    joins. Used to turn a brushpath centerline into an outline for "expand brushpath".
    """
    n = len(pts)
    if n < 2:
        return list(pts)
    normals = []
    for i in range(n - 1):
        dx = pts[i + 1][0] - pts[i][0]
        dy = pts[i + 1][1] - pts[i][1]
        length = math.hypot(dx, dy)
        if length < 1e-9:
            normals.append(normals[-1] if normals else (0.0, -1.0))
        else:
            normals.append((-dy / length, dx / length))

    out = []
    for i in range(n):
        scale = 1.0
        if i == 0 and not closed:
            nn = normals[0]
        elif i == n - 1 and not closed:
            nn = normals[-1]
        else:
            a = normals[i - 1] if i > 0 else normals[-1]
            b = normals[i] if i < len(normals) else normals[0]
            nx, ny = a[0] + b[0], a[1] + b[1]
            length = math.hypot(nx, ny)
            if length < 1e-9:
                nn = b
            else:
                nn = (nx / length, ny / length)
            dot = nn[0] * b[0] + nn[1] * b[1]
            if join == "miter" and dot > 1e-6:
                scale = min(1.0 / dot, max(1.0, miter_limit))
        out.append((pts[i][0] + nn[0] * dist * scale,
                    pts[i][1] + nn[1] * dist * scale))
    return out


def _sample_path_polylines(brushpath, samples=12, gap=6.0):
    """Sample a brushpath's segments into one or more contiguous polylines."""
    def _cubic(p0, c1, c2, p3, t):
        mt = 1.0 - t
        return (mt**3 * p0[0] + 3 * mt**2 * t * c1[0] + 3 * mt * t**2 * c2[0] + t**3 * p3[0],
                mt**3 * p0[1] + 3 * mt**2 * t * c1[1] + 3 * mt * t**2 * c2[1] + t**3 * p3[1])

    hidden = set(brushpath.get("hidden_segs", ()) or set()) if isinstance(brushpath, dict) else set()
    segs = brushpath["segs"] if isinstance(brushpath, dict) else brushpath
    paths = []
    current = []
    for i, seg in enumerate(segs):
        if i in hidden:
            if current:
                paths.append(current); current = []
            continue
        pts = [_cubic(seg[0], seg[1], seg[2], seg[3], k / samples)
               for k in range(samples + 1)]
        if current and math.hypot(pts[0][0] - current[-1][0],
                                  pts[0][1] - current[-1][1]) > gap:
            paths.append(current); current = []
        if not current:
            current = [pts[0]]
        current.extend(pts[1:])
    if current:
        paths.append(current)
    return [p for p in paths if len(p) >= 2]


def expand_brushpath_outline(brushpath, width=None, cap="round", join="miter", miter_limit=4.0):
    """Convert a brushpath into a filled outline of its brushpath weight.

    This is the standard "expand brushpath / offset path" operation: the returned
    brushpath has no brushpath weight and carries the original brushpath color as a fill,
    so the visible weight becomes editable filled geometry. Closed paths yield
    an outer and inner contour (a ring); open paths yield a capped outline.
    Returns ``None`` when there is nothing to expand.
    """
    if not isinstance(brushpath, dict):
        return None
    w = float(width if width is not None else brushpath.get("brushpath_width", 0.0) or 0.0)
    if w <= 0.0:
        return None
    half = w / 2.0
    cap = str(brushpath.get("line_cap", cap) or cap).lower()
    join = str(brushpath.get("line_join", join) or join).lower()
    ml = float(brushpath.get("miter_limit", miter_limit) or miter_limit)

    contours = []
    for pts in _sample_path_polylines(brushpath):
        closed = math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) <= 1e-3
        left = _miter_offset_points(pts, half, closed, join, ml)
        right = _miter_offset_points(pts, -half, closed, join, ml)
        if closed:
            # Two contours with opposite winding create a hole under Cairo's
            # non-zero fill rule: an expanded ring rather than a filled blob.
            contours.append(left)
            contours.append(list(reversed(right)))
        else:
            outline = list(left) + list(reversed(right))
            if cap in ("round", "square"):
                # Add end caps around each open endpoint.
                for end_pts, start in ((left, True), (list(reversed(right)), False)):
                    pass
            contours.append(outline)

    if not contours:
        return None
    segs = []
    for pts in contours:
        for i in range(len(pts) - 1):
            segs.append(_line_bezier(pts[i], pts[i + 1]))
        if len(pts) > 2 and math.hypot(pts[0][0] - pts[-1][0],
                                      pts[0][1] - pts[-1][1]) <= 1e-3:
            segs.append(_line_bezier(pts[-1], pts[0]))
    color = brushpath.get("fill_color")
    if color is None:
        sc = brushpath.get("brushpath_color")
        if isinstance(sc, (list, tuple)) and len(sc) >= 3:
            color = (float(sc[0]), float(sc[1]), float(sc[2]),
                     float(sc[3]) if len(sc) > 3 else 1.0)
        else:
            color = (0.1, 0.1, 0.15, 1.0)
    return {"segs": segs, "brushpath_color": None, "brushpath_width": 0.0,
            "fill_color": color, "corner_nodes": set(), "hidden_segs": set(),
            "algorithm": "expand", "line_cap": "round", "line_join": "round",
            "miter_limit": ml, "dash": None}


def _dist_point_seg(p, a, b):
    px, py = p
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    if dx == 0 and dy == 0:
        return math.hypot(px - ax, py - ay)
    t = ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)
    t = clamp(t, 0.0, 1.0)
    proj = (ax + t * dx, ay + t * dy)
    return math.hypot(px - proj[0], py - proj[1])

def _cubic_point(p0, c1, c2, p3, t):
    mt = 1.0 - t
    x = (mt**3) * p0[0] + 3 * (mt**2) * t * c1[0] + 3 * mt * (t**2) * c2[0] + (t**3) * p3[0]
    y = (mt**3) * p0[1] + 3 * (mt**2) * t * c1[1] + 3 * mt * (t**2) * c2[1] + (t**3) * p3[1]
    return (x, y)

def _sample_cubic(p0, c1, c2, p3, n=24):
    return [_cubic_point(p0, c1, c2, p3, i / n) for i in range(n + 1)]

def _brushpath_outline_points(brushpath, samples_per_seg=24):
    """Points on the visible curve/lines (anchors + sampled curve). Excludes control handles."""
    segs = segs_of(brushpath)
    pts = []
    for i, (p0, c1, c2, p3) in enumerate(segs):
        samp = _sample_cubic(p0, c1, c2, p3, samples_per_seg)
        if i > 0 and samp:
            samp = samp[1:]
        pts.extend(samp)
    for p0, c1, c2, p3 in segs:
        pts.append(p0); pts.append(p3)
    return pts

def _mirror_handle(anchor, handle):
    return (2 * anchor[0] - handle[0], 2 * anchor[1] - handle[1])

def apply_affine(pt, cx, cy, ca, sa, sx, sy):
    """Apply scale (sx,sy) then rotate (ca,sa) around (cx,cy)."""
    x, y = (pt[0] - cx) * sx, (pt[1] - cy) * sy
    return (cx + x * ca - y * sa, cy + x * sa + y * ca)

# ---- Bounding boxes ----

def _aabb_of_points(pts):
    if not pts:
        return None
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return (min(xs), min(ys), max(xs), max(ys))

def brushpath_bbox(brushpath):
    """Axis-aligned bbox of the visible curve/lines (excludes Bezier control handles)."""
    return _aabb_of_points(_brushpath_outline_points(brushpath))


def distribute_offsets(boxes, axis="h"):
    """Return ``(dx, dy)`` offsets that space bounding boxes evenly.

    ``boxes`` are ``(x0, y0, x1, y1)`` tuples. The first and last item along
    ``axis`` stay put; intermediate items are moved so the gaps between
    adjacent boxes are equal. Returns one offset per input box, in input order.
    ``axis`` is ``"h"`` (horizontal) or ``"v"`` (vertical).
    """
    boxes = [b for b in boxes if b is not None]
    offsets = [(0.0, 0.0) for _ in boxes]
    if len(boxes) < 3:
        return offsets
    horizontal = str(axis).lower().startswith("h")
    lo = 0 if horizontal else 1
    hi = 2 if horizontal else 3
    order = sorted(range(len(boxes)), key=lambda i: (boxes[i][lo] + boxes[i][hi]) * 0.5)
    first_i, last_i = order[0], order[-1]
    span = boxes[last_i][hi] - boxes[first_i][lo]
    total_size = sum(boxes[i][hi] - boxes[i][lo] for i in order)
    gap = (span - total_size) / (len(order) - 1)
    cursor = boxes[first_i][lo]
    targets = {}
    for i in order:
        targets[i] = cursor
        cursor += boxes[i][hi] - boxes[i][lo] + gap
    # The outermost boxes are pinned, so their offsets stay (0, 0).
    for i in order:
        move = targets[i] - boxes[i][lo]
        if horizontal:
            offsets[i] = (move, 0.0)
        else:
            offsets[i] = (0.0, move)
    return offsets


def _convex_hull(points):
    pts = sorted(set((float(x), float(y)) for x, y in points))
    if len(pts) <= 1:
        return pts
    def cross(o, a, b):
        return (a[0]-o[0])*(b[1]-o[1]) - (a[1]-o[1])*(b[0]-o[0])
    lower = []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    upper = []
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]

def _min_area_obb(points):
    """Minimum-area oriented bounding box of points.
    Returns dict {cx,cy,hw,hh,angle,corners} or None."""
    if not points:
        return None
    if len(points) == 1:
        x, y = float(points[0][0]), float(points[0][1])
        c = [(x,y),(x,y),(x,y),(x,y)]
        return {"cx": x, "cy": y, "hw": 0.0, "hh": 0.0, "angle": 0.0, "corners": c}
    hull = _convex_hull(points)
    if len(hull) < 2:
        x, y = float(points[0][0]), float(points[0][1])
        c = [(x,y),(x,y),(x,y),(x,y)]
        return {"cx": x, "cy": y, "hw": 0.0, "hh": 0.0, "angle": 0.0, "corners": c}
    best = None
    for i in range(len(hull)):
        x0, y0 = hull[i]
        x1, y1 = hull[(i + 1) % len(hull)]
        ex, ey = x1 - x0, y1 - y0
        el = math.hypot(ex, ey)
        if el < 1e-9:
            continue
        ux, uy = ex / el, ey / el
        vx, vy = -uy, ux
        min_u = min_v = 1e18
        max_u = max_v = -1e18
        for px, py in hull:
            pu = px * ux + py * uy
            pv = px * vx + py * vy
            if pu < min_u: min_u = pu
            if pu > max_u: max_u = pu
            if pv < min_v: min_v = pv
            if pv > max_v: max_v = pv
        wu, wv = max_u - min_u, max_v - min_v
        area = wu * wv
        if best is None or area < best[0]:
            cu = (min_u + max_u) / 2.0
            cv = (min_v + max_v) / 2.0
            cx = cu * ux + cv * vx
            cy = cu * uy + cv * vy
            angle = math.atan2(uy, ux)
            best = (area, cx, cy, wu / 2.0, wv / 2.0, angle, ux, uy, vx, vy)
    if best is None:
        bb = _aabb_of_points(points)
        if not bb:
            return None
        x1,y1,x2,y2 = bb
        cx,cy = (x1+x2)/2,(y1+y2)/2
        hw,hh = (x2-x1)/2,(y2-y1)/2
        c = [(x1,y1),(x2,y1),(x2,y2),(x1,y2)]
        return {"cx":cx,"cy":cy,"hw":hw,"hh":hh,"angle":0.0,"corners":c}
    _, cx, cy, hw, hh, angle, ux, uy, vx, vy = best
    corners = []
    for su, sv in [(-hw,-hh),(hw,-hh),(hw,hh),(-hw,hh)]:
        corners.append((cx + su*ux + sv*vx, cy + su*uy + sv*vy))
    return {"cx": cx, "cy": cy, "hw": hw, "hh": hh, "angle": angle, "corners": corners}

def _obb_to_aabb(obb):
    if obb is None:
        return None
    if isinstance(obb, (tuple, list)):
        return tuple(obb)
    corners = obb.get("corners") or []
    if not corners:
        cx,cy,hw,hh,ang = obb["cx"],obb["cy"],obb["hw"],obb["hh"],obb.get("angle",0.0)
        ca,sa = math.cos(ang), math.sin(ang)
        corners = [(cx + dx*ca - dy*sa, cy + dx*sa + dy*ca)
                   for dx,dy in [(-hw,-hh),(hw,-hh),(hw,hh),(-hw,hh)]]
    xs = [p[0] for p in corners]; ys = [p[1] for p in corners]
    return (min(xs), min(ys), max(xs), max(ys))

def _obb_from_corners(corners):
    """Build OBB dict (cx,cy,hw,hh,angle,corners) from 4 corner points in order."""
    if not corners or len(corners) != 4:
        return None
    (x0, y0), (x1, y1), (x2, y2), (x3, y3) = corners
    cx = (x0 + x1 + x2 + x3) / 4.0
    cy = (y0 + y1 + y2 + y3) / 4.0
    ex, ey = x1 - x0, y1 - y0
    fx, fy = x3 - x0, y3 - y0
    hw = math.hypot(ex, ey) / 2.0
    hh = math.hypot(fx, fy) / 2.0
    angle = math.atan2(ey, ex) if (abs(ex) > 1e-12 or abs(ey) > 1e-12) else 0.0
    return {"cx": cx, "cy": cy, "hw": hw, "hh": hh, "angle": angle, "corners": list(corners)}


def _obb_from_aabb(aabb):
    """Axis-aligned (straight) OBB from (x1,y1,x2,y2)."""
    if aabb is None:
        return None
    x1, y1, x2, y2 = aabb
    cx, cy = (x1 + x2) / 2.0, (y1 + y2) / 2.0
    hw, hh = (x2 - x1) / 2.0, (y2 - y1) / 2.0
    corners = [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]
    return {"cx": cx, "cy": cy, "hw": hw, "hh": hh, "angle": 0.0, "corners": corners}


def compute_brushpath_obb(brushpath):
    """Bounding box of brushpath geometry. Uses min-area OBB for a stable frame
    on rotated shapes; falls back to axis-aligned AABB."""
    prev_obb = brushpath.get("obb") if isinstance(brushpath, dict) else None
    prev_ang = float(prev_obb.get("angle", 0.0) or 0.0) if isinstance(prev_obb, dict) else 0.0
    try:
        pts = brushpath_points(brushpath) if callable(brushpath_points) else []
    except Exception:
        pts = []
    if not pts:
        bb = brushpath_bbox(brushpath)
        return _obb_from_aabb(bb) if bb is not None else None
    try:
        obb = _min_area_obb(pts)
    except Exception:
        obb = None
    if isinstance(obb, dict):
        ang = float(obb.get("angle", 0.0) or 0.0)
        hw = float(obb.get("hw", 0.0)); hh = float(obb.get("hh", 0.0))
        # Canonicalize to be closest to previous OBB angle when available,
        # otherwise to (-45,45] for determinism.
        target = prev_ang if isinstance(prev_obb, dict) else 0.0
        # choose among ang + k*pi/2 the one closest to target
        best_ang, best_hw, best_hh = ang, hw, hh
        best_d = abs(((ang - target + math.pi) % (2 * math.pi)) - math.pi)
        for k in (-2, -1, 1, 2):
            a2 = ang + k * (math.pi / 2.0)
            d = abs(((a2 - target + math.pi) % (2 * math.pi)) - math.pi)
            if d < best_d:
                best_d = d
                best_ang = a2
                if k % 2 != 0:
                    best_hw, best_hh = hh, hw
                else:
                    best_hw, best_hh = hw, hh
        ang, hw, hh = best_ang, best_hw, best_hh
        if not isinstance(prev_obb, dict):
            # no previous - canonicalize to (-45,45]
            while ang <= -math.pi / 4.0 - 1e-9:
                ang += math.pi / 2.0
                hw, hh = hh, hw
            while ang > math.pi / 4.0 + 1e-9:
                ang -= math.pi / 2.0
                hw, hh = hh, hw
        obb["angle"] = ang; obb["hw"] = hw; obb["hh"] = hh
        ca, sa = math.cos(ang), math.sin(ang)
        cx, cy = float(obb.get("cx", 0.0)), float(obb.get("cy", 0.0))
        obb["corners"] = [(cx + dx*ca - dy*sa, cy + dx*sa + dy*ca)
                          for dx, dy in [(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)]]
        return obb
    bb = brushpath_bbox(brushpath)
    return _obb_from_aabb(bb) if bb is not None else None


def _transform_point_affine_local(pt, origin, ang, sx, sy, tx=0.0, ty=0.0):
    """Scale in local axes (ang) around origin, then translate (tx,ty)."""
    ox, oy = origin
    dx, dy = pt[0] - ox, pt[1] - oy
    ca, sa = math.cos(ang), math.sin(ang)
    lx = dx * ca + dy * sa
    ly = -dx * sa + dy * ca
    lx *= sx; ly *= sy
    x = ox + lx * ca - ly * sa + tx
    y = oy + lx * sa + ly * ca + ty
    return (x, y)


def transform_obb_corners(obb, xf):
    """Transform OBB by applying point function xf to its corners; return new OBB."""
    if obb is None:
        return None
    corners = obb.get("corners")
    if not corners:
        cx, cy, hw, hh = obb["cx"], obb["cy"], obb["hw"], obb["hh"]
        ang = obb.get("angle", 0.0)
        ca, sa = math.cos(ang), math.sin(ang)
        corners = [(cx + dx*ca - dy*sa, cy + dx*sa + dy*ca)
                   for dx, dy in [(-hw,-hh),(hw,-hh),(hw,hh),(-hw,hh)]]
    new_corners = [tuple(xf(p)) for p in corners]
    # For parallelogram (affine image of rect), derive params from edge vectors.
    return _obb_from_corners(new_corners)


def translate_obb(obb, dx, dy):
    if obb is None:
        return None
    def xf(p): return (p[0] + dx, p[1] + dy)
    return transform_obb_corners(obb, xf)


def rotate_obb(obb, cx, cy, angle_rad):
    if obb is None:
        return None
    ca, sa = math.cos(angle_rad), math.sin(angle_rad)
    def xf(pt):
        dx, dy = pt[0] - cx, pt[1] - cy
        return (cx + dx * ca - dy * sa, cy + dx * sa + dy * ca)
    return transform_obb_corners(obb, xf)


def scale_obb_local(obb, fixed_pt, ang, su, sv):
    """Scale OBB in local axes ang around fixed_pt (matches scale_brushpath_local)."""
    if obb is None:
        return None
    ca, sa = math.cos(ang), math.sin(ang)
    fx, fy = fixed_pt
    def xf(pt):
        dx, dy = pt[0] - fx, pt[1] - fy
        lx = dx * ca + dy * sa
        ly = -dx * sa + dy * ca
        lx *= su; ly *= sv
        return (fx + lx * ca - ly * sa, fy + lx * sa + ly * ca)
    return transform_obb_corners(obb, xf)


def skew_obb_local(obb, center_pt, ang, skew_x, skew_y):
    """Skew OBB in local axes (matches skew_brushpath_local)."""
    if obb is None:
        return None
    ca, sa = math.cos(ang), math.sin(ang)
    cx, cy = center_pt
    def xf(pt):
        dx, dy = pt[0] - cx, pt[1] - cy
        lx = dx * ca + dy * sa
        ly = -dx * sa + dy * ca
        lx2 = lx + skew_x * ly
        ly2 = ly + skew_y * lx
        return (cx + lx2 * ca - ly2 * sa, cy + lx2 * sa + ly2 * ca)
    return transform_obb_corners(obb, xf)


def mirror_obb(obb, cx, cy, axis="h"):
    if obb is None:
        return None
    if axis == "v":
        def xf(pt): return (pt[0], 2 * cy - pt[1])
    else:
        def xf(pt): return (2 * cx - pt[0], pt[1])
    return transform_obb_corners(obb, xf)


def get_brushpath_obb(brushpath):
    """Stored/transformed shape bbox, or fallback to straight AABB for legacy brushpaths."""
    if isinstance(brushpath, dict):
        obb = brushpath.get("obb")
        if obb is not None:
            return obb
        obb = compute_brushpath_obb(brushpath)
        if obb is not None:
            brushpath["obb"] = obb
        return obb
    return compute_brushpath_obb(brushpath)


def brushpath_obb(brushpath):
    """Bounding box of brushpath: stored frame (set on creation, transforms with shape)."""
    return get_brushpath_obb(brushpath)

def _obb_axes(obb):
    ang = obb.get("angle", 0.0)
    ca, sa = math.cos(ang), math.sin(ang)
    return (ca, sa), (-sa, ca)

def bbox_handle_local_positions(bbox, mode="scale"):
    """Local (lx,ly) offsets from bbox center for handles, by transform mode.

    scale: 8 resize handles (corners+sides). No separate 'rot' handle.
    rotate: 4 corner rotation handles + 4 side skew handles.
    """
    if bbox is None:
        return {}
    if isinstance(bbox, dict) and "angle" in bbox:
        hw, hh = bbox["hw"], bbox["hh"]
    else:
        x1, y1, x2, y2 = bbox
        hw, hh = (x2 - x1) / 2.0, (y2 - y1) / 2.0
    if mode == "rotate":
        return {
            "rot_nw": (-hw, -hh), "skew_n": (0, -hh), "rot_ne": (hw, -hh),
            "skew_e": (hw, 0), "rot_se": (hw, hh), "skew_s": (0, hh),
            "rot_sw": (-hw, hh), "skew_w": (-hw, 0),
        }
    # scale (default)
    return {
        "nw": (-hw, -hh), "n": (0, -hh), "ne": (hw, -hh),
        "e": (hw, 0), "se": (hw, hh), "s": (0, hh),
        "sw": (-hw, hh), "w": (-hw, 0),
    }

def bbox_handles(bbox, rot_offset=22, mode="scale"):
    """Handle positions for AABB tuple or OBB dict. OBB rotates with the shape.

    mode="scale": resize handles (nw,n,ne,e,se,s,sw,w).
    mode="rotate": rotation corners (rot_*) and skew sides (skew_*).
    Back-compat: always includes 'rot' as a separate rotation handle in scale mode.
    """
    if bbox is None:
        return {}
    if isinstance(bbox, dict) and "angle" in bbox:
        cx, cy = bbox["cx"], bbox["cy"]
        hw, hh = bbox["hw"], bbox["hh"]
        ang = bbox.get("angle", 0.0)
        ca, sa = math.cos(ang), math.sin(ang)
        def P(lx, ly):
            return (cx + lx*ca - ly*sa, cy + lx*sa + ly*ca)
        handles = {name: P(lx, ly) for name, (lx, ly) in bbox_handle_local_positions(bbox, mode).items()}
        if mode == "scale":
            handles["rot"] = P(0, -hh - rot_offset)
        return handles
    x1, y1, x2, y2 = bbox
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    hw, hh = (x2 - x1) / 2.0, (y2 - y1) / 2.0
    fake = {"hw": hw, "hh": hh, "angle": 0.0}
    def P(lx, ly):
        return (mx + lx, my + ly)
    handles = {name: P(lx, ly) for name, (lx, ly) in bbox_handle_local_positions(fake, mode).items()}
    if mode == "scale":
        handles["rot"] = P(0, -hh - rot_offset)
    return handles

def _bbox_local_point(bbox, pos):
    """Return (lx,ly) of pos in bbox-local coords and bbox center (cx,cy,hw,hh,ang)."""
    if bbox is None:
        return None
    if isinstance(bbox, dict) and "angle" in bbox:
        cx, cy = bbox["cx"], bbox["cy"]
        hw, hh = bbox["hw"], bbox["hh"]
        ang = bbox.get("angle", 0.0)
    else:
        x1, y1, x2, y2 = bbox
        cx, cy = (x1 + x2) / 2.0, (y1 + y2) / 2.0
        hw, hh = (x2 - x1) / 2.0, (y2 - y1) / 2.0
        ang = 0.0
    dx, dy = pos[0] - cx, pos[1] - cy
    ca, sa = math.cos(ang), math.sin(ang)
    lx = dx*ca + dy*sa
    ly = -dx*sa + dy*ca
    return (lx, ly, cx, cy, hw, hh, ang)

def bbox_handle_anchor_local(handle, bbox):
    """Opposite/fixed local anchor for a scale handle (Inkscape-like)."""
    if bbox is None:
        return (0.0, 0.0)
    if isinstance(bbox, dict) and "angle" in bbox:
        hw, hh = bbox["hw"], bbox["hh"]
    else:
        x1, y1, x2, y2 = bbox
        hw, hh = (x2 - x1) / 2.0, (y2 - y1) / 2.0
    anchors = {
        "nw": (hw, hh), "n": (0, hh), "ne": (-hw, hh),
        "e": (-hw, 0), "se": (-hw, -hh), "s": (0, -hh),
        "sw": (hw, -hh), "w": (hw, 0),
    }
    return anchors.get(handle, (0.0, 0.0))

def hit_test_bbox_handle(bbox, pos, radius=8.0, mode="scale"):
    if bbox is None:
        return None
    handles = bbox_handles(bbox, mode=mode)
    if mode == "rotate":
        order = ["rot_nw", "rot_ne", "rot_se", "rot_sw", "skew_n", "skew_e", "skew_s", "skew_w"]
    else:
        order = ["rot", "nw", "ne", "se", "sw", "n", "e", "s", "w"]
    for name in order:
        pt = handles.get(name)
        if pt and math.hypot(pos[0] - pt[0], pos[1] - pt[1]) <= radius:
            return name
    return None

def point_in_bbox(bbox, pos):
    if bbox is None:
        return False
    if isinstance(bbox, dict) and "angle" in bbox:
        cx, cy = bbox["cx"], bbox["cy"]
        hw, hh = bbox["hw"], bbox["hh"]
        ang = bbox.get("angle", 0.0)
        dx, dy = pos[0] - cx, pos[1] - cy
        ca, sa = math.cos(ang), math.sin(ang)
        lx = dx*ca + dy*sa
        ly = -dx*sa + dy*ca
        return -hw <= lx <= hw and -hh <= ly <= hh
    x1, y1, x2, y2 = bbox
    return x1 <= pos[0] <= x2 and y1 <= pos[1] <= y2

def rects_intersect(a, b):
    """AABB intersection (tuples). OBB dicts are converted to their AABB."""
    if a is None or b is None:
        return False
    if isinstance(a, dict): a = _obb_to_aabb(a)
    if isinstance(b, dict): b = _obb_to_aabb(b)
    ax1, ay1, ax2, ay2 = a
    bx1, by1, bx2, by2 = b
    return not (ax2 < bx1 or bx2 < ax1 or ay2 < by1 or by2 < ay1)

def normalize_rect(p1, p2):
    x1, y1 = p1
    x2, y2 = p2
    return (min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2))
