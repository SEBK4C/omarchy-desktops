import runpy

import bpy
from mathutils import Vector

project = '/home/seb/Projects/mjolnir'
scene = bpy.context.scene
camera = scene.camera.data
camera.name = 'Hero 61 mm'
camera.lens = 61
camera.shift_y -= .0375

# Keep the fractured sides crisp while taking the triangulation out of the lit crown.
rock = bpy.data.objects['Basalt · fractured plinth']
for face in rock.data.polygons[:360]:
    face.use_smooth = True
    face.material_index = 0


def nodes(material, kind):
    return [node for node in bpy.data.materials[material].node_tree.nodes
            if node.bl_idname == kind]


def shade_ramp(ramp, factor):
    for elem in ramp.color_ramp.elements:
        elem.color = (*[channel*factor for channel in elem.color[:3]],1)


stone = 'Basalt | volcanic stone'
stone_cells, stone_color, _ = nodes(stone,'ShaderNodeValToRGB')
stone_cells.color_ramp.elements[0].color = (.44,.44,.44,1)
stone_cells.color_ramp.elements[1].color = (.82,.82,.82,1)
shade_ramp(stone_color,.68)
fine, layered = nodes(stone,'ShaderNodeBump')
fine.inputs['Distance'].default_value = .029
layered.inputs['Distance'].default_value = .077

steel_fine, steel_forging = nodes('Uru | forged steel','ShaderNodeBump')
steel_fine.inputs['Distance'].default_value = .009
steel_forging.inputs['Distance'].default_value = .024
recess = nodes('Iron | recessed panels','ShaderNodeBump')[0]
recess.inputs['Distance'].default_value = .020
bpy.data.lights['Rim · cool storm edge'].energy = 1480

for name,factor in (('Leather | raised grain',.74),('Leather | dark backing',.69)):
    shade_ramp(nodes(name,'ShaderNodeValToRGB')[0],factor)
    surface = nodes(name,'ShaderNodeBsdfPrincipled')[0]
    surface.inputs['Sheen Weight'].default_value = .15

# Move the braiding and edge stitches to the outer face visible in the hero pose.
strap = bpy.data.objects['Wrist strap · shaped leather loop']
vertices = strap.data.vertices
centers = [sum((vertices[i+j].co for j in range(4)),Vector())/4
           for i in range(0,len(vertices),4)]
for name in ('Wrist strap · stitched edges','Wrist strap · three interwoven leather cords'):
    for spline in bpy.data.objects[name].data.splines:
        for index,(point,center) in enumerate(zip(spline.points,centers)):
            first = vertices[4*index].co
            outer = vertices[4*index+2].co
            front = (outer-first).normalized()
            delta = point.co.xyz-center
            point.co.xyz -= 2*delta.dot(front)*front

bpy.data.curves['Storm · blue corona'].bevel_depth = .0137
bpy.data.curves['Storm · white-hot channels'].bevel_depth = .0048
glare = scene.compositing_node_group.nodes.get('Glare')
if glare is not None and 'Strength' in glare.inputs:
    glare.inputs['Strength'].default_value = .34

print('Stage 7: tightened composition, exposed the braid, softened lightning and basalt detail')
runpy.run_path(project+'/step6_gpu_render.py',run_name='mjolnir_final_render')
