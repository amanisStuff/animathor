"""Phase 6 coverage: snap-without-join, snap toggles, and one-step undo.

Handlers are real; only keyboard/mouse environment and undo bookkeeping are
mocked so the tests stay headless and count undo pushes deterministically.
"""

import math
import os
import types
import unittest
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402

import models as m  # noqa: E402
from controllers.app_state import AppState  # noqa: E402
from controllers.commands import ids as CMD  # noqa: E402
from controllers.commands.context import CommandContext  # noqa: E402
from controllers.commands.view_commands import dispatch_view_commands  # noqa: E402
from controllers.commit.draw_commit import commit_draw_typed  # noqa: E402
from controllers.menu_clicks import _handle_shape_menu_click  # noqa: E402
from controllers.mouse_motion.transform_motion import mm_part3  # noqa: E402
from controllers.panel.effects_wave_edit import effects_wave_part2_typed  # noqa: E402
from controllers.snap_controller import snap_radius  # noqa: E402
from models.waves import (  # noqa: E402
    _get_distortion_style,
    _get_distortion_styles,
    _set_distortion_style,
    default_wave_params,
)

SNAP_RADIUS = 12
TARGET = (100, 100)
_FAR = (10000, 10000)


def _existing_brushpath():
    return m.new_brushpath([((0, 0), (30, 0), (60, 10), TARGET)])


def _draw_state(join_on_snap):
    app_state = AppState()
    app_state.tools.join_on_snap = join_on_snap
    app_state.document.brushpaths = [_existing_brushpath()]
    app_state.drag.drawing = True
    app_state.drag.current_points = [(20, 120), (60, 110)]
    return app_state


def _commit_draw(app_state, undo_calls):
    with patch("pygame.key.get_mods", return_value=0), patch("pygame.key.get_pressed", return_value=None):
        return commit_draw_typed(
            app_state.drag, app_state.document, app_state.selection, app_state.tools,
            types.SimpleNamespace(pos=(103, 101)),
            lambda pos: pos, lambda: SNAP_RADIUS, lambda: undo_calls.append("undo"),
            m.new_brushpath, m.join_brushpaths, m.close_shape_if_needed,
        )


def _styled_brushpath():
    brushpath = m.new_brushpath([
        ((0, 0), (40, 0), (80, 0), (120, 0)),
        ((120, 0), (160, 0), (200, 0), (240, 0)),
    ])
    components = m.brushpaths._brushpath_components(brushpath)
    style = default_wave_params()
    style["enabled"] = True
    components[0]["styles"] = [style]
    components[0]["draw_max_points"] = 6
    brushpath["components"] = components
    return brushpath


def _move_ctx(app_state, undo_calls, **overrides):
    fields = dict(
        tool_mode="edit", selection_submode="transform",
        selected_brushpaths=app_state.selection.selected_brushpaths,
        brushpaths=app_state.document.brushpaths,
        drag_last=(100, 100), move_undo_pending=True,
        pending_transform_toggle=None, transform_drag=None, gradient_drag=None,
        push_undo=lambda: undo_calls.append("undo"),
        clamp_to_canvas=lambda pos: pos,
        _snap_move_delta=lambda sel, dx, dy: (dx, dy, []),
        translate_brushpath=m.translate_brushpath,
        smart_snap_guides=[],
    )
    fields.update(overrides)
    return types.SimpleNamespace(**fields)


