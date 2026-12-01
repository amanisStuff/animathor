"""Workspace boundary for Canvas and Library.

This module is the single owner of two rules:

* switching to Library is only possible when the shape store has entries;
* commands that change the Canvas document are refused while Library is active.

The messages are deliberately plain descriptions of where work happens. The
user-facing name of a Library entry is still an open domain gate (D-1), so no
new term is introduced here.
"""
from controllers.commands import ids as CMD

EMPTY_LIBRARY_NOTICE = "Create shapes in Canvas, then save them to the Library."
VIEW_ONLY_NOTICE = "Switch to Canvas to edit shapes."
NO_TARGET_NOTICE = "Select a Library shape first."
IMPORT_EMPTY_NOTICE = "No shapes found in that file for the Library."
IMPORT_ERROR_NOTICE = "Could not read shapes from that file."
SAVE_NOTICE = "Library saved to the current file."
SAVE_ERROR_NOTICE = "Could not save the current file."


def library_import_notice(added, duplicate_names=0):
    """Describe an import using the decided Library/shape vocabulary only."""
    text = "Imported 1 Library shape" if added == 1 else f"Imported {added} Library shapes"
    if duplicate_names:
        text += (" (1 name already used)" if duplicate_names == 1
                 else f" ({duplicate_names} names already used)")
    return text + "."

# Commands that are safe while browsing the Library: navigation, view settings,
# library persistence/import and leaving the workspace. Everything else edits
# the Canvas document or its selection and must be refused.
_LIBRARY_ALLOWED_COMMANDS = frozenset({
    CMD.WORKSPACE,
    CMD.SAVE,
    CMD.SAVE_AS,
    CMD.IMPORT_LIBRARY,
    CMD.EXPORT,
    CMD.QUIT,
    CMD.FIT,
    CMD.ACTUAL_SIZE,
    CMD.TOGGLE_PANEL,
    CMD.TOGGLE_SNAP,
    CMD.TOGGLE_GRID,
    CMD.TOGGLE_RULERS,
    CMD.TOGGLE_GRID_SNAP,
    CMD.CLEAR_GUIDES,
    CMD.TOOL_SELECT,
    CMD.TOOL_PEN,
    CMD.TOOL_EYEDROPPER,
    CMD.TOOL_ERASER,
    CMD.TOOL_BUCKET,
    CMD.TOOL_CUTTER,
    CMD.TOOL_TEXT,
    CMD.CYCLE_SUBMODE,
    CMD.SHORTCUTS,
})


def is_library(ctx):
    """Return True only when the active workspace is Library."""
    return getattr(ctx, "workspace", "canvas") == "library"


def has_library_shapes(ctx):
    """Return True when the shape store actually contains definitions."""
    states = getattr(ctx, "shape_states", None)
    return isinstance(states, dict) and bool(states)


def set_notice(ctx, text):
    """Publish a short status line without inventing a domain term."""
    state = getattr(ctx, "state", None)
    if isinstance(state, dict):
        state["library_notice"] = text or None
    return text


def switch_workspace(ctx, target):
    """Switch to ``target``, applying the empty-Library routing rule.

    A ``None`` shape store means the caller has not supplied one (for example a
    minimal command test context); in that case the explicit target is honoured.
    """
    if target == "library" and isinstance(getattr(ctx, "shape_states", None), dict) and not ctx.shape_states:
        target = "canvas"
        set_notice(ctx, EMPTY_LIBRARY_NOTICE)
    else:
        set_notice(ctx, None)
    ctx.workspace = target
    if isinstance(getattr(ctx, "state", None), dict):
        ctx.state["workspace"] = target
    return target


def toggle_workspace(ctx):
    """Toggle Canvas <-> Library through the shared routing helper."""
    return switch_workspace(ctx, "canvas" if is_library(ctx) else "library")


def command_allowed_in_library(key):
    """Return True for commands that do not edit the Canvas document."""
    return key in _LIBRARY_ALLOWED_COMMANDS


def refuse_command(ctx, key):
    """Refuse a document command in Library and explain where editing happens."""
    set_notice(ctx, VIEW_ONLY_NOTICE)
    return True


def scene_selection(ctx):
    """Return selection data safe for the active workspace.

    Library renders stored definitions, not Canvas brushpaths, so document
    selection and edit overlays must never be applied to that scene.
    """
    if is_library(ctx):
        return set(), None, set(), False
    return (set(getattr(ctx, "selected_shapes", ()) or ()),
            getattr(ctx, "selected_brushpath", None),
            set(getattr(ctx, "selected_brushpaths", ()) or ()),
            True)
