bl_info = {"name":"Z Auto Instance Offset (Z_AIO)", "author":"Oleksandr Gubanov",
           "version":(0,1,0), "blender":(3,2,0), "category":"Object",
           "location":"View3D > Sidebar > Z_AIO"}
import bpy
from bpy.props import EnumProperty, PointerProperty
from .core import roots, leaves, calculate

AXES = [('MIN','Min','Minimum'), ('MAX','Max','Maximum'),
        ('AVERAGE','Average','Mean'), ('ZERO','Zero','World zero')]

class ZAIO_Settings(bpy.types.PropertyGroup):
    method: EnumProperty(items=[('AVERAGE','Average','Mean root origin'),
                               ('MANUAL','Manual','Per-axis settings')], default='MANUAL')
    x: EnumProperty(items=AXES, default='MIN')
    y: EnumProperty(items=AXES, default='MIN')
    z: EnumProperty(items=AXES, default='ZERO')

class ZAIO_OT_preset(bpy.types.Operator):
    bl_idname = 'zaio.near_2d'
    bl_label = 'Ближний2Д'
    bl_options = {'REGISTER','UNDO'}
    def execute(self, context):
        s = context.scene.zaio_settings
        s.method = 'MANUAL'
        s.x, s.y, s.z = 'MIN','MIN','ZERO'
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
    bl_label = 'Set Instance Offset'
    bl_options = {'REGISTER','UNDO'}
    source: EnumProperty(items=[('OBJECTS','Selected Objects',''),
                                ('COLLECTIONS','Selected Collections',''),
                                ('ALL','All Collections','')])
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

class ZAIO_PT_panel(bpy.types.Panel):
    bl_label = 'Z Auto Instance Offset'
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'Z_AIO'
    def draw(self, context):
        l = self.layout
        s = context.scene.zaio_settings
        l.operator('zaio.near_2d')
        l.prop(s,'method',expand=True)
        if s.method == 'MANUAL':
            for axis in ('x','y','z'):
                r = l.row(align=True)
                r.label(text=axis.upper())
                r.prop(s,axis,expand=True)
        l.separator()
        for src,label in [('OBJECTS','From Selected Objects'),('COLLECTIONS','From Selected Collections'),('ALL','All Collections')]:
            l.operator('zaio.apply',text=label).source = src
        l.label(text='Leaf collections only')

classes = (ZAIO_Settings, ZAIO_OT_preset, ZAIO_OT_apply, ZAIO_PT_panel)
def register():
    for cls in classes:
        bpy.utils.register_class(cls)
    bpy.types.Scene.zaio_settings = PointerProperty(type=ZAIO_Settings)
def unregister():
    del bpy.types.Scene.zaio_settings
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
