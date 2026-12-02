import runpy

from bpy_extras.object_utils import world_to_camera_view

globals().update(runpy.run_path('/home/seb/Projects/mjolnir/mjolnir_geometry.py',
                               run_name='mjolnir_geometry'))
scene = bpy.context.scene
group = collection('06 · Studio and camera')


def shader(name):
    mat = bpy.data.materials[name]
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    output = tree.nodes.new('ShaderNodeOutputMaterial')
    output.location = (740,80)
    surface = tree.nodes.new('ShaderNodeBsdfPrincipled')
    surface.location = (430,80)
    tree.links.new(surface.outputs['BSDF'],output.inputs['Surface'])
    coords = tree.nodes.new('ShaderNodeTexCoord')
    coords.location = (-1050,50)
    return tree,surface,coords


def noise(tree,coords,scale,detail,roughness,loc):
    node = tree.nodes.new('ShaderNodeTexNoise')
    node.location = loc
    node.inputs['Scale'].default_value = scale
    node.inputs['Detail'].default_value = detail
    node.inputs['Roughness'].default_value = roughness
    tree.links.new(coords,node.inputs['Vector'])
    return node.outputs['Fac']


def ramp(tree,factor,stops,loc):
    node = tree.nodes.new('ShaderNodeValToRGB')
    node.location = loc
    colors = node.color_ramp
    for i,(position,color) in enumerate(stops):
        el = colors.elements[i] if i<2 else colors.elements.new(position)
        el.position = position
        if isinstance(color,(int,float)):
            color = (color,color,color,1)
        el.color = color
    tree.links.new(factor,node.inputs['Fac'])
    return node.outputs['Color']


def bump(tree,height,strength,distance,loc,normal=None):
    node = tree.nodes.new('ShaderNodeBump')
    node.location = loc
    node.inputs['Strength'].default_value = strength
    node.inputs['Distance'].default_value = distance
    tree.links.new(height,node.inputs['Height'])
    if normal:
        tree.links.new(normal,node.inputs['Normal'])
    return node.outputs['Normal']


def math_node(tree,operation,a,b,loc):
    node = tree.nodes.new('ShaderNodeMath')
    node.operation = operation
    node.location = loc
    for socket,value in zip(node.inputs,(a,b)):
        if isinstance(value,(int,float)):
            socket.default_value = value
        else:
            tree.links.new(value,socket)
    return node.outputs[0]


tree,surface,coords = shader('Uru | forged steel')
surface.inputs['Metallic'].default_value = .83
patina = noise(tree,coords.outputs['Object'],6.3,3.8,.7,(-780,440))
pits = noise(tree,coords.outputs['Object'],79,2,.71,(-780,-250))
forging = noise(tree,coords.outputs['Object'],16,3,.72,(-780,10))
separate = tree.nodes.new('ShaderNodeSeparateXYZ')
separate.location = (-1060,670)
tree.links.new(coords.outputs['Generated'],separate.inputs[0])
axes = []
for i in range(3):
    half = math_node(tree,'SUBTRACT',separate.outputs[i],.5,(-840-i*8,960+i*151))
    absolute = math_node(tree,'ABSOLUTE',half,0,(-640,960+i*151))
    axes.append(absolute)
xy = math_node(tree,'MINIMUM',axes[0],axes[1],(-430,1308))
xz = math_node(tree,'MINIMUM',axes[0],axes[2],(-430,1125))
yz = math_node(tree,'MINIMUM',axes[1],axes[2],(-430,940))
edge = math_node(tree,'MAXIMUM',math_node(tree,'MAXIMUM',xy,xz,(-250,1200)),yz,(-55,1100))
wear = ramp(tree,edge,[(.335,0),(.495,.47)],(139,1010))
variation = ramp(tree,patina,[(.21,(.075,.100,.125,1)),
                              (.79,(.226,.267,.303,1))],(-500,470))
mix = tree.nodes.new('ShaderNodeMixRGB')
mix.blend_type = 'MIX'
mix.location = (183,583)
mix.inputs[2].default_value = (.40,.45,.48,1)
tree.links.new(wear,mix.inputs[0])
tree.links.new(variation,mix.inputs[1])
tree.links.new(mix.outputs[0],surface.inputs['Base Color'])
tree.links.new(ramp(tree,patina,[(.18,.27),(.86,.43)],(-211,356)),surface.inputs['Roughness'])
fine = bump(tree,pits,.19,.012,(-250,-177))
tree.links.new(bump(tree,forging,.26,.040,(110,-130),fine),surface.inputs['Normal'])

tree,surface,coords = shader('Iron | recessed panels')
surface.inputs['Metallic'].default_value = .57
surface.inputs['Roughness'].default_value = .52
pits = noise(tree,coords.outputs['Object'],44,2,.66,(-760,114))
tree.links.new(ramp(tree,pits,[(.19,(.023,.032,.042,1)),
                            (.82,(.080,.100,.113,1))],(-430,130)),surface.inputs['Base Color'])
