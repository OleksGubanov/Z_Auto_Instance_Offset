# SPDX-License-Identifier: GPL-3.0-or-later
bl_info = {
    "name": "Z Auto Instance Offset (Z_AIO)",
    "author": "Zingless",
    "version": (1, 0, 1),
    "blender": (3, 2, 0),
    "category": "Object",
    "location": "3D Viewport > Sidebar > Z_AIO",
    "description": "Set collection instance offsets from their object origins",
    "doc_url": "https://github.com/OleksGubanov/Z_Auto_Instance_Offset",
    "tracker_url": "https://github.com/OleksGubanov/Z_Auto_Instance_Offset/issues",
}

from math import isfinite
from pathlib import Path

import bpy
from bpy.props import EnumProperty, StringProperty

from .core import calculate, leaves, roots
from .presets import AXIS_VALUES, DEFAULT, SOURCE_VALUES, PresetStore

AXES = (
    ("MIN", "Min", "Minimum origin coordinate", 1),
    ("MAX", "Max", "Maximum origin coordinate", 2),
    ("AVERAGE", "Average", "Mean origin coordinate", 3),
    ("ZERO", "Zero", "World zero", 4),
)
SOURCES = (
    ("OBJECTS", "Selected Objects", "Process leaf collections associated with selected objects", 1),
    ("COLLECTIONS", "Selected Collections", "Process selected Outliner collections and their leaf descendants", 2),
    ("ALL", "All Collections", "Process all leaf collections in this blend file", 3),
)
_store = None


def _axis_get(index):
    def get(self):
        value = _store.values[index] if _store is not None else DEFAULT[index]
        return AXIS_VALUES.index(value) + 1
    return get


def _axis_set(index):
    def set_value(self, number):
        if _store is None or not 1 <= number <= len(AXIS_VALUES):
            return
        try:
            _store.set_axis(index, AXIS_VALUES[number - 1])
        except (OSError, ValueError):
            # The store retains the previous value and exposes its error in the UI.
            pass
    return set_value


def _source_get(self):
    value = _store.source if _store is not None else "OBJECTS"
    return SOURCE_VALUES.index(value) + 1


def _source_set(self, number):
    if _store is None or not 1 <= number <= len(SOURCE_VALUES):
        return
    try:
        _store.set_source(SOURCE_VALUES[number - 1])
    except (OSError, ValueError):
        pass


class ZAIO_Preferences(bpy.types.AddonPreferences):
    bl_idname = __package__

    x: EnumProperty(name="X", items=AXES, get=_axis_get(0), set=_axis_set(0), options=set())
    y: EnumProperty(name="Y", items=AXES, get=_axis_get(1), set=_axis_set(1), options=set())
    z: EnumProperty(name="Z", items=AXES, get=_axis_get(2), set=_axis_set(2), options=set())
    source: EnumProperty(
        name="Source", items=SOURCES, get=_source_get, set=_source_set, options=set()
    )

    def draw(self, context):
        self.layout.label(text="Presets and current settings are saved automatically.")
        self.layout.label(text="Open 3D Viewport > Sidebar > Z_AIO.")
        if _store.error:
            self.layout.label(text=_store.error, icon="ERROR")


def _preferences(context):
    return context.preferences.addons[__package__].preferences


def _make_store():
    # Extension data survives updates; legacy data remains outside installed code.
    try:
        config = bpy.utils.user_resource("CONFIG")
        legacy_dir = Path(config) / "z_aio" if config else None
        legacy_file = legacy_dir / "presets.json" if legacy_dir is not None else None
        if __package__.startswith("bl_ext.") and hasattr(bpy.utils, "extension_path_user"):
            folder = bpy.utils.extension_path_user(__package__, path="", create=True)
            if folder:
                return PresetStore(Path(folder) / "state.json", legacy_file)
        if legacy_dir is not None:
            return PresetStore(legacy_dir / "state.json", legacy_file)
    except (OSError, RuntimeError, ValueError):
        pass
    return PresetStore(None)


class ZAIO_OT_select_preset(bpy.types.Operator):
    bl_idname = "zaio.select_preset"
    bl_label = "Select Preset"
    bl_description = "Load the saved offset settings"
    bl_options = {"INTERNAL"}

    preset_id: StringProperty(options={"HIDDEN"})

    def execute(self, context):
        try:
            _store.select(self.preset_id)
        except (OSError, ValueError) as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        return {"FINISHED"}


