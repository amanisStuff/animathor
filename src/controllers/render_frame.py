"""Render frame orchestrator (semantic split: controllers/render/*)."""
"""Render frame (extracted for SRP)."""
import copy, math, pygame
import config as cfg
from config import RULER_BG_RGB, RULER_SIZE, RULER_TEXT_RGB, RULER_TICK_RGB  # noqa: F401



def render_frame(ctx):
    from controllers.render.scene_state import render_scene
    from controllers.render.canvas_overlay import render_canvas_overlay
    from controllers.render.ui_frame import render_ui_frame
    render_scene(ctx)
    render_canvas_overlay(ctx)
    render_ui_frame(ctx)
    return 0
