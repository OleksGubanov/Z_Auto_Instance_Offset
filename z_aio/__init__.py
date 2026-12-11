bl_info = {"name":"Z Auto Instance Offset (Z_AIO)", "author":"Oleksandr Gubanov",
           "version":(0,2,0), "blender":(3,2,0), "category":"Object",
           "location":"View3D > Sidebar > Z_AIO"}
import bpy
from bpy.props import EnumProperty, PointerProperty, StringProperty
from .core import roots, leaves, calculate
from .presets import DEFAULT_ID, PresetStore, settings_tuple, apply_values

AXES = [('MIN','Min','Minimum'), ('MAX','Max','Maximum'),
        ('AVERAGE','Average','Mean'), ('ZERO','Zero','World zero')]
SOURCES = [('OBJECTS','Selected Objects','Process leaf collections associated with selected objects'),
           ('COLLECTIONS','Selected Collections','Process selected Outliner collections and their leaf descendants'),
           ('ALL','All Collections','Process all leaf collections in this blend file')]
_store = None


class ZAIO_Settings(bpy.types.PropertyGroup):
    method: EnumProperty(items=[('AVERAGE','Average','Mean root origin'),
                               ('MANUAL','Manual','Per-axis settings')], default='MANUAL')
    x: EnumProperty(items=AXES, default='MIN')
    y: EnumProperty(items=AXES, default='MIN')
    z: EnumProperty(items=AXES, default='ZERO')
    source: EnumProperty(name='Source', items=SOURCES, default='OBJECTS')
    preset_id: StringProperty(default=DEFAULT_ID, options={'HIDDEN'})


class ZAIO_OT_select_preset(bpy.types.Operator):
    bl_idname = 'zaio.select_preset'
    bl_label = 'Select Preset'
    bl_description = 'Load the saved offset settings'
    bl_options = {'INTERNAL'}
    preset_id: StringProperty(options={'HIDDEN'})

    def execute(self, context):
        p = _store.get(self.preset_id)
        if not p:
            self.report({'WARNING'}, 'Preset not found')
            return {'CANCELLED'}
        s = context.scene.zaio_settings
        apply_values(s, p['values'])
        s.preset_id = p['id']
        return {'FINISHED'}


class ZAIO_MT_presets(bpy.types.Menu):
    bl_label = 'Presets'
    bl_description = ('Select a saved preset. Custom means the current settings are not saved '
                      'as the selected preset. Use + to save a new preset or the save icon to update the selected preset for reuse')

    def draw(self, context):
        s = context.scene.zaio_settings
        layout = self.layout
        if not _store.items:
            layout.label(text='No saved presets')
        for p in _store.items:
            icon = 'CHECKMARK' if p['id'] == s.preset_id and _store.matches(s) else 'NONE'
            op = layout.operator('zaio.select_preset', text=p['name'], icon=icon, translate=False)
            op.preset_id = p['id']


class ZAIO_OT_manage_preset(bpy.types.Operator):
    bl_idname = 'zaio.manage_preset'
    bl_label = 'Manage Preset'
    bl_options = {'INTERNAL'}
    action: EnumProperty(items=[('ADD','New Preset',''), ('SAVE','Update Preset',''),
                                ('RENAME','Rename Preset',''), ('DELETE','Delete Preset','')],
                         options={'HIDDEN'})
    name: StringProperty(name='Name')
    preset_id: StringProperty(options={'HIDDEN'})

    @classmethod
    def description(cls, context, properties):
        return {'ADD': 'Save the current settings as a new preset for reuse',
                'SAVE': 'Update the selected preset with the current custom settings',
                'RENAME': 'Rename the selected saved preset',
                'DELETE': 'Delete the selected saved preset'}.get(properties.action, 'Manage preset')

    def invoke(self, context, event):
        s = context.scene.zaio_settings
        self.preset_id = s.preset_id
        p = _store.get(self.preset_id)
        if self.action == 'ADD':
            self.name = _store.next_name()
            return context.window_manager.invoke_props_dialog(self)
        if not p:
            self.report({'WARNING'}, 'Select a saved preset first')
            return {'CANCELLED'}
        if self.action == 'RENAME':
            self.name = p['name']
            return context.window_manager.invoke_props_dialog(self)
        if self.action == 'DELETE':
            return context.window_manager.invoke_confirm(self, event)
        return self.execute(context)

    def draw(self, context):
        self.layout.prop(self, 'name')

    def execute(self, context):
        s = context.scene.zaio_settings
        key = self.preset_id or s.preset_id
        try:
            if self.action == 'ADD':
                s.preset_id = _store.add(self.name, settings_tuple(s))
            elif self.action == 'SAVE':
                _store.update(key, settings_tuple(s))
                s.preset_id = key
            elif self.action == 'RENAME':
                _store.rename(key, self.name)
            elif self.action == 'DELETE':
                _store.remove(key)
                if s.preset_id == key:
                    s.preset_id = ''
        except (OSError, ValueError) as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        self.report({'INFO'}, {'ADD':'Preset created', 'SAVE':'Preset updated',
                              'RENAME':'Preset renamed', 'DELETE':'Preset deleted'}[self.action])
        return {'FINISHED'}


