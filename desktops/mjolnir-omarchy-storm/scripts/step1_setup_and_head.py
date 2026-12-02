from pathlib import Path
import runpy

globals().update(runpy.run_path('/home/seb/Projects/mjolnir/mjolnir_geometry.py',
                               run_name='mjolnir_geometry'))

scene = bpy.context.scene
if bpy.data.filepath or set(scene.objects.keys()) != {'Cube', 'Camera', 'Light'}:
    raise RuntimeError('Expected the verified, unsaved default Blender scene')
for obj in list(scene.objects):
    bpy.data.objects.remove(obj, do_unlink=True)
scene.render.engine = 'BLENDER_EEVEE'
scene.view_settings.view_transform = 'AgX'
for look in ('AgX - Medium High Contrast', 'AgX - Medium High Contrast Punchy'):
    try:
        scene.view_settings.look = look
        break
    except TypeError:
        pass

for name, color in {
    'Uru | forged steel': (.20, .24, .28, 1),
    'Silver | burnished inlay': (.67, .57, .41, 1),
    'Iron | recessed panels': (.072, .084, .098, 1),
    'Leather | raised grain': (.19, .07, .032, 1),
    'Leather | dark backing': (.088, .037, .025, 1),
    'Thread | flax': (.34, .18, .074, 1),
    'Basalt | volcanic stone': (.125, .148, .166, 1),
    'Basalt | fractured seams': (.065, .080, .098, 1),
    'Arc | cyan corona': (.06, .48, 1, 1),
    'Arc | hot filament': (.31, .75, 1, 1),
    'Stage | charcoal': (.037, .046, .060, 1),
}.items():
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = color

head_group = collection('01 · Hammer head')
root = bpy.data.objects.new('Mjolnir_Root', None)
head_group.objects.link(root)
root.empty_display_size = 0.3
head = box('Uru forging', (4.38, 1.76, 1.52), (0, 0, 0), .22, head_group,
           'Uru | forged steel', root, segments=1)
# A narrow pass catches light on the two shoulders of each broad chamfer.
primary, weighted = head.modifiers
primary.show_expanded = False
edge = head.modifiers.new('Polished chamfer shoulders', 'BEVEL')
edge.width = .021
edge.segments = 2
edge.limit_method = 'ANGLE'
edge.angle_limit = .36
head.modifiers.move(len(head.modifiers)-1, len(head.modifiers)-2)
view((0, 0, 0), 8.25, (4, -9, 4))
print(f'Stage 1: {head.name}, {scene.render.engine}, {scene.view_settings.look}')
