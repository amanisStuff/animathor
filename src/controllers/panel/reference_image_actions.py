"""Reference-image controls in the draw panel."""
import pygame

import config as cfg


def _fit_reference_image_to_view(ref):
    """Scale and center a reference image inside the current canvas viewport."""
    surf = ref.get("surface")
    if surf is None:
        return
    w = float(ref.get("w", 0) or 0)
    h = float(ref.get("h", 0) or 0)
    if w <= 0 or h <= 0:
        return
    z = float(getattr(cfg, "VIEW_ZOOM", 1.0) or 1.0)
    px = float(getattr(cfg, "VIEW_PAN_X", 0.0))
    py = float(getattr(cfg, "VIEW_PAN_Y", 0.0))
    vw = float(cfg.CANVAS_W) / z
    vh = float(cfg.canvas_viewport_height()) / z
    margin = 20.0 / z
    target_w = max(1.0, vw - margin * 2)
    target_h = max(1.0, vh - margin * 2)
    s = min(target_w / w, target_h / h)
    world_x = -px / z
    world_y = -py / z
    ref["scale"] = s
    ref["x"] = world_x + (vw - w * s) / 2.0
    ref["y"] = world_y + (vh - h * s) / 2.0


def reference_image_click(rects, state, document, ui, event,
                          pick_reference_image_path, load_reference_image, clamp):
        if rects.get("ref_load_rect", pygame.Rect(0,0,0,0)).collidepoint(event.pos):
            path = pick_reference_image_path()
            if path:
                ref = load_reference_image(path)
                if ref is not None:
                    document.reference_image = ref
                    document.reference_error = None
                else:
                    document.reference_error = "Could not load reference image (unsupported or corrupt file)."
            return True
        elif rects.get("ref_vis_rect", pygame.Rect(0,0,0,0)).collidepoint(event.pos):
            if document.reference_image:
                document.reference_image["visible"] = not document.reference_image.get("visible", True)
            return True
        elif document.reference_image and rects.get("ref_fit_rect", pygame.Rect(0,0,0,0)).collidepoint(event.pos):
            _fit_reference_image_to_view(document.reference_image)
            return True
        elif rects.get("ref_clear_rect", pygame.Rect(0,0,0,0)).collidepoint(event.pos):
            document.reference_image = None
            document.reference_error = None
            return True
        elif document.reference_image and rects.get("ref_opacity_rect", pygame.Rect(0,0,0,0)).collidepoint(event.pos):
            # Drag field: the click starts the scrub without jumping the value.
            start_opacity = clamp(document.reference_image.get("opacity", 0.5), 0.0, 1.0)
            state["ref_opacity_drag_start"] = (event.pos[0], start_opacity)
            ui.ref_opacity_drag = True
            return True
        return False
