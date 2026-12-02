import runpy

import bpy
from mathutils import Vector

project = '/home/seb/Projects/mjolnir'
geometry = runpy.run_path(project+'/mjolnir_geometry.py',run_name='mjolnir_geometry')
collection = geometry['collection']
tubes = geometry['tubes']
scene = bpy.context.scene
root = bpy.data.objects['Mjolnir_Root']
rock = bpy.data.objects['Basalt · fractured plinth']
stage = collection('06 · Studio and camera')
storm = collection('05 · Storm discharge')


def rock_surface(point):
    inverse = rock.matrix_world.inverted()
    hit, surface, _, _ = rock.ray_cast(inverse @ Vector((point[0],point[1],3)),(0,0,-1))
    if not hit:
        raise RuntimeError(f'No rock below {point}')
    return rock.matrix_world @ surface


def lowest_hammer_point():
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    lowest = Vector((0,0,float('inf')))
    for part in root.children:
        obj = part.evaluated_get(depsgraph)
        mesh = obj.to_mesh()
        if mesh:
            low = min((obj.matrix_world @ v.co for v in mesh.vertices),key=lambda p:p.z)
            if low.z < lowest.z:
                lowest = low
            obj.to_mesh_clear()
    return lowest


source = bpy.data.curves['Storm · blue corona']
original = [[(point.co.xyz.copy(),point.radius) for point in s.points]
            for s in source.splines]
assert len(original)==10
parts = [obj for name in ('01 · Hammer head','02 · Engraving and silverwork')
         for obj in bpy.data.collections[name].objects if obj != root]


def fit_head(scale):
    for obj in parts:
        obj.scale.x = scale
    point = lowest_hammer_point()
    root.location.z += rock_surface(point).z-point.z
    point = lowest_hammer_point()
    return point.z-rock_surface(point).z


fit_head(1.0)
old_root_matrix = root.matrix_world.copy()
old_root_inverse = old_root_matrix.inverted()
head_scale = .78
gap = fit_head(head_scale)
assert abs(gap)<1.e-5, f'Hammer-rock gap is {gap}'
print(f'Head shortened by {(1-head_scale)*100:.0f}%; rock contact gap = {gap:.8f}')

for obj in list(storm.objects):
    bpy.data.objects.remove(obj,do_unlink=True)
for old in ('Discharge bounce · right','Discharge bounce · left'):
    obj = bpy.data.objects.get(old)
    if obj:
        bpy.data.objects.remove(obj,do_unlink=True)

lights = {
    'Key · warm overhead silk': 50,
    'Fill · frontal silver card': 140,
    'Rim · cool storm edge': 80,
    'Rim · copper bounce': 62,
    'Sweep · distant storm veil': 25,
}
for name,energy in lights.items():
    bpy.data.lights[name].energy = energy
bpy.data.lights['Fill · frontal silver card'].color = (.82,.85,1.0)
bpy.data.lights['Rim · copper bounce'].color = (.92,.72,1.0)
scene.world.node_tree.nodes.get('Background').inputs['Strength'].default_value = .18


def glow_material(name,color,strength):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color,1)
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    emission = tree.nodes.new('ShaderNodeEmission')
    emission.inputs['Color'].default_value = (*color,1)
    emission.inputs['Strength'].default_value = strength
    output = tree.nodes.new('ShaderNodeOutputMaterial')
    output.location.x = 225
    tree.links.new(emission.outputs[0],output.inputs['Surface'])
    return mat.name


def add_spill(name,position,color,power,radius):
    data = bpy.data.lights.new(name,'POINT')
    data.energy = power
    data.color = color
    data.shadow_soft_size = radius
    if hasattr(data,'use_shadow_jitter'):
        data.use_shadow_jitter = True
    obj = bpy.data.objects.new(name,data)
    storm.objects.link(obj)
    obj.location = position
    return obj


def recolor_bolt(name,indices,arc_color,core_color,light_color,target,energies):
    main, *branches = [original[i] for i in indices]
    local = old_root_inverse @ main[0][0]
    local.x *= head_scale
    new_start = root.matrix_world @ local
    start_shift = new_start-main[0][0]
    new_tip = rock_surface(target)+Vector((0,0,.006))
    tip_shift = new_tip-main[-1][0]

    def warp(position,t):
        weight = 1-t
        return position+start_shift*weight**3+tip_shift*(1-weight**2)

    points = [(warp(p,i/(len(main)-1)),radius) for i,(p,radius) in enumerate(main)]
    strokes = [([(*position,radius) for position,radius in points],False)]
    for branch in branches:
        source_index = min(range(len(main)),key=lambda i:(main[i][0]-branch[0][0]).length_squared)
        shift = points[source_index][0]-main[source_index][0]
        strokes.append(([(*(p+shift),radius) for p,radius in branch],False))

    corona = glow_material(name+' · corona',arc_color,3.8)
    filament = glow_material(name+' · filament',core_color,6.1)
    tubes(name+' · corona',strokes,.014,storm,corona,sides=1)
    tubes(name+' · filament',strokes,.0048,storm,filament,sides=1)

    for label,t,offset,radius,power in (
        ('steel',.16,(0,-.32,.09),.30,energies[0]),
        ('rock',.59,(0,-.14,.02),.39,energies[1]),
        ('ground',.95,(0,-.06,.21),.34,energies[2]),
    ):
        spot = points[round(t*(len(points)-1))][0]+Vector(offset)
        add_spill(name+' · spill on '+label,spot,light_color,power,radius)
    print(f'{name} grounded at {tuple(round(v,3) for v in new_tip)}')


recolor_bolt('01 · Hot pink',(3,4,5),(1,.006,.255),(1,.17,.45),
             (1,.012,.25),(-3.19,-.66),(152,93,76))
recolor_bolt('02 · Violet',(0,1,2),(.235,.024,1),(.48,.29,1),
             (.235,.036,1),(2.65,-.88),(164,99,87))
recolor_bolt('03 · Coral',(8,9),(1,.097,.022),(1,.38,.16),
             (1,.125,.036),(.77,-1.47),(112,65,56))

# Keep the handle legible under the low-energy fill and let the discharges shape the foreground.
scene.camera.data.shift_y -= .008
focus = scene.camera.data.dof.focus_object
focus.location.z = root.location.z
glare = scene.compositing_node_group.nodes.get('Glare')
if glare is not None and 'Strength' in glare.inputs:
    glare.inputs['Strength'].default_value = .49
    glare.inputs['Threshold'].default_value = 1.02

runpy.run_path(project+'/step6_gpu_render.py',init_globals={'mjolnir_preview':True},
               run_name='mjolnir_revision_preview')