tree.links.new(bump(tree,pits,.31,.033,(40,-90)),surface.inputs['Normal'])

tree,surface,coords = shader('Silver | burnished inlay')
surface.inputs['Metallic'].default_value = .78
patina = noise(tree,coords.outputs['Object'],14,3,.65,(-740,165))
tree.links.new(ramp(tree,patina,[(.13,(.28,.21,.128,1)),
                            (.76,(.65,.57,.41,1))],(-465,173)),surface.inputs['Base Color'])
tree.links.new(ramp(tree,patina,[(.20,.28),(.86,.48)],(-175,148)),surface.inputs['Roughness'])
tree.links.new(bump(tree,patina,.15,.014,(70,-110)),surface.inputs['Normal'])

for name,dark,light in (
    ('Leather | raised grain',(.060,.024,.012,1),(.223,.096,.043,1)),
    ('Leather | dark backing',(.025,.010,.006,1),(.105,.040,.021,1)),
):
    tree,surface,coords = shader(name)
    surface.inputs['Sheen Weight'].default_value = .22
    surface.inputs['Coat Weight'].default_value = .085
    surface.inputs['Coat Roughness'].default_value = .53
    grain = noise(tree,coords.outputs['Object'],93,2.1,.73,(-745,-152))
    wear = noise(tree,coords.outputs['Object'],6.7,3.8,.7,(-745,222))
    tree.links.new(ramp(tree,wear,[(.19,dark),(.82,light)],(-470,227)),surface.inputs['Base Color'])
    tree.links.new(ramp(tree,wear,[(.19,.48),(.82,.76)],(-175,160)),surface.inputs['Roughness'])
    tree.links.new(bump(tree,wear,.20,.021,(145,-139),
                        bump(tree,grain,.37,.017,(-241,-147))),surface.inputs['Normal'])

tree,surface,coords = shader('Thread | flax')
surface.inputs['Base Color'].default_value = (.36,.182,.077,1)
surface.inputs['Roughness'].default_value = .79
surface.inputs['Sheen Weight'].default_value = .28

tree,surface,coords = shader('Basalt | volcanic stone')
pos = coords.outputs['Object']
cloud = noise(tree,pos,2.14,5.3,.73,(-790,484))
grain = noise(tree,pos,49,2.7,.76,(-790,-110))
chip = tree.nodes.new('ShaderNodeTexVoronoi')
chip.location = (-793,161)
chip.feature = 'DISTANCE_TO_EDGE'
chip.inputs['Scale'].default_value = 8.6
tree.links.new(pos,chip.inputs['Vector'])
cell = ramp(tree,chip.outputs['Distance'],[(.006,.16),(.105,.75)],(-470,35))
rock_relief = math_node(tree,'MULTIPLY',cloud,cell,(-116,42))
tree.links.new(ramp(tree,cloud,[(.18,(.016,.025,.038,1)),
                              (.79,(.137,.162,.178,1))],(-461,468)),surface.inputs['Base Color'])
tree.links.new(ramp(tree,grain,[(.19,.44),(.82,.82)],(-170,288)),surface.inputs['Roughness'])
surface.inputs['Coat Weight'].default_value = .14
surface.inputs['Coat Roughness'].default_value = .37
small = bump(tree,grain,.44,.038,(-250,-150))
tree.links.new(bump(tree,rock_relief,.49,.109,(141,-108),small),surface.inputs['Normal'])

tree,surface,coords = shader('Basalt | fractured seams')
surface.inputs['Base Color'].default_value = (.018,.024,.031,1)
surface.inputs['Roughness'].default_value = .86
grain = noise(tree,coords.outputs['Object'],39,2,.73,(-740,5))
tree.links.new(bump(tree,grain,.34,.047,(145,-100)),surface.inputs['Normal'])

tree,surface,coords = shader('Stage | charcoal')
surface.inputs['Roughness'].default_value = .84
surface.inputs['Base Color'].default_value = (.017,.025,.039,1)

for name,color,power in (
    ('Arc | cyan corona',(.015,.39,1,1),3.7),
    ('Arc | hot filament',(.27,.72,1,1),21.0),
):
    tree,surface,_ = shader(name)
    surface.inputs['Base Color'].default_value = color
    surface.inputs['Emission Color'].default_value = color
    surface.inputs['Emission Strength'].default_value = power
    surface.inputs['Roughness'].default_value = .28

world = bpy.data.worlds.new('North sky · ink to steel')
world.use_nodes = True
scene.world = world
tree = world.node_tree
background = tree.nodes.get('Background')
direction = tree.nodes.new('ShaderNodeTexCoord')
direction.location = (-620,70)
channels = tree.nodes.new('ShaderNodeSeparateXYZ')
channels.location = (-423,70)
tree.links.new(direction.outputs['Normal'],channels.inputs[0])
gradient = ramp(tree,channels.outputs['Z'],[(.02,(.023,.036,.071,1)),
                                          (.88,(.090,.112,.163,1))],(-220,80))