class TestSnapJoinCommit(unittest.TestCase):
    def test_snap_without_join_keeps_two_brushpaths(self):
        app_state = _draw_state(join_on_snap=False)
        undo_calls = []

        result = _commit_draw(app_state, undo_calls)

        self.assertEqual(result, "handled")
        self.assertEqual(len(undo_calls), 1)
        self.assertEqual(len(app_state.document.brushpaths), 2)
        drawn_end = m.segs_of(app_state.document.brushpaths[-1])[-1][3]
        existing_endpoints = m.brushpath_endpoints([app_state.document.brushpaths[0]])
        self.assertTrue(
            any(m._pts_close(drawn_end, endpoint) for endpoint in existing_endpoints),
            f"snapped end {drawn_end} should land on {existing_endpoints}",
        )

    def test_snap_with_join_merges_into_one_brushpath(self):
        app_state = _draw_state(join_on_snap=True)
        undo_calls = []

        result = _commit_draw(app_state, undo_calls)

        self.assertEqual(result, "handled")
        self.assertEqual(len(undo_calls), 1)
        self.assertEqual(len(app_state.document.brushpaths), 1)
        self.assertEqual(len(m.segs_of(app_state.document.brushpaths[0])), 2)

    def test_draw_commit_pushes_exactly_one_undo_step(self):
        app_state = _draw_state(join_on_snap=False)
        undo_calls = []

        _commit_draw(app_state, undo_calls)

        self.assertEqual(undo_calls, ["undo"])


class TestSnapToggleRoutes(unittest.TestCase):
    def test_toggle_snap_command_switches_snap_radius(self):
        ctx = CommandContext(snap_enabled=True, state={})

        self.assertTrue(dispatch_view_commands(ctx, CMD.TOGGLE_SNAP))
        self.assertFalse(ctx.snap_enabled)
        self.assertEqual(snap_radius(ctx.snap_enabled, SNAP_RADIUS), 0)

        self.assertTrue(dispatch_view_commands(ctx, CMD.TOGGLE_SNAP))
        self.assertTrue(ctx.snap_enabled)
        self.assertEqual(snap_radius(ctx.snap_enabled, SNAP_RADIUS), SNAP_RADIUS)

    def test_shape_menu_snap_click_switches_snap_radius(self):
        ctx = types.SimpleNamespace(
            shape_menu_key="brush",
            shape_menu_anchor=pygame.Rect(0, 0, 0, 0),
            snap_enabled=True,
            state={"shape_menu_item_rects": {"snap": pygame.Rect(10, 10, 20, 20)}},
        )
        event = types.SimpleNamespace(pos=(15, 15))

        self.assertTrue(_handle_shape_menu_click(ctx, event))
        self.assertFalse(ctx.snap_enabled)
        self.assertEqual(snap_radius(ctx.snap_enabled, SNAP_RADIUS), 0)

        self.assertTrue(_handle_shape_menu_click(ctx, event))
        self.assertTrue(ctx.snap_enabled)
        self.assertEqual(snap_radius(ctx.snap_enabled, SNAP_RADIUS), SNAP_RADIUS)

        self.assertFalse(_handle_shape_menu_click(ctx, types.SimpleNamespace(pos=_FAR)))
        self.assertIsNone(ctx.shape_menu_key)


class TestSingleUndoStep(unittest.TestCase):
    def test_immediate_move_drag_pushes_one_undo_across_motion_events(self):
        app_state = AppState()
        app_state.document.brushpaths = [m.new_brushpath([((0, 0), (10, 0), (20, 0), (30, 0))])]
        app_state.selection.selected_brushpaths = {0}
        undo_calls = []
        ctx = _move_ctx(app_state, undo_calls)

        with patch("pygame.mouse.get_pressed", return_value=(True, False, False)):
            for pos in ((110, 105), (124, 113), (140, 120)):
                mm_part3(ctx, types.SimpleNamespace(pos=pos))

        self.assertEqual(undo_calls, ["undo"])
        self.assertFalse(ctx.move_undo_pending)
        start, end = m.segs_of(ctx.brushpaths[0])[0][0], m.segs_of(ctx.brushpaths[0])[-1][3]
        self.assertAlmostEqual(start[0], 40)
        self.assertAlmostEqual(start[1], 20)
        self.assertAlmostEqual(end[0], 70)
        self.assertAlmostEqual(end[1], 20)

    def test_drag_started_from_toggle_threshold_pushes_one_undo_step(self):
        app_state = AppState()
        app_state.document.brushpaths = [m.new_brushpath([((0, 0), (10, 0), (20, 0), (30, 0))])]
        app_state.selection.selected_brushpaths = {0}
        undo_calls = []
        ctx = _move_ctx(
            app_state, undo_calls, drag_last=None,
            pending_transform_toggle={"start": (100, 100), "moved": False},
        )

        with patch("pygame.mouse.get_pressed", return_value=(True, False, False)):
            mm_part3(ctx, types.SimpleNamespace(pos=(110, 105)))
            mm_part3(ctx, types.SimpleNamespace(pos=(120, 110)))

        self.assertEqual(undo_calls, ["undo"])
        self.assertFalse(ctx.move_undo_pending)
        self.assertIsNone(ctx.pending_transform_toggle)

    def test_bake_styles_pushes_one_undo_on_a_styled_brushpath(self):
        brushpath = _styled_brushpath()
        app_state = AppState()
        app_state.tools.tool_mode = "edit"
        app_state.selection.selection_submode = "curve"
        app_state.selection.selected_brushpaths = {0}
        app_state.selection.selected_curve = (0, 0)
        app_state.document.brushpaths = [brushpath]
        state = {"wave_bake_rect": pygame.Rect(100, 100, 20, 20)}
        undo_calls = []

        matched = effects_wave_part2_typed(
            app_state.tools, app_state.selection, app_state.document, app_state.ui,
            state, types.SimpleNamespace(pos=(105, 105)),
            m.brushpaths._brushpath_components, _get_distortion_style,
            _set_distortion_style, lambda: undo_calls.append("undo"),
        )

        self.assertTrue(matched)
        self.assertEqual(undo_calls, ["undo"])
        baked = app_state.document.brushpaths[0]
        self.assertIsNot(baked, brushpath)
        components = m.brushpaths._brushpath_components(baked)
        self.assertEqual(_get_distortion_styles(components[0]), [])


