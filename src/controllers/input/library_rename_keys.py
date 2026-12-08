"""Library rename input mode key handling."""

import pygame


def _commit(ctx):
    state = getattr(ctx, "state", None)
    sid = getattr(ctx, "library_rename_id", None) or (state or {}).get("library_rename_id")
    shape_states = getattr(ctx, "shape_states", None) or {}
    brushpaths = getattr(ctx, "brushpaths", None) or []
    buf = getattr(ctx, "library_rename_buffer", "")
    if state and "library_rename_buffer" in state:
        buf = state.get("library_rename_buffer")
    name = str(buf or "").strip()
    if sid and name:
        if isinstance(sid, str) and sid.startswith("canvas:"):
            key = sid.split(":", 1)[1]
            idx = -1
            for i, st in enumerate(brushpaths):
                if isinstance(st, dict) and str(st.get("library_id")) == key:
                    idx = i
                    break
            if idx < 0:
                try:
                    idx = int(key)
                except Exception:
                    idx = -1
            if 0 <= idx < len(brushpaths) and isinstance(brushpaths[idx], dict):
                brushpaths[idx]["library_name"] = name
        elif isinstance(shape_states.get(sid), dict):
            shape_states[sid]["name"] = name
    if state:
        state["library_rename_id"] = None
        state["library_rename_buffer"] = ""
    ctx.library_rename_id = None
    ctx.library_rename_buffer = ""


def _cancel(ctx):
    state = getattr(ctx, "state", None)
    if state:
        state["library_rename_id"] = None
        state["library_rename_buffer"] = ""
    ctx.library_rename_id = None
    ctx.library_rename_buffer = ""


def handle_library_rename_keys(ctx, event):
    state = getattr(ctx, "state", None)
    rename_id = getattr(ctx, "library_rename_id", None) or (state or {}).get("library_rename_id")
    if not rename_id:
        return None
    if event.key == pygame.K_ESCAPE:
        _cancel(ctx)
    elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
        _commit(ctx)
    elif event.key == pygame.K_BACKSPACE:
        buf = getattr(ctx, "library_rename_buffer", "")
        if state and "library_rename_buffer" in state:
            buf = str(state.get("library_rename_buffer") or "")
        buf = buf[:-1]
        ctx.library_rename_buffer = buf
        if state:
            state["library_rename_buffer"] = buf
    elif event.unicode and event.unicode.isprintable():
        buf = getattr(ctx, "library_rename_buffer", "")
        if state and "library_rename_buffer" in state:
            buf = str(state.get("library_rename_buffer") or "")
        if len(buf) < 80:
            buf += event.unicode
            ctx.library_rename_buffer = buf
            if state:
                state["library_rename_buffer"] = buf
    return 'continue'