tree.links.new(gradient,background.inputs['Color'])
background.inputs['Strength'].default_value = .38

if hasattr(scene.eevee,'use_raytracing'):
    scene.eevee.use_raytracing = True
if hasattr(scene.eevee,'shadow_pool_size'):
    scene.eevee.shadow_pool_size = '128'
if hasattr(scene.eevee,'taa_samples'):
    scene.eevee.taa_samples = 16
if hasattr(scene.eevee,'ray_tracing_options'):
    options = scene.eevee.ray_tracing_options
    if hasattr(options,'resolution_scale'):
        options.resolution_scale = '4'
    if hasattr(options,'screen_trace_quality'):
        options.screen_trace_quality = .3


def area(name,location,target,power,color,size,height=None):
    data = bpy.data.lights.new(name,'AREA')
    data.energy = power
    data.color = color
    data.shape = 'RECTANGLE' if height else 'DISK'
    data.size = size
    if height:
        data.size_y = height
    if hasattr(data,'use_shadow_jitter'):
        data.use_shadow_jitter = True
    obj = finish(bpy.data.objects.new(name,data),group)
    obj.location = location
    obj.rotation_euler = (Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()
    return obj


area('Key · warm overhead silk',(-4.7,-5.7,7.2),(-.2,0,1.08),1550,(1.0,.84,.68),4.4,3.2)
area('Fill · frontal silver card',(3.7,-6.0,4.0),(.25,0,1.4),950,(.75,.85,1),3.3,5.2)
area('Rim · cool storm edge',(2.4,3.5,6.6),(-.6,0,1.7),1850,(.34,.57,1.0),3.1,5.0)
area('Rim · copper bounce',(-4.6,2.6,3.2),(-.9,0,1.3),700,(1.0,.61,.32),2.6,3.6)
area('Sweep · distant storm veil',(.5,3.4,6.8),(.2,8.0,-1),1050,(.31,.45,.72),7.2,5.0)


def spark(name,location,power):
    data = bpy.data.lights.new(name,'POINT')
    data.energy = power
    data.color = (.055,.35,1)
    data.shadow_soft_size = .47
    obj = finish(bpy.data.objects.new(name,data),group)
    obj.location = location


spark('Discharge bounce · right',(2.88,-.75,.78),56)
spark('Discharge bounce · left',(-2.51,-1.02,.68),44)

scene.render.resolution_x = 1920
scene.render.resolution_y = 1080
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGB'
scene.render.film_transparent = False
hero = bpy.data.cameras.new('Hero 56 mm')
hero.lens = 56
hero.dof.use_dof = True
hero.dof.aperture_fstop = 7.1
focus = finish(bpy.data.objects.new('Focus · engraving and chamfer',None),group)
focus.empty_display_size = .18
focus.location = (.36,-.59,1.20)
hero.dof.focus_object = focus
camera = finish(bpy.data.objects.new('Hero Camera',hero),group)
scene.camera = camera
direction = Vector((.345,-1,.29)).normalized()
target = Vector((-.58,0,1.60))
camera.rotation_euler = direction.to_track_quat('Z','Y').to_euler()

# Frame evaluated geometry, including the end of the leather loop, against the title-safe margin.
root = bpy.data.objects['Mjolnir_Root']
bpy.context.view_layer.update()
depsgraph = bpy.context.evaluated_depsgraph_get()
subjects = [*root.children,*collection('04 · Basalt pedestal').objects,
            *collection('05 · Storm discharge').objects]
corners = [evaluated.matrix_world @ Vector(corner)
           for obj in subjects for evaluated in (obj.evaluated_get(depsgraph),)
           for corner in evaluated.bound_box]
lo,hi = 12.0,26.0
for _ in range(18):
    distance = (lo+hi)/2
    camera.location = target+distance*direction
    bpy.context.view_layer.update()
    screen = [world_to_camera_view(scene,camera,point) for point in corners]
    w = max(p.x for p in screen)-min(p.x for p in screen)
    h = max(p.y for p in screen)-min(p.y for p in screen)
    if w>.89 or h>.89:
        lo = distance
    else:
        hi = distance
hero.shift_x += (max(p.x for p in screen)+min(p.x for p in screen))/2-.5
hero.shift_y += ((max(p.y for p in screen)+min(p.y for p in screen))/2-.49)*9/16

for window in bpy.context.window_manager.windows:
    for area_ in window.screen.areas:
        if area_.type == 'VIEW_3D':
            space = area_.spaces.active
            space.overlay.show_overlays = False
            space.region_3d.view_perspective = 'CAMERA'
            space.region_3d.view_camera_zoom = 12
            space.shading.type = 'RENDERED'
            area_.tag_redraw()

scene.render.filepath = '//mjolnir_render.png'
bpy.ops.wm.save_as_mainfile(filepath=str(PROJECT/'mjolnir.blend'))
print(f'Stage 5: node shaders, storm lights, 56 mm hero camera; raytracing={scene.eevee.use_raytracing}')
print('Scene saved and live viewport switched to rendered camera view')