class TestClosedShapeNodes(unittest.TestCase):
    def _open_chain_and_closing_brushpath(self):
        a = m.new_brushpath([((0.0, 0.0), (30.0, 0.0), (70.0, 0.0), (100.0, 0.0))])
        b = m.new_brushpath([((100.0, 0.0), (120.0, 20.0), (70.0, 96.0), (50.0, 86.0))])
        closing = m.new_brushpath([((50.0, 86.0), (30.0, 96.0), (-20.0, 20.0), (0.0, 0.0))])
        return a, b, closing

    def test_nearby_endpoints_without_revisited_node_stay_open(self):
        a = m.new_brushpath([((0.0, 0.0), (30.0, 0.0), (70.0, 0.0), (100.0, 0.0))])
        near = m.new_brushpath([((110.0, 0.0), (130.0, 0.0), (170.0, 0.0), (200.0, 0.0))])

        open_nodes, _ = m._open_node_keys([a, near])
        endpoints = m.brushpath_endpoints([a, near])

        self.assertLessEqual(math.hypot(100.0 - 110.0, 0.0), SNAP_RADIUS)
        self.assertEqual(len(open_nodes), 4)
        self.assertIn((100.0, 0.0), endpoints)
        self.assertIn((110.0, 0.0), endpoints)

    def test_joining_leaves_shared_node_open(self):
        a, b, closing = self._open_chain_and_closing_brushpath()

        endpoints = m.brushpath_endpoints([a, b])

        self.assertIn((100.0, 0.0), endpoints)
        self.assertEqual(len(m._open_node_keys([a, b])[0]), 3)

    def test_closing_ends_further_joining(self):
        a, b, closing = self._open_chain_and_closing_brushpath()

        self.assertIn((100.0, 0.0), m.brushpath_endpoints([a, b]))
        self.assertEqual(m.brushpath_endpoints([a, b, closing]), [])
        self.assertEqual(m._open_node_keys([a, b, closing])[0], set())

    def test_closing_normalizes_revisited_node(self):
        segs = [((0.0, 0.0), (10.0, 0.0), (20.0, 10.0), (4.0, 0.0))]
        brushpath = m.new_brushpath(segs)

        closed = m.close_shape_if_needed(brushpath, eps=6.0)
        closed_segs = m.segs_of(closed)

        self.assertEqual(closed_segs[0][0], closed_segs[-1][3])
        self.assertEqual(m.brushpath_endpoints([closed]), [])
        self.assertEqual(m._open_node_keys([closed])[0], set())


if __name__ == "__main__":
    unittest.main()