def outliner_selection(context):
    result = set()
    for area in context.screen.areas:
        if area.type == 'OUTLINER':
            region = next((r for r in area.regions if r.type=='WINDOW'), None)
            if region:
                with context.temp_override(area=area, region=region):
                    result.update(i for i in getattr(context,'selected_ids',())
                                  if isinstance(i,bpy.types.Collection))
    return result

class ZAIO_OT_apply(bpy.types.Operator):
    bl_idname = 'zaio.apply'
    bl_label = 'Set Offset'
    bl_description = 'Set the instance offset of leaf collections using the current settings'
    bl_options = {'REGISTER','UNDO'}
    source: EnumProperty(name='Source', items=SOURCES, default='OBJECTS')
    def execute(self, context):
        s = context.scene.zaio_settings
        if self.source == 'OBJECTS':
            selected = set(context.selected_objects)
            start = [c for c in list(bpy.data.collections)+[context.scene.collection]
                     if any(o in selected for o in c.objects)]
        elif self.source == 'COLLECTIONS':
            start = outliner_selection(context)
        else:
            start = bpy.data.collections
        context.view_layer.update()
        updated = skipped = 0
        for c in leaves(start):
            if c == context.scene.collection or not getattr(c,'is_editable',c.library is None) or c.is_property_readonly('instance_offset'):
                skipped += 1
                continue
            offset = calculate([o.matrix_world.translation.copy() for o in roots(c.objects)],
                               (s.x,s.y,s.z), s.method=='AVERAGE')
            if offset is None:
                skipped += 1
                continue
            try:
                c.instance_offset = offset
            except (RuntimeError,TypeError,AttributeError):
                skipped += 1
                continue
            updated += 1
        self.report({'INFO'}, f'Updated: {updated} | Skipped: {skipped}')
        return {'FINISHED'} if updated else {'CANCELLED'}


def draw_presets(layout, settings):
    p = _store.get(settings.preset_id)
    clean = _store.matches(settings)
    split = layout.split(factor=0.23, align=True)
    split.label(text='Presets')
    row = split.row(align=True)
    row.menu('ZAIO_MT_presets', text=p['name'] if clean else 'Custom*', translate=False)
    for action, icon, enabled in (
            ('ADD','ADD',True), ('SAVE','FILE_TICK',bool(p) and not clean),
            ('RENAME','GREASEPENCIL',clean), ('DELETE','REMOVE',clean)):
        sub = row.row(align=True)
        sub.enabled = enabled and not _store.error
        sub.operator('zaio.manage_preset', text='', icon=icon).action = action
    if _store.error:
        layout.label(text='Preset file could not be read', icon='ERROR')


def draw_axis(layout, settings, axis):
    split = layout.split(factor=0.08, align=True)
    split.label(text=axis.upper())
    # Allocate more room to Average instead of four equal buttons.
    buttons = split.split(factor=0.20, align=True)
    buttons.prop_enum(settings, axis, 'MIN')
    rest = buttons.split(factor=0.25, align=True)
    rest.prop_enum(settings, axis, 'MAX')
    tail = rest.split(factor=2/3, align=True)
    tail.prop_enum(settings, axis, 'AVERAGE')
    tail.prop_enum(settings, axis, 'ZERO')


class ZAIO_PT_panel(bpy.types.Panel):
    bl_label = 'Z Auto Instance Offset'
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'Z_AIO'
    def draw(self, context):
        layout = self.layout
        layout.operator_context = 'INVOKE_DEFAULT'
        s = context.scene.zaio_settings
        draw_presets(layout, s)
        layout.prop(s, 'method', expand=True)
        if s.method == 'MANUAL':
            for axis in ('x','y','z'):
                draw_axis(layout, s, axis)
        layout.separator()
        layout.prop(s, 'source', text='')
        layout.operator('zaio.apply', text='Set Offset').source = s.source
        layout.label(text='Leaf collections only')


classes = (ZAIO_Settings, ZAIO_OT_select_preset, ZAIO_MT_presets,
           ZAIO_OT_manage_preset, ZAIO_OT_apply, ZAIO_PT_panel)
def register():
    global _store
    from pathlib import Path
    _store = PresetStore(Path(bpy.utils.user_resource('CONFIG')) / 'z_aio' / 'presets.json')
    for cls in classes:
        bpy.utils.register_class(cls)
    bpy.types.Scene.zaio_settings = PointerProperty(type=ZAIO_Settings)
def unregister():
    global _store
    del bpy.types.Scene.zaio_settings
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
    _store = None
