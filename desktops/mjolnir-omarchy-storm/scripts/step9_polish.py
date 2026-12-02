"""Refine cloud structure and lightning exposure after reviewing the draft."""
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

scene = bpy.context.scene
plumes = bpy.data.collections['08 · Impact dust and vapor']
strikes = bpy.data.collections['09 · Lightning strikes']


def change_light(name, watts, factor, location=None, radius=None):
    obj = strikes.objects[name]
    obj.data.energy = watts
    obj.data.volume_factor = factor
    if location:
        obj.location = location
    if radius:
        obj.data.shadow_soft_size = radius


def copy_light(source, name, location, energy, radius, volume, color=None):
    light = strikes.objects.get(name)
    if light is None:
        light = strikes.objects[source].copy()
        light.data = light.data.copy()
        light.name = name
        light.data.name = name
        strikes.objects.link(light)
    change_light(name,energy,volume,location,radius)
    light.data.use_shadow = False
    if color:
        light.data.color = color
    return light


def copy_cloud(source, name, location, scale, angle):
    obj = plumes.objects.get(name)
    if obj is None:
        obj = plumes.objects[source].copy()
        obj.name = name
        plumes.objects.link(obj)
    obj.location = location
    obj.scale = scale
    obj.rotation_euler.z = angle


def relabel_density(material_name, stops, distortion):
    tree = bpy.data.materials[material_name].node_tree
    by_label = {node.label:node for node in tree.nodes if node.label}
    by_label['Turbulent shaping'].inputs['Distortion'].default_value = distortion
    by_label['Billows and frayed edges'].inputs['Detail'].default_value = 3.5
    ramp = by_label['Break apart the cloud body'].color_ramp
    for element,(position,value) in zip(list(ramp.elements),stops):
        element.position = position
        element.color = (value,value,value,1)
    border = by_label['Fade out at domain boundary'].color_ramp
    border.elements[0].position = .32
    border.elements[1].position = .504


def carve_cloud_edges(material_name):
    tree = bpy.data.materials[material_name].node_tree
    by_label = {node.label:node for node in tree.nodes if node.label}
    texture = by_label['Billows and frayed edges']
    ramp = by_label['Break apart the cloud body']
    texture.inputs['Scale'].default_value = 6.8
    worley = by_label.get('Turbulent cell seams') or tree.nodes.new('ShaderNodeTexVoronoi')
    worley.label = 'Turbulent cell seams'
    worley.feature = 'DISTANCE_TO_EDGE'
    worley.inputs['Scale'].default_value = 9.3
    tree.links.new(texture.inputs['Vector'].links[0].from_socket,worley.inputs['Vector'])
    seam = by_label.get('Thin dust in cell seams') or tree.nodes.new('ShaderNodeMapRange')
    seam.label = 'Thin dust in cell seams'
    seam.clamp = True
    seam.inputs['From Max'].default_value = .14
    seam.inputs['To Min'].default_value = .34
    seam.inputs['To Max'].default_value = 1.08
    tree.links.new(worley.outputs['Distance'],seam.inputs['Value'])
    breakup = by_label.get('Break up the density before contrast') or tree.nodes.new('ShaderNodeMath')
    breakup.label = 'Break up the density before contrast'
    breakup.operation = 'MULTIPLY'
    tree.links.new(texture.outputs['Fac'],breakup.inputs[0])
    tree.links.new(seam.outputs[0],breakup.inputs[1])
    tree.links.new(breakup.outputs[0],ramp.inputs['Fac'])


def exposed_contact_plate():
    group = bpy.data.collections['07 · Impact basin and ejecta']
    name = 'Crater · split basalt gripping the lower striking corner'
    if group.objects.get(name):
        return
    bed = group.objects['Crater · fractured terrain and radial fault cuts'].data
    surface = BVHTree.FromPolygons([v.co for v in bed.vertices], [p.vertices for p in bed.polygons],
                                   all_triangles=True)
    outline = [(-1.43,-.50),(-1.12,-.78),(-.58,-.71),(-.39,-.45),
               (-.63,-.19),(-1.19,-.17)]
    verts = []
    for x,y in outline:
        p,_,_,_ = surface.ray_cast(Vector((x,y,4)),Vector((0,0,-1)))
        verts.append((x,y,p.z-.055))
    verts += [(-1.32,-.49,.147),(-1.04,-.69,.184),(-.60,-.63,.118),
              (-.48,-.44,.090),(-.69,-.23,.145),(-1.12,-.24,.194),
              (-.85,-.44,.172)]
    faces = [(5,4,3,2,1,0)]
    for i in range(6):
        j = (i+1)%6
        faces.extend(((i,j,j+6),(i,j+6,i+6),(i+6,j+6,12)))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],faces)
    mesh.materials.append(bpy.data.materials['Impact basalt · coarse weathered crust'])
    mesh.materials.append(bpy.data.materials['Impact basalt · freshly split faces'])
    for face in mesh.polygons:
        face.material_index = int(face.index in (4,5,8,11,14,17,18))
    mesh.update()
    group.objects.link(bpy.data.objects.new(name,mesh))