class ZAIO_MT_presets(bpy.types.Menu):
    bl_label = "Presets"
    bl_description = (
        "Select or reload a preset. An asterisk indicates unsaved preset changes. "
        "Use + to save a new preset or the save icon to update the selected preset"
    )

    def draw(self, context):
        layout = self.layout
        if not _store.items:
            layout.label(text="No saved presets")
        for p in _store.items:
            icon = "CHECKMARK" if p["id"] == _store.selected_id else "NONE"
            op = layout.operator(
                "zaio.select_preset", text=p["name"], icon=icon, translate=False
            )
            op.preset_id = p["id"]


class ZAIO_OT_save_new_preset(bpy.types.Operator):
    bl_idname = "zaio.save_new_preset"
    bl_label = "Save as New Preset"
    bl_description = "Create a new preset from the current settings without changing existing presets"
    bl_options = {"INTERNAL"}

    name: StringProperty(name="Name")

    def invoke(self, context, event):
        self.name = _store.next_name()
        return context.window_manager.invoke_props_dialog(self)

    def draw(self, context):
        self.layout.prop(self, "name")

    def execute(self, context):
        try:
            _store.add(self.name)
        except (OSError, ValueError) as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        self.report({"INFO"}, "Preset created")
        return {"FINISHED"}


class ZAIO_OT_save_preset_changes(bpy.types.Operator):
    bl_idname = "zaio.save_preset_changes"
    bl_label = "Save Preset Changes"
    bl_description = "Save changes to the selected preset. Use + to create a separate preset instead"
    bl_options = {"INTERNAL"}

    def execute(self, context):
        try:
            _store.update(_store.selected_id)
        except (OSError, ValueError) as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        self.report({"INFO"}, "Preset changes saved")
        return {"FINISHED"}


class ZAIO_OT_rename_preset(bpy.types.Operator):
    bl_idname = "zaio.rename_preset"
    bl_label = "Rename Preset"
    bl_description = "Rename the selected preset without changing its saved settings"
    bl_options = {"INTERNAL"}

    name: StringProperty(name="Name")
    preset_id: StringProperty(options={"HIDDEN"})

    def invoke(self, context, event):
        self.preset_id = _store.selected_id
        p = _store.get(self.preset_id)
        if not p:
            self.report({"WARNING"}, "Select a saved preset first")
            return {"CANCELLED"}
        self.name = p["name"]
        return context.window_manager.invoke_props_dialog(self)

    def draw(self, context):
        self.layout.prop(self, "name")

    def execute(self, context):
        try:
            _store.rename(self.preset_id, self.name)
        except (OSError, ValueError) as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        self.report({"INFO"}, "Preset renamed")
        return {"FINISHED"}


class ZAIO_OT_delete_preset(bpy.types.Operator):
    bl_idname = "zaio.delete_preset"
    bl_label = "Delete Preset"
    bl_description = "Delete the selected saved preset after confirmation. Keep the current offset settings"
    bl_options = {"INTERNAL"}

    preset_id: StringProperty(options={"HIDDEN"})

    def invoke(self, context, event):
        self.preset_id = _store.selected_id
        if not _store.get(self.preset_id):
            self.report({"WARNING"}, "Select a saved preset first")
            return {"CANCELLED"}
        return context.window_manager.invoke_confirm(self, event)

    def execute(self, context):
        try:
            _store.remove(self.preset_id)
        except (OSError, ValueError) as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        self.report({"INFO"}, "Preset deleted")
        return {"FINISHED"}


def outliner_selection(context):
    result = set()
    if context.screen is None:
        return result
    for area in context.screen.areas:
        if area.type != "OUTLINER":
            continue
        region = next((r for r in area.regions if r.type == "WINDOW"), None)
        if region is not None:
            with context.temp_override(area=area, region=region):
                result.update(
                    item for item in getattr(context, "selected_ids", ())
                    if isinstance(item, bpy.types.Collection)
                )
    return result


