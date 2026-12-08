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

    def test_canvas_shapes_make_library_enterable_d2(self):
        ctx = self._ctx(shape_states={}, brushpaths=[_master()])
        self.assertTrue(dispatch_command(ctx, CMD.WORKSPACE))
        self.assertEqual(ctx.workspace, "library")
        self.assertIsNone(ctx.state.get("library_notice"))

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

    def test_library_render_shows_canvas_and_stored_entries_without_edit_overlays(self):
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
        # D-2: canvas shapes are library entries; stored defs remain compatible.
        self.assertEqual(len(brushpaths_arg), 2)
        self.assertIsNot(brushpaths_arg[0], document_brushpath)
        self.assertIsNot(brushpaths_arg[1], library_brushpath)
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

    def test_library_browse_selection_supplies_insert_and_delete_target(self):
        states = {
            "shape1": {"name": "untitled-1", "brushpaths": [_master()], "origin": [0.0, 0.0]},
            "shape2": {"name": "untitled-2", "brushpaths": [_master()], "origin": [0.0, 0.0]},
        }
        brushpaths = []
        ctx = self._ctx(
            brushpaths=brushpaths,
            shape_states=states,
            library_selected_id="shape2",
            state={"workspace": "canvas", "library_selected_id": "shape2"},
        )
        self.assertTrue(dispatch_shape_state_commands(ctx, CMD.SHAPE_STATE_INSERT))
        self.assertEqual(len(brushpaths), 1)
        self.assertEqual(brushpaths[0].get("shape_state_id"), "shape2")

        ctx = self._ctx(
            brushpaths=brushpaths,
            shape_states=states,
            library_selected_id="shape2",
            state={"workspace": "canvas", "library_selected_id": "shape2"},
        )
        self.assertTrue(dispatch_shape_state_commands(ctx, CMD.SHAPE_STATE_DELETE))
        self.assertNotIn("shape2", states)
        self.assertIsNone(ctx.state.get("library_selected_id"))

    def test_capture_uses_untitled_name(self):
        brushpaths = [_master()]
        states = {}
        ctx = self._ctx(
            brushpaths=brushpaths,
            shape_states=states,
            selected_shapes={0},
        )
        self.assertTrue(dispatch_shape_state_commands(ctx, CMD.SHAPE_STATE_SAVE))
        self.assertEqual(states["shape1"]["name"], "untitled-1")

    def test_library_rename_updates_name(self):
        from controllers.panel.library_panel import _handle_panel_click_library
        from controllers.input.library_rename_keys import handle_library_rename_keys
        states = {"shape1": {"name": "untitled-1", "brushpaths": [_master()], "origin": [0.0, 0.0]}}
        rect = pygame.Rect(10, 50, 200, 28)
        rename_rect = pygame.Rect(10, 100, 60, 28)
        state = {
            "workspace": "library",
            "library_selected_id": "shape1",
            "library_item_rects": {"shape1": rect},
            "library_rename_rect": rename_rect,
            "library_back_rect": pygame.Rect(0,0,0,0),
            "library_insert_rect": pygame.Rect(0,0,0,0),
            "library_delete_rect": pygame.Rect(0,0,0,0),
        }
        ctx = self._ctx(shape_states=states, workspace="library", state=state, library_selected_id="shape1")
        # click Rename
        self.assertEqual(_handle_panel_click_library(ctx, types.SimpleNamespace(pos=(20,110))), "continue")
        self.assertEqual(state["library_rename_id"], "shape1")
        # type and enter
        handle_library_rename_keys(ctx, types.SimpleNamespace(key=pygame.K_BACKSPACE, unicode=""))
        handle_library_rename_keys(ctx, types.SimpleNamespace(key=ord("A"), unicode="A"))
        handle_library_rename_keys(ctx, types.SimpleNamespace(key=pygame.K_RETURN, unicode=""))
        self.assertEqual(states["shape1"]["name"], "untitled-A")

    def test_canvas_library_ids_are_stable_and_rename_persists(self):
        from controllers.shape_state_controller import ensure_library_ids
        from controllers.panel.library_panel import _handle_panel_click_library
        from controllers.input.library_rename_keys import handle_library_rename_keys
        brushpaths = [_master(), _master()]
        counter = ensure_library_ids(brushpaths, 0)
        self.assertEqual(counter, 2)
        self.assertEqual([st.get("library_id") for st in brushpaths], ["lib1", "lib2"])
        state = {"workspace": "library", "library_selected_id": "canvas:lib2", "library_item_rects": {},
                 "library_rename_rect": pygame.Rect(10,100,60,28), "library_back_rect": pygame.Rect(0,0,0,0),
                 "library_insert_rect": pygame.Rect(0,0,0,0), "library_delete_rect": pygame.Rect(0,0,0,0)}
        ctx = self._ctx(brushpaths=brushpaths, shape_states={}, workspace="library", state=state, library_selected_id="canvas:lib2")
        self.assertEqual(_handle_panel_click_library(ctx, types.SimpleNamespace(pos=(20,110))), "continue")
        # Clear default name then type new name.
        for _ in range(30):
            handle_library_rename_keys(ctx, types.SimpleNamespace(key=pygame.K_BACKSPACE, unicode=""))
        handle_library_rename_keys(ctx, types.SimpleNamespace(key=ord("Z"), unicode="Z"))
        handle_library_rename_keys(ctx, types.SimpleNamespace(key=pygame.K_RETURN, unicode=""))
        self.assertEqual(brushpaths[1].get("library_name"), "Z")

    def test_canvas_library_ids_persist_through_save_load(self):
        from controllers.shape_state_controller import ensure_library_ids
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "doc.json")
            brushpaths = [_master(), _master()]
            brushpaths[0]["library_name"] = "My Shape"
            ensure_library_ids(brushpaths, 0)
            document_model.save_document(path, brushpaths, {"shape_states": {}})
            loaded, _meta = document_model.load_document_with_meta(path)
        self.assertEqual(loaded[0].get("library_id"), "lib1")
        self.assertEqual(loaded[0].get("library_name"), "My Shape")
        self.assertEqual(loaded[1].get("library_id"), "lib2")

    def test_canvas_library_insert_and_delete_use_stable_ids(self):
        from controllers.shape_state_controller import ensure_library_ids
        brushpaths = [_master(), _master()]
        ensure_library_ids(brushpaths, 0)
        # Insert copy from lib1
        ctx = self._ctx(
            brushpaths=brushpaths, shape_states={},
            library_selected_id="canvas:lib1",
            state={"workspace": "canvas", "library_selected_id": "canvas:lib1"},
        )
        self.assertTrue(dispatch_shape_state_commands(ctx, CMD.SHAPE_STATE_INSERT))
        self.assertEqual(len(brushpaths), 3)
        self.assertNotEqual(brushpaths[2].get("library_id"), "lib1")  # copy gets own id later

        # Delete lib2
        ctx = self._ctx(
            brushpaths=brushpaths, shape_states={},
            library_selected_id="canvas:lib2",
            state={"workspace": "canvas", "library_selected_id": "canvas:lib2"},
        )
        self.assertTrue(dispatch_shape_state_commands(ctx, CMD.SHAPE_STATE_DELETE))
        ids = [st.get("library_id") for st in brushpaths]
        self.assertNotIn("lib2", ids)
        self.assertIsNone(ctx.state.get("library_selected_id"))


if __name__ == "__main__":
    unittest.main()
