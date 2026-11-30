"""Model: organization helpers - per-object visibility and locking.

``hidden`` objects are not rendered or hit-tested. ``locked`` objects render
normally but cannot be selected/edited on the canvas. Defaults (both False)
leave existing artwork and deterministic previews unchanged. Stacking order
(list position) and grouping are handled by the controller/document model.
"""


def is_hidden(brushpath):
    """True when ``brushpath`` is marked hidden."""
    return bool(isinstance(brushpath, dict) and brushpath.get("hidden", False))


def is_locked(brushpath):
    """True when ``brushpath`` is marked locked."""
    return bool(isinstance(brushpath, dict) and brushpath.get("locked", False))


def is_selectable(brushpath):
    """True when ``brushpath`` may be selected on the canvas."""
    return not is_hidden(brushpath) and not is_locked(brushpath)


def set_hidden(brushpath, hidden):
    """Return a shallow copy of ``brushpath`` with its hidden flag set."""
    out = dict(brushpath) if isinstance(brushpath, dict) else {}
    out["hidden"] = bool(hidden)
    return out


def set_locked(brushpath, locked):
    """Return a shallow copy of ``brushpath`` with its locked flag set."""
    out = dict(brushpath) if isinstance(brushpath, dict) else {}
    out["locked"] = bool(locked)
    return out


def toggle_hidden(brushpath):
    """Return a copy of ``brushpath`` with its hidden flag inverted."""
    return set_hidden(brushpath, not is_hidden(brushpath))


def toggle_locked(brushpath):
    """Return a copy of ``brushpath`` with its locked flag inverted."""
    return set_locked(brushpath, not is_locked(brushpath))


def filter_selectable(brushpaths, indices):
    """Return sorted ``indices`` excluding hidden/locked brushpaths."""
    out = []
    for i in indices:
        if 0 <= i < len(brushpaths) and is_selectable(brushpaths[i]):
            out.append(i)
    return out


def visible_indices(brushpaths):
    """Return indices of brushpaths that are not hidden, topmost last."""
    return [i for i, s in enumerate(brushpaths) if not is_hidden(s)]


# --- Grouping -------------------------------------------------------------
#
# Groups use a flat, non-destructive model: every member brushpath stores a
# shared ``group_id`` string. Nothing is nested or reordered, so rendering,
# hit-testing and export keep operating on the same flat brushpath list. Group
# membership is purely a selection/editing convenience.

_group_counter = 0


def is_grouped(brushpath):
    """True when ``brushpath`` belongs to a group."""
    return bool(isinstance(brushpath, dict) and brushpath.get("group_id"))


def group_id_of(brushpath):
    """Return the brushpath's group id, or ``None``."""
    if not isinstance(brushpath, dict):
        return None
    gid = brushpath.get("group_id")
    return str(gid) if gid else None


def new_group_id():
    """Return a fresh, process-unique group id."""
    global _group_counter
    _group_counter += 1
    return "grp-%d" % _group_counter


def assign_group(brushpath, group_id):
    """Return a copy of ``brushpath`` belonging to ``group_id``."""
    out = dict(brushpath) if isinstance(brushpath, dict) else {}
    out["group_id"] = str(group_id)
    return out


def clear_group(brushpath):
    """Return a copy of ``brushpath`` with no group membership."""
    out = dict(brushpath) if isinstance(brushpath, dict) else {}
    out.pop("group_id", None)
    return out


def group_members(brushpaths, group_id):
    """Return sorted indices of brushpaths in ``group_id``."""
    if not group_id:
        return []
    gid = str(group_id)
    return [i for i, s in enumerate(brushpaths) if group_id_of(s) == gid]


def expand_group_selection(brushpaths, indices):
    """Grow ``indices`` so that touching any member selects the whole group."""
    out = set()
    for i in indices:
        out.add(i)
        if 0 <= i < len(brushpaths):
            gid = group_id_of(brushpaths[i])
            if gid:
                out.update(group_members(brushpaths, gid))
    return out


def group_selection(brushpaths, indices, group_id=None):
    """Return new ``brushpaths`` with ``indices`` sharing a fresh group id.

    Returns ``(brushpaths, group_id)``; ``group_id`` is ``None`` when fewer than
    two valid indices are supplied (a group needs at least two members).
    """
    valid = [i for i in indices if 0 <= i < len(brushpaths)]
    if len(valid) < 2:
        return brushpaths, None
    gid = str(group_id) if group_id else new_group_id()
    out = list(brushpaths)
    for i in valid:
        out[i] = assign_group(out[i], gid)
    return out, gid


def ungroup_selection(brushpaths, indices):
    """Return new ``brushpaths`` with group membership removed from ``indices``."""
    out = list(brushpaths)
    for i in indices:
        if 0 <= i < len(out):
            out[i] = clear_group(out[i])
    return out
