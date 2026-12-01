"""Controller: Bezier pen tool (extracted from app_controller for SRP).

Operates on typed ``ToolState`` / ``DocumentState`` / ``SelectionState`` with
services passed explicitly (Phase 1: no ctx bag).
"""
import math


def cancel(tools):
    tools.bezier_pen = None


def finish(tools, document, selection, push_undo, new_brushpath,
           close_shape_if_needed, join_brushpaths, close_path=False):
    """Finalize active Bezier pen path into a brushpath. Returns True if created."""
    bp = tools.bezier_pen
    tools.bezier_pen = None
    if not bp:
        return False
    nodes = list(bp.get("nodes") or [])
    if len(nodes) < 2:
        return False
    segs = []
    n = len(nodes)
    last = n if close_path and n >= 3 else n - 1
    for i in range(last):
        a = nodes[i]
        b = nodes[(i + 1) % n]
        p0 = tuple(a["pt"]); p3 = tuple(b["pt"])
        c1 = tuple(a.get("h_out") or a["pt"])
        c2 = tuple(b.get("h_in") or b["pt"])
        segs.append((p0, c1, c2, p3))
    if not segs:
        return False
    push_undo()
    algo_name = "pen"
    st = new_brushpath(segs, algorithm=algo_name)
    st["components"] = [{
        "raw_points": [tuple(a["pt"]) for a in nodes],
        "draw_max_points": len(nodes),
        "algorithm": algo_name,
        "segs": list(segs),
    }]
    if close_path and n >= 3:
        st = close_shape_if_needed(st)
    document.brushpaths.append(st)
    if tools.join_on_snap:
        document.brushpaths = join_brushpaths(document.brushpaths)
    selection.selected_shapes.clear()
    selection.selected_point = None
    selection.selected_brushpath = None
    selection.selected_brushpaths.clear()
    return True


def add_node(tools, pos):
    """Add a new node at pos and start dragging its inner controls."""
    pt = tuple(pos)
    if tools.bezier_pen is None:
        tools.bezier_pen = {"nodes": [], "dragging": False, "mouse_down": True,
                            "down_pos": pt, "preview_pt": pt, "dragging_first": False}
    tools.bezier_pen.setdefault("nodes", [])
    tools.bezier_pen["nodes"].append({"pt": pt, "h_in": pt, "h_out": pt, "smooth": False})
    tools.bezier_pen["dragging"] = True
    tools.bezier_pen["mouse_down"] = True
    tools.bezier_pen["down_pos"] = pt
    tools.bezier_pen["preview_pt"] = pt
    tools.bezier_pen["dragging_first"] = False


def update_drag(tools, pos):
    """Update inner controls while dragging: last node's h_out, or first node's h_in for close."""
    if not tools.bezier_pen or not tools.bezier_pen.get("nodes"):
        return
    nodes = tools.bezier_pen["nodes"]
    if tools.bezier_pen.get("dragging_first"):
        a = nodes[0]
        pt = a["pt"]
        if math.hypot(pos[0] - pt[0], pos[1] - pt[1]) > 2.0:
            h_in = tuple(pos)
            h_out = (2.0 * pt[0] - h_in[0], 2.0 * pt[1] - h_in[1])
            a["h_in"] = h_in; a["h_out"] = h_out; a["smooth"] = True
        else:
            a["h_in"] = pt; a["h_out"] = pt; a["smooth"] = False
    else:
        a = nodes[-1]
        pt = a["pt"]
        if math.hypot(pos[0] - pt[0], pos[1] - pt[1]) > 2.0:
            h_out = tuple(pos)
            h_in = (2.0 * pt[0] - h_out[0], 2.0 * pt[1] - h_out[1])
            a["h_out"] = h_out; a["h_in"] = h_in; a["smooth"] = True
        else:
            a["h_out"] = pt; a["h_in"] = pt; a["smooth"] = False
    tools.bezier_pen["preview_pt"] = tuple(pos)


def near_first(tools, pos, radius=10.0):
    if not tools.bezier_pen or not tools.bezier_pen.get("nodes"):
        return False
    first = tools.bezier_pen["nodes"][0]["pt"]
    return math.hypot(pos[0] - first[0], pos[1] - first[1]) <= radius


def commit_or_cancel(tools, document, selection, push_undo, new_brushpath,
                     close_shape_if_needed, join_brushpaths):
    """Finish open bezier pen path if drawable, else cancel."""
    if tools.bezier_pen is None:
        return False
    if len((tools.bezier_pen or {}).get("nodes") or []) >= 2:
        return finish(tools, document, selection, push_undo, new_brushpath,
                      close_shape_if_needed, join_brushpaths, close_path=False)
    cancel(tools)
    return False
