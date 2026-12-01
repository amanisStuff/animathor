"""Library workspace boundary tests (Canvas/Library separation)."""

import json
import os
import tempfile
import types
import unittest
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402

import app  # noqa: E402
from controllers.commands import ids as CMD  # noqa: E402
from controllers.commands.context import CommandContext  # noqa: E402
from controllers.commands.registry import dispatch_command  # noqa: E402
from controllers.commands.view_commands import dispatch_shape_state_commands  # noqa: E402
from controllers.menu_clicks import _handle_menu_bar_click  # noqa: E402
from controllers.render import scene_state  # noqa: E402
from models import document as document_model  # noqa: E402
from controllers.workspace_controller import (  # noqa: E402
    EMPTY_LIBRARY_NOTICE,
    IMPORT_EMPTY_NOTICE,
    IMPORT_ERROR_NOTICE,
    NO_TARGET_NOTICE,
    SAVE_ERROR_NOTICE,
    SAVE_NOTICE,
    VIEW_ONLY_NOTICE,
    library_import_notice,
    scene_selection,
)


def _master():
    return app.new_brushpath([((2.0, 3.0), (8.0, 3.0), (8.0, 9.0), (2.0, 9.0))])


class TestLibraryWorkspace(unittest.TestCase):
    def _ctx(self, **overrides):
        ctx = CommandContext(
            brushpaths=[],
            selected_shapes=set(),
            selected_brushpaths=set(),
            current_points=[],
            state={"workspace": "canvas"},
            _bezier_pen_commit_or_cancel=lambda: None,
            _capture_shape_state=app._capture_shape_state,
            _insert_shape_state=app._insert_shape_state,
            _delete_shape_state=app._delete_shape_state,
            push_undo=lambda: None,
        )
        for key, value in overrides.items():
            setattr(ctx, key, value)
        return ctx

    @staticmethod
    def _persisted_states(states):
        """Return the canonical loaded form of a shape-store fixture."""
        payload = document_model.serialize_document([], {"shape_states": states})
        return document_model.deserialize_document_with_meta(payload)[1]["shape_states"]

    def test_workspace_toggle_uses_shared_empty_library_routing(self):
        ctx = self._ctx(shape_states={})
        self.assertEqual(dispatch_command(ctx, CMD.WORKSPACE), True)
        self.assertEqual(ctx.workspace, "canvas")
        self.assertEqual(ctx.state["library_notice"], EMPTY_LIBRARY_NOTICE)

        ctx = self._ctx(shape_states={"shape1": {"name": "s1", "brushpaths": [_master()]}})
        self.assertTrue(dispatch_command(ctx, CMD.WORKSPACE))
        self.assertEqual(ctx.workspace, "library")
        self.assertIsNone(ctx.state["library_notice"])
        self.assertTrue(dispatch_command(ctx, CMD.WORKSPACE))
        self.assertEqual(ctx.workspace, "canvas")

    def test_library_refuses_document_commands(self):
        brushpaths = [_master()]
        undos = []
        ctx = self._ctx(
            workspace="library",
            brushpaths=brushpaths,
            shape_states={"shape1": {"name": "s1", "brushpaths": [_master()]}},
            selected_shapes={0},
            push_undo=lambda: undos.append(1),
        )
        for key in (CMD.DELETE, CMD.UNDO, CMD.SHAPE_STATE_SAVE,
                    CMD.SHAPE_STATE_INSERT, CMD.SHAPE_STATE_DELETE):
            with self.subTest(key=key):
                self.assertTrue(dispatch_command(ctx, key))
                self.assertEqual(len(brushpaths), 1)
                self.assertEqual(undos, [])
                self.assertEqual(ctx.state["library_notice"], VIEW_ONLY_NOTICE)

    def test_library_allows_view_and_workspace_commands(self):
        ctx = self._ctx(workspace="library", shape_states={"shape1": {"brushpaths": []}})
        self.assertTrue(dispatch_command(ctx, CMD.WORKSPACE))
        self.assertEqual(ctx.workspace, "canvas")

        ctx = self._ctx(workspace="library", shape_states={"shape1": {"brushpaths": []}},
                        panel_collapsed=False, relayout=lambda: None)
        self.assertTrue(dispatch_command(ctx, CMD.TOGGLE_PANEL))
        self.assertTrue(ctx.panel_collapsed)

    def test_shape_state_insert_and_delete_need_an_explicit_target(self):
        states = {
            "shape1": {"name": "s1", "brushpaths": [_master()], "origin": [0.0, 0.0]},
            "shape2": {"name": "s2", "brushpaths": [_master()], "origin": [0.0, 0.0]},
        }
        brushpaths = []
        ctx = self._ctx(brushpaths=brushpaths, shape_states=states)
        indices, counter = app._insert_shape_state(brushpaths, states, 0, [])
        self.assertEqual(indices, [])
        self.assertEqual(counter, 0)

        undos = []
        ctx = self._ctx(brushpaths=brushpaths, shape_states=states,
                        push_undo=lambda: undos.append(1))
        self.assertTrue(dispatch_shape_state_commands(ctx, CMD.SHAPE_STATE_INSERT))
        self.assertEqual(brushpaths, [])
        self.assertEqual(undos, [])
        self.assertEqual(ctx.state["library_notice"], NO_TARGET_NOTICE)

        self.assertTrue(dispatch_shape_state_commands(ctx, CMD.SHAPE_STATE_DELETE))
        self.assertEqual(set(states), {"shape1", "shape2"})
        self.assertEqual(undos, [])
        self.assertEqual(ctx.state["library_notice"], NO_TARGET_NOTICE)

    def test_scene_selection_is_suppressed_in_library(self):
        ctx = self._ctx(workspace="library", selected_shapes={0, 1},
                        selected_brushpath=(0, 0), selected_brushpaths={0})
        self.assertEqual(scene_selection(ctx), (set(), None, set(), False))

        ctx = self._ctx(workspace="canvas", selected_shapes={0},
                        selected_brushpath=(0, 0), selected_brushpaths={0})
        self.assertEqual(scene_selection(ctx), ({0}, (0, 0), {0}, True))

    def test_library_render_never_shows_document_brushpaths(self):
        document_brushpath = _master()
        library_brushpath = _master()
        ctx = types.SimpleNamespace(
            workspace="library",
            shape_states={"shape1": {
                "name": "s1",
                "brushpaths": [library_brushpath],
                "origin": [0.0, 0.0],
            }},
            brushpaths=[document_brushpath],
            drawing=False,
            current_points=[],
            tool_mode="draw",
            redrawing_curve=None,
            text_entry=None,
            selected_shapes={0},
            selected_brushpath=None,
            selected_brushpaths=set(),
            selection_submode="transform",
            state={"color_target": "stroke"},
            color_target="stroke",
            pivot_pos=None,
            get_fill_gradient=lambda _st: None,
            get_brushpath_obb=lambda _st: None,
            hover_snap=(5.0, 5.0),
            hover_snap_kind="connect",
            transform_handle_mode="move",
            guides=[],
            smart_snap_guides=[],
            bezier_pen=None,
            reference_image=None,
            artboards=[],
            active_artboard=-1,
            translate_brushpath=lambda st, dx, dy: st,
            cairo_surface=object(),
            screen=types.SimpleNamespace(fill=lambda *_a: None, blit=lambda *_a: None),
            TOP_BAR_H=28,
        )
        with patch.object(scene_state, "draw_scene") as draw, \
                patch.object(scene_state, "surface_to_pygame", return_value=object()):
            scene_state.render_scene(ctx)
            brushpaths_arg = draw.call_args.args[1]
            kwargs = draw.call_args.kwargs
        self.assertEqual(len(brushpaths_arg), 1)
        self.assertIsNot(brushpaths_arg[0], document_brushpath)
        self.assertEqual(kwargs["selected_indices"], set())
        self.assertFalse(kwargs["edit_mode"])
        self.assertIsNone(kwargs["snap_point"])

    def test_top_bar_switcher_uses_shared_empty_library_routing(self):
        rect = pygame.Rect(0, 0, 92, 24)
        ctx = self._ctx(
            shape_states={},
            state={"workspace": "canvas", "workspace_rect": rect},
            TOP_BAR_H=28,
            menu_bar_rects={},
            menu_open=None,
            help_open=False,
        )
        self.assertTrue(_handle_menu_bar_click(ctx, types.SimpleNamespace(pos=(5, 5))))
        self.assertEqual(ctx.workspace, "canvas")
        self.assertEqual(ctx.state["library_notice"], EMPTY_LIBRARY_NOTICE)

        ctx = self._ctx(
            shape_states={"shape1": {"name": "s1", "brushpaths": [_master()]}},
            state={"workspace": "canvas", "workspace_rect": rect},
            TOP_BAR_H=28,
            menu_bar_rects={},
            menu_open=None,
            help_open=False,
        )
        self.assertTrue(_handle_menu_bar_click(ctx, types.SimpleNamespace(pos=(5, 5))))
        self.assertEqual(ctx.workspace, "library")
        self.assertIsNone(ctx.state["library_notice"])

    def test_import_library_merges_ids_and_reports_added_entries(self):
        with tempfile.TemporaryDirectory() as tmp:
            source_path = os.path.join(tmp, "source.json")
            document_model.save_document(source_path, [], {"shape_states": {
                "shape1": {"name": "kept", "brushpaths": [_master()]},
                "shape2": {"name": "old name", "brushpaths": [_master()]},
            }})
            states = {"shape1": {"name": "old name", "brushpaths": [_master()]}}
            undos = []
            ctx = self._ctx(
                shape_states=states,
                _shape_state_counter=1,
                pick_import_library_path=lambda: source_path,
                load_document_with_meta=document_model.load_document_with_meta,
                push_undo=lambda: undos.append(1),
            )
            self.assertTrue(dispatch_command(ctx, CMD.IMPORT_LIBRARY))

        self.assertEqual(set(states), {"shape1", "shape2", "shape3"})
        self.assertEqual(states["shape2"]["name"], "kept")
        self.assertEqual(states["shape3"]["name"], "old name")
        self.assertEqual(ctx._shape_state_counter, 3)
        self.assertEqual(len(undos), 1)
        self.assertEqual(ctx.state["library_notice"], library_import_notice(2, 1))

    def test_import_library_reports_empty_and_unreadable_files(self):
        undos = []
        ctx = self._ctx(
            shape_states={},
            pick_import_library_path=lambda: "empty.json",
            load_document_with_meta=lambda _path: ([], {}),
            push_undo=lambda: undos.append(1),
        )
        self.assertTrue(dispatch_command(ctx, CMD.IMPORT_LIBRARY))
        self.assertEqual(ctx.state["library_notice"], IMPORT_EMPTY_NOTICE)
        self.assertEqual(undos, [])

        def _fail(_path):
            raise OSError("unreadable")

        ctx = self._ctx(
            shape_states={},
            pick_import_library_path=lambda: "broken.json",
            load_document_with_meta=_fail,
            push_undo=lambda: undos.append(1),
        )
        self.assertTrue(dispatch_command(ctx, CMD.IMPORT_LIBRARY))
        self.assertEqual(ctx.state["library_notice"], IMPORT_ERROR_NOTICE)
        self.assertEqual(undos, [])

    def test_save_writes_library_to_current_file_and_reports_destination(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "document.json")
            states = {"shape1": {"name": "s1", "brushpaths": [_master()]}}
            ctx = self._ctx(
                shape_states=states,
                document_path=path,
                cfg=types.SimpleNamespace(VIEW_ZOOM=1.0, VIEW_PAN_X=0.0, VIEW_PAN_Y=0.0),
                artboards=[],
                active_artboard=-1,
                symbols={},
                save_document=document_model.save_document,
            )
            self.assertTrue(dispatch_command(ctx, CMD.SAVE))
            self.assertEqual(ctx.state["library_notice"], SAVE_NOTICE)
            _brushpaths, meta = document_model.load_document_with_meta(path)
        self.assertEqual(meta["shape_states"], self._persisted_states(states))

    def test_save_reports_a_write_failure(self):
        def _fail(*_args, **_kwargs):
            raise OSError("read-only file")

        ctx = self._ctx(
            document_path="document.json",
            cfg=types.SimpleNamespace(VIEW_ZOOM=1.0, VIEW_PAN_X=0.0, VIEW_PAN_Y=0.0),
            artboards=[],
            active_artboard=-1,
            symbols={},
            shape_states={},
            save_document=_fail,
        )
        self.assertTrue(dispatch_command(ctx, CMD.SAVE))
        self.assertEqual(ctx.state["library_notice"], SAVE_ERROR_NOTICE)

    def test_library_actions_each_push_one_undo_step(self):
        brushpaths = [_master()]
        states = {}
        undos = []
        ctx = self._ctx(
            brushpaths=brushpaths,
            shape_states=states,
            selected_shapes={0},
            push_undo=lambda: undos.append(1),
        )
        self.assertTrue(dispatch_shape_state_commands(ctx, CMD.SHAPE_STATE_SAVE))
        self.assertEqual(len(undos), 1)

        self.assertTrue(dispatch_shape_state_commands(ctx, CMD.SHAPE_STATE_INSERT))
        self.assertEqual(len(undos), 2)
        self.assertTrue(dispatch_shape_state_commands(ctx, CMD.SHAPE_STATE_DELETE))
        self.assertEqual(len(undos), 3)

        with tempfile.TemporaryDirectory() as tmp:
            source_path = os.path.join(tmp, "source.json")
            document_model.save_document(source_path, [], {"shape_states": {
                "shape1": {"name": "imported", "brushpaths": [_master()]},
            }})
            ctx = self._ctx(
                shape_states={},
                _shape_state_counter=0,
                pick_import_library_path=lambda: source_path,
                load_document_with_meta=document_model.load_document_with_meta,
                push_undo=lambda: undos.append(1),
            )
            self.assertTrue(dispatch_command(ctx, CMD.IMPORT_LIBRARY))
        self.assertEqual(len(undos), 4)

    def test_open_restores_library_and_rebuilds_id_counter(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "document.json")
            states = {
                "shape1": {"name": "first", "brushpaths": [_master()]},
                "shape7": {"name": "seventh", "brushpaths": [_master()]},
            }
            document_model.save_document(path, [], {"shape_states": states})
            ctx = self._ctx(
                pick_open_document_path=lambda: path,
                load_document_with_meta=document_model.load_document_with_meta,
                _bezier_pen_cancel=lambda: None,
                cfg=types.SimpleNamespace(VIEW_ZOOM=1.0, VIEW_PAN_X=0.0, VIEW_PAN_Y=0.0),
            )
            self.assertTrue(dispatch_command(ctx, CMD.OPEN))
        self.assertEqual(ctx.shape_states, self._persisted_states(states))
        self.assertEqual(ctx._shape_state_counter, 7)
        self.assertEqual(ctx.document_path, path)


if __name__ == "__main__":
    unittest.main()
