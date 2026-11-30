"""Elevation (z-order) clicks in the properties panel."""
import pygame


def elevation_click(tools, selection, document, drag, rects, event, push_undo):
        if tools.tool_mode == "edit" and selection.selection_submode == "transform" and selection.selected_brushpaths and (
            rects.get("elev_front_rect", pygame.Rect(0,0,0,0)).collidepoint(event.pos) or
            rects.get("elev_forward_rect", pygame.Rect(0,0,0,0)).collidepoint(event.pos) or
            rects.get("elev_backward_rect", pygame.Rect(0,0,0,0)).collidepoint(event.pos) or
            rects.get("elev_back_rect", pygame.Rect(0,0,0,0)).collidepoint(event.pos)
        ):
            push_undo()
            sel = sorted(i for i in selection.selected_brushpaths if 0 <= i < len(document.brushpaths))
            if sel:
                sel_set_local = set(sel)
                if rects.get("elev_front_rect", pygame.Rect(0,0,0,0)).collidepoint(event.pos):
                    picked = [document.brushpaths[i] for i in sel]
                    remaining = [st for i, st in enumerate(document.brushpaths) if i not in sel_set_local]
                    document.brushpaths[:] = remaining + picked
                    selection.selected_brushpaths = set(range(len(remaining), len(document.brushpaths)))
                elif rects.get("elev_back_rect", pygame.Rect(0,0,0,0)).collidepoint(event.pos):
                    picked = [document.brushpaths[i] for i in sel]
                    remaining = [st for i, st in enumerate(document.brushpaths) if i not in sel_set_local]
                    document.brushpaths[:] = picked + remaining
                    selection.selected_brushpaths = set(range(len(picked)))
                elif rects.get("elev_forward_rect", pygame.Rect(0,0,0,0)).collidepoint(event.pos):
                    for i in range(len(document.brushpaths) - 2, -1, -1):
                        if i in selection.selected_brushpaths and (i + 1) not in selection.selected_brushpaths:
                            document.brushpaths[i], document.brushpaths[i + 1] = document.brushpaths[i + 1], document.brushpaths[i]
                            selection.selected_brushpaths.discard(i); selection.selected_brushpaths.add(i + 1)
                elif rects.get("elev_backward_rect", pygame.Rect(0,0,0,0)).collidepoint(event.pos):
                    for i in range(1, len(document.brushpaths)):
                        if i in selection.selected_brushpaths and (i - 1) not in selection.selected_brushpaths:
                            document.brushpaths[i], document.brushpaths[i - 1] = document.brushpaths[i - 1], document.brushpaths[i]
                            selection.selected_brushpaths.discard(i); selection.selected_brushpaths.add(i - 1)
            selection.selected_point = None; selection.selected_curve = None; selection.selected_curves.clear(); drag.transform_drag = None; drag.drag_last = None; drag.move_undo_pending = False; drag.pending_transform_toggle = None
        return False