relabel_density('Impact vapor · ascending cauliflower billows',
                ((.25,.025),(.43,.34),(.68,1.85)), .43)
relabel_density('Impact vapor · rolling wall of dust',
                ((.26,.04),(.44,.38),(.71,1.65)), .30)
relabel_density('Impact vapor · low wisps of pulverized basalt',
                ((.25,.04),(.50,.40),(.76,1.21)), .25)
carve_cloud_edges('Impact vapor · ascending cauliflower billows')
carve_cloud_edges('Impact vapor · rolling wall of dust')

# Backlight the raised rolls and leave unlit pockets between the dense lobes.
plumes.objects['Vapor · rising pink column'].location = (-4.60,1.15,1.51)
copy_cloud('Vapor · rising pink column','Vapor · curling magenta crest',
           (-5.02,2.52,2.52),(3.55,2.82,3.65),-.71)
plumes.objects['Vapor · curling magenta crest'].rotation_euler.y = -.37
plumes.objects['Vapor · violet crest'].location = (4.38,1.47,1.47)
plumes.objects['Vapor · distant violet billows'].location = (5.16,4.19,2.25)
plumes.objects['Vapor · distant violet billows'].rotation_euler.z = .58
copy_cloud('Vapor · rear wall of the impact basin','Vapor · distant ash behind the haft',
           (-1.83,5.02,1.93),(5.65,2.75,2.69),.37)

change_light('Strike · Hot pink pulse 3',133,.76,(-4.83,.56,2.05),.78)
change_light('Strike · Hot pink pulse 4',94,1.08,(-6.54,2.81,1.96),.93)
change_light('Strike · Hot pink fork radiance 2',19,.74)
copy_light('Strike · Hot pink pulse 4','Strike · pink flare behind crest',
           (-5.11,4.42,3.04),118,1.13,1.02,(1,.073,.29))
copy_light('Strike · Hot pink pulse 4','Strike · scattered rose light in rear ash',
           (-1.18,5.98,2.30),36,1.13,.63,(.70,.16,1))

change_light('Strike · Violet pulse 2',92,1.12)
change_light('Strike · Violet pulse 3',132,.72,(4.95,2.09,2.75),.89)
change_light('Strike · Violet pulse 4',111,1.10,(6.0,4.75,2.05),.9)
change_light('Strike · Violet fork radiance 1',21,.70)
copy_light('Strike · Violet pulse 4','Strike · violet flare behind crest',
           (5.38,5.34,3.44),150,1.14,1.19,(.24,.15,1))

change_light('Strike · Coral pulse 1',96,1.4)
change_light('Strike · Coral pulse 3',87,1.25)
copy_light('Strike · Coral pulse 2','Strike · coral scatter at forging contact',
           (-1.12,-1.33,.50),30,.35,.47,(1,.38,.16))
copy_light('Strike · Coral pulse 2','Strike · coral grazes ejected foreground stone',
           (-1.40,-4.55,.91),33,.61,.41,(1,.30,.16))
copy_light('Strike · Violet pulse 4','Strike · violet grazes right outer apron',
           (4.67,-3.02,1.22),29,.73,.60,(.32,.19,1))

rim = bpy.data.objects['Rim · cool storm edge']
rim.data.energy = 60
rim.location = (1.1,2.25,5.87)
rim.rotation_euler = (Vector((-.9,0,3.81))-rim.location).to_track_quat('-Z','Y').to_euler()

for key,value in {
    'volumetric_start': 19.5,
    'volumetric_end': 35.5,
    'volumetric_tile_size': '4',
    'volumetric_samples': 56,
}.items():
    if hasattr(scene.eevee,key):
        setattr(scene.eevee,key,value)

for name in ('Impact basalt · coarse weathered crust','Impact basalt · freshly split faces','Impact basalt · ash-dusted faces'):
    material = bpy.data.materials[name]
    material.node_tree.nodes['Bump.001'].inputs['Strength'].default_value = .46

exposed_contact_plate()

print('Refined broken cloud density, crest backscatter and grounding light at the forging')
