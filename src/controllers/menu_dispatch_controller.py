"""Controller: menu action dispatch wrapper (extracted from app_controller for SRP)."""

import types


def run_menu_action(key, s, state_fields=None):
    """Dispatch a menu action with automatic state sync.

    ``state_fields`` is the authoritative set of typed state field names to sync
    back into ``s`` (the caller supplies ``AppState._SYNC_FIELDS``). Callbacks and
    service objects are never copied back, eliminating the old callback blacklist.
    """
    ctx = types.SimpleNamespace(**s.__dict__)

    from controllers.menu_actions import run_menu_action as _rma
    result = _rma(ctx, key)

    for k, v in ctx.__dict__.items():
        if state_fields is not None:
            if k not in state_fields:
                continue
        elif callable(v) or isinstance(v, types.ModuleType):
            continue
        setattr(s, k, v)
    return result


def build_command_context(
    *,
    app_state,
    state,
    cfg,
    copy,
    do_redo,
    do_undo,
    push_undo,
    relayout,
    _bezier_pen_cancel,
    _bezier_pen_commit_or_cancel,
    _capture_shape_state,
    _copy_brushpath,
    _delete_shape_state,
    _insert_shape_state,
    combined_bbox,
    translate_brushpath,
):
    """Build CommandContext for menu actions.

    Imports file/document/organization/dialog dependencies here so
    app_controller does not need to depend on them directly.
    """
    from models.document import load_document_with_meta, save_document
    from models.organization import assign_group, clear_group, new_group_id
    from models.svg import import_svg
    from views.dialogs import (
        pick_import_library_path,
        pick_import_svg_path,
        pick_open_document_path,
        pick_save_document_path,
    )
    from controllers.commands.context import CommandContext

    doc, sel, tools, drag, ui = (
        app_state.document,
        app_state.selection,
        app_state.tools,
        app_state.drag,
        app_state.ui,
    )
    return CommandContext(
        _shape_state_counter=doc._shape_state_counter,
        _symbol_counter=doc._symbol_counter,
        _library_id_counter=doc._library_id_counter,
        active_artboard=doc.active_artboard,
        artboards=doc.artboards,
        clipboard_brushpaths=doc.clipboard_brushpaths,
        current_points=drag.current_points,
        brushpath_cut_mode=tools.brushpath_cut_mode,
        cut_points=drag.cut_points,
        cutting=drag.cutting,
        document_path=doc.document_path,
        drag_last=drag.drag_last,
        draw_tool=tools.draw_tool,
        drawing=drag.drawing,
        export_dialog_format=ui.export_dialog_format,
        export_dialog_open=ui.export_dialog_open,
        eyedropper_pick=tools.eyedropper_pick,
        help_open=ui.help_open,
        panel_collapsed=app_state.viewport.panel_collapsed,
        redrawing_curve=drag.redrawing_curve,
        running=ui.running,
        selected_brushpath=sel.selected_brushpath,
        selected_brushpaths=sel.selected_brushpaths,
        selected_point=sel.selected_point,
        selected_shapes=sel.selected_shapes,
        selection_submode=sel.selection_submode,
        shape_states=doc.shape_states,
        snap_enabled=tools.snap_enabled,
        symbols=doc.symbols,
        text_entry=ui.text_entry,
        text_family=tools.text_family,
        text_size=tools.text_size,
        tool_mode=tools.tool_mode,
        transform_drag=drag.transform_drag,
        workspace=ui.workspace,
        library_selected_id=ui.library_selected_id,
        _bezier_pen_cancel=_bezier_pen_cancel,
        _bezier_pen_commit_or_cancel=_bezier_pen_commit_or_cancel,
        _capture_shape_state=_capture_shape_state,
        _copy_brushpath=_copy_brushpath,
        _delete_shape_state=_delete_shape_state,
        _insert_shape_state=_insert_shape_state,
        assign_group=assign_group,
        cfg=cfg,
        clear_group=clear_group,
        combined_bbox=combined_bbox,
        copy=copy,
        do_redo=do_redo,
        do_undo=do_undo,
        import_svg=import_svg,
        load_document_with_meta=load_document_with_meta,
        new_group_id=new_group_id,
        pick_import_svg_path=pick_import_svg_path,
        pick_import_library_path=pick_import_library_path,
        pick_open_document_path=pick_open_document_path,
        pick_save_document_path=pick_save_document_path,
        push_undo=push_undo,
        relayout=relayout,
        save_document=save_document,
        state=state,
        brushpaths=doc.brushpaths,
        translate_brushpath=translate_brushpath,
    )
