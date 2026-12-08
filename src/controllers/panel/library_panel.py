"""Panel click handling for the Library workspace browse list."""

from __future__ import annotations

import pygame

from controllers.commands import ids as CMD
from controllers.commands.registry import dispatch_command
from controllers.workspace_controller import switch_workspace


def _resolve_canvas_index(ctx, sid):
    brushpaths = getattr(ctx, "brushpaths", None) or []
    key = sid.split(":", 1)[1] if isinstance(sid, str) and ":" in sid else ""
    for i, st in enumerate(brushpaths):
        if isinstance(st, dict) and str(st.get("library_id")) == key:
            return i
    try:
        idx = int(key)
    except Exception:
        return -1
    return idx if 0 <= idx < len(brushpaths) else -1


def _target_name(ctx, sid):
    shape_states = getattr(ctx, "shape_states", None) or {}
    brushpaths = getattr(ctx, "brushpaths", None) or []
    if isinstance(sid, str) and sid.startswith("canvas:"):
        idx = _resolve_canvas_index(ctx, sid)
        if 0 <= idx < len(brushpaths) and isinstance(brushpaths[idx], dict):
            st = brushpaths[idx]
            return str(st.get("library_name") or st.get("name") or f"untitled-{idx + 1}")
        return None
    sdef = shape_states.get(sid)
    if isinstance(sdef, dict):
        return str(sdef.get("name") or sid)
    return None


def _commit_library_rename(ctx):
    state = getattr(ctx, "state", None)
    if not isinstance(state, dict):
        return False
    sid = state.get("library_rename_id")
    if not sid:
        return False
    name = str(state.get("library_rename_buffer") or "").strip()
    if name:
        shape_states = getattr(ctx, "shape_states", None) or {}
        brushpaths = getattr(ctx, "brushpaths", None) or []
        if isinstance(sid, str) and sid.startswith("canvas:"):
            idx = _resolve_canvas_index(ctx, sid)
            if 0 <= idx < len(brushpaths) and isinstance(brushpaths[idx], dict):
                brushpaths[idx]["library_name"] = name
        else:
            sdef = shape_states.get(sid)
            if isinstance(sdef, dict):
                sdef["name"] = name
    state["library_rename_id"] = None
    state["library_rename_buffer"] = ""
    ctx.library_rename_id = None
    ctx.library_rename_buffer = ""
    return True


def _cancel_library_rename(ctx):
    state = getattr(ctx, "state", None)
    if not isinstance(state, dict):
        return
    state["library_rename_id"] = None
    state["library_rename_buffer"] = ""
    ctx.library_rename_id = None
    ctx.library_rename_buffer = ""


def _start_library_rename(ctx, sid):
    state = getattr(ctx, "state", None)
    if not isinstance(state, dict):
        return
    name = _target_name(ctx, sid)
    if name is None:
        return
    state["library_rename_id"] = sid
    state["library_rename_buffer"] = name
    ctx.library_rename_id = sid
    ctx.library_rename_buffer = name


def _handle_panel_click_library(ctx, event):
    state = getattr(ctx, "state", None)
    if not isinstance(state, dict) or state.get("workspace") != "library":
        return None

    # Back to Canvas
    back = state.get("library_back_rect")
    if isinstance(back, pygame.Rect) and back.collidepoint(event.pos):
        _commit_library_rename(ctx)
        switch_workspace(ctx, "canvas")
        return "continue"

    # Select a library entry
    item_rects = state.get("library_item_rects") or {}
    for sid, rect in item_rects.items():
        if isinstance(rect, pygame.Rect) and rect.collidepoint(event.pos):
            if state.get("library_rename_id") and state.get("library_rename_id") != sid:
                _commit_library_rename(ctx)
            ctx.library_selected_id = sid
            state["library_selected_id"] = sid
            return "continue"

    selected_id = state.get("library_selected_id") or getattr(ctx, "library_selected_id", None)

    def _valid_target(sid):
        if not sid:
            return False
        shape_states = getattr(ctx, "shape_states", None) or {}
        if sid in shape_states:
            return True
        if isinstance(sid, str) and sid.startswith("canvas:"):
            return _resolve_canvas_index(ctx, sid) >= 0
        return False

    rename_rect = state.get("library_rename_rect")
    if isinstance(rename_rect, pygame.Rect) and rename_rect.collidepoint(event.pos):
        if _valid_target(selected_id):
            if state.get("library_rename_id") == selected_id:
                _commit_library_rename(ctx)
            else:
                _commit_library_rename(ctx)
                _start_library_rename(ctx, selected_id)
        return "continue"

    insert_rect = state.get("library_insert_rect")
    if isinstance(insert_rect, pygame.Rect) and insert_rect.collidepoint(event.pos):
        if _valid_target(selected_id):
            _commit_library_rename(ctx)
            ctx.library_selected_id = selected_id
            state["library_selected_id"] = selected_id
            switch_workspace(ctx, "canvas")
            dispatch_command(ctx, CMD.SHAPE_STATE_INSERT)
        return "continue"

    delete_rect = state.get("library_delete_rect")
    if isinstance(delete_rect, pygame.Rect) and delete_rect.collidepoint(event.pos):
        if _valid_target(selected_id):
            _commit_library_rename(ctx)
            ctx.library_selected_id = selected_id
            state["library_selected_id"] = selected_id
            switch_workspace(ctx, "canvas")
            dispatch_command(ctx, CMD.SHAPE_STATE_DELETE)
        return "continue"

    # Click elsewhere in panel commits rename.
    _commit_library_rename(ctx)
    return None
