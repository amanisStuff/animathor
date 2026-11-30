"""Controller: undo/redo history (extracted from app_controller for SRP)."""
import copy


def push_undo(undo_stack, redo_stack, brushpaths, max_undo=100):
    try:
        undo_stack.append(copy.deepcopy(brushpaths))
    except Exception:
        undo_stack.append(list(brushpaths))
    if len(undo_stack) > max_undo:
        del undo_stack[0:len(undo_stack) - max_undo]
    redo_stack.clear()


def do_undo(undo_stack, redo_stack, brushpaths):
    if not undo_stack:
        return False
    try:
        redo_stack.append(copy.deepcopy(brushpaths))
    except Exception:
        redo_stack.append(list(brushpaths))
    restored = undo_stack.pop()
    brushpaths.clear()
    brushpaths.extend(restored)
    return True


def do_redo(undo_stack, redo_stack, brushpaths):
    if not redo_stack:
        return False
    try:
        undo_stack.append(copy.deepcopy(brushpaths))
    except Exception:
        undo_stack.append(list(brushpaths))
    restored = redo_stack.pop()
    brushpaths.clear()
    brushpaths.extend(restored)
    return True