class ZAIO_OT_apply(bpy.types.Operator):
    bl_idname = "zaio.apply"
    bl_label = "Set Offset"
    bl_description = "Set the instance offset of leaf collections using the current settings"
    bl_options = {"UNDO"}

    @classmethod
    def poll(cls, context):
        return context.scene is not None and context.view_layer is not None

    def execute(self, context):
        source, modes = _store.source, _store.values
        if source == "OBJECTS":
            selected = set(context.selected_objects)
            start = [
                c for c in list(bpy.data.collections) + [context.scene.collection]
                if any(o in selected for o in c.objects)
            ] if selected else []
        elif source == "COLLECTIONS":
            start = outliner_selection(context)
        else:
            start = bpy.data.collections
        if not start:
            self.report({"WARNING"}, "No matching collections")
            return {"CANCELLED"}
        context.view_layer.update()
        updated = skipped = 0
        for c in leaves(start):
            if (
                c == context.scene.collection
                or not getattr(c, "is_editable", c.library is None)
                or c.is_property_readonly("instance_offset")
            ):
                skipped += 1
                continue
            points = [o.matrix_world.translation.copy() for o in roots(c.objects)]
            if not points or any(not isfinite(v) for p in points for v in p):
                skipped += 1
                continue
            try:
                offset = calculate(points, modes)
                if offset is None or not all(isfinite(v) for v in offset):
                    skipped += 1
                    continue
                c.instance_offset = offset
            except (RuntimeError, TypeError, AttributeError, ValueError, OverflowError):
                skipped += 1
                continue
            updated += 1
        self.report({"INFO"}, f"Updated: {updated} | Skipped: {skipped}")
        return {"FINISHED"} if updated else {"CANCELLED"}


def draw_presets(layout):
    p = _store.get(_store.selected_id)
    clean = _store.matches()
    split = layout.split(factor=0.23, align=True)
    split.label(text="Presets")
    row = split.row(align=True)
    menu = row.row(align=True)
    menu.enabled = not _store.load_error
    menu.menu("ZAIO_MT_presets", text=_store.label(), translate=False)
    save = "zaio.save_preset_changes" if p else "zaio.save_new_preset"
    for operator, icon, enabled in (
        ("zaio.save_new_preset", "ADD", True),
        (save, "FILE_TICK", not clean),
        ("zaio.rename_preset", "GREASEPENCIL", bool(p)),
        ("zaio.delete_preset", "TRASH", bool(p)),
    ):
        sub = row.row(align=True)
        sub.enabled = enabled and not _store.load_error
        sub.operator(operator, text="", icon=icon)


def draw_axis(layout, settings, axis):
    split = layout.split(factor=0.08, align=True)
    split.label(text=axis.upper())
    buttons = split.split(factor=0.20, align=True)
    buttons.prop_enum(settings, axis, "MIN")
    rest = buttons.split(factor=0.25, align=True)
    rest.prop_enum(settings, axis, "MAX")
    tail = rest.split(factor=2 / 3, align=True)
    tail.prop_enum(settings, axis, "AVERAGE")
    tail.prop_enum(settings, axis, "ZERO")


class ZAIO_PT_panel(bpy.types.Panel):
    bl_label = "Z Auto Instance Offset"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Z_AIO"

    def draw(self, context):
        layout = self.layout
        layout.operator_context = "INVOKE_DEFAULT"
        settings = _preferences(context)
        draw_presets(layout)
        controls = layout.column(align=True)
        controls.enabled = not _store.load_error
        for axis in ("x", "y", "z"):
            draw_axis(controls, settings, axis)
        layout.separator()
        source = layout.row()
        source.enabled = not _store.load_error
        source.prop(settings, "source", text="")
        layout.operator("zaio.apply", text="Set Offset")
        layout.label(text="Leaf collections only")
        if _store.error:
            layout.label(text="Settings storage error (see Add-on Preferences)", icon="ERROR")


classes = (
    ZAIO_Preferences, ZAIO_OT_select_preset, ZAIO_MT_presets,
    ZAIO_OT_save_new_preset, ZAIO_OT_save_preset_changes,
    ZAIO_OT_rename_preset, ZAIO_OT_delete_preset, ZAIO_OT_apply, ZAIO_PT_panel,
)


def register():
    global _store
    _store = _make_store()
    registered = []
    try:
        for cls in classes:
            bpy.utils.register_class(cls)
            registered.append(cls)
    except Exception:
        for cls in reversed(registered):
            bpy.utils.unregister_class(cls)
        _store = None
        raise


def unregister():
    global _store
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
    _store = None
