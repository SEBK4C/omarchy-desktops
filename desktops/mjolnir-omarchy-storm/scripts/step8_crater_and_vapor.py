"""Build the impact set around the existing Mjölnir model in the live scene."""
import math
import random

import bpy
from mathutils import Vector, noise
from mathutils.bvhtree import BVHTree

scene = bpy.context.scene
rng = random.Random(23191)
tau = math.tau
sin, cos, exp = math.sin, math.cos, math.exp
CAMERA = scene.camera


def make_collection(name):
    old = bpy.data.collections.get(name)
    if old:
        for obj in list(old.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        return old
    group = bpy.data.collections.new(name)
    scene.collection.children.link(group)
    return group


terrain_group = make_collection('07 · Impact basin and ejecta')
plumes_group = make_collection('08 · Impact dust and vapor')
arcs_group = make_collection('09 · Lightning strikes')
for name in ('04 · Basalt pedestal', '05 · Storm discharge'):
    group = bpy.data.collections[name]
    group.hide_render = True
    group.hide_viewport = True

bpy.context.view_layer.update()
forging = bpy.data.objects['Uru forging'].evaluated_get(bpy.context.evaluated_depsgraph_get())
contact = min((forging.matrix_world @ vertex.co for vertex in forging.data.vertices),
              key=lambda vertex: vertex.z)
cx, cy = -.42, -.14
rx, ry = 4.65, 3.40


def mesh_object(name, vertices, faces, group, materials):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    group.objects.link(obj)
    for material in materials:
        mesh.materials.append(material)
    return obj


def material(name):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    return mat, nodes, mat.node_tree.links.new


def set_input(link, node, key, value):
    if isinstance(value, bpy.types.NodeSocket):
        link(value, node.inputs[key])
    else:
        node.inputs[key].default_value = value


def scalar(nodes, link, op, left, right=0, label=''):
    node = nodes.new('ShaderNodeMath')
    node.operation = op
    node.label = label
    set_input(link, node, 0, left)
    set_input(link, node, 1, right)
    return node.outputs[0]


def vector(nodes, link, op, left, right, label=''):
    node = nodes.new('ShaderNodeVectorMath')
    node.operation = op
    node.label = label
    set_input(link, node, 0, left)
    set_input(link, node, 'Scale' if op == 'SCALE' else 1, right)
    return node.outputs['Value' if op == 'LENGTH' else 'Vector']


def field(nodes, link, coordinates, scale, detail, roughness=.65, distortion=0, label=''):
    node = nodes.new('ShaderNodeTexNoise')
    node.label = label
    link(coordinates, node.inputs['Vector'])
    node.inputs['Scale'].default_value = scale
    node.inputs['Detail'].default_value = detail
    node.inputs['Roughness'].default_value = roughness
    node.inputs['Distortion'].default_value = distortion
    return node


def ramp(nodes, link, value, stops, label=''):
    node = nodes.new('ShaderNodeValToRGB')
    node.label = label
    link(value, node.inputs['Fac'])
    colors = node.color_ramp
    colors.interpolation = 'EASE'
    for i, (position, color) in enumerate(stops):
        element = colors.elements[i] if i < 2 else colors.elements.new(position)
        element.position = position
        element.color = (*color, 1)
    return node.outputs['Color']


def basalt(name, brightness, warm):
    mat, nodes, link = material(name)
    pos = nodes.new('ShaderNodeNewGeometry').outputs['Position']
    large = field(nodes, link, pos, 2.7, 4, distortion=.30, label='Fractured color bands')
    flakes = field(nodes, link, pos, 15, 2.5, label='Cooled lava flakes')
    grain = field(nodes, link, pos, 74, 2, label='Fine pitting')
    ridges = vector(nodes, link, 'MULTIPLY', pos, (1.0, 1.0, 2.65), 'Thin cooling layers')
    bedding = field(nodes, link, ridges, 7.5, 2.5)
    colorfield = scalar(nodes, link, 'ADD', large.outputs['Fac'],
                        scalar(nodes, link, 'MULTIPLY', bedding.outputs['Fac'], .23))
    colors = [(p, tuple(level * brightness * shade for shade in warm))
              for p, level in ((.22, .013), (.82, .143), (.51, .050), (.65, .092))]
    surface = nodes.new('ShaderNodeBsdfPrincipled')
    link(ramp(nodes, link, colorfield, colors, 'Basalt, ash and fracture faces'),
         surface.inputs['Base Color'])
    rough = scalar(nodes, link, 'ADD', .55,
                   scalar(nodes, link, 'MULTIPLY', flakes.outputs['Fac'], .43))
    link(rough, surface.inputs['Roughness'])
    small_bump = nodes.new('ShaderNodeBump')
    small_bump.inputs['Distance'].default_value = .024
    small_bump.inputs['Strength'].default_value = .43
    link(grain.outputs['Fac'], small_bump.inputs['Height'])
    large_bump = nodes.new('ShaderNodeBump')
    large_bump.inputs['Distance'].default_value = .115
    large_bump.inputs['Strength'].default_value = .55
    link(small_bump.outputs['Normal'], large_bump.inputs['Normal'])
    link(scalar(nodes, link, 'ADD', flakes.outputs['Fac'],
                scalar(nodes, link, 'MULTIPLY', bedding.outputs['Fac'], .47)),
         large_bump.inputs['Height'])
    link(large_bump.outputs['Normal'], surface.inputs['Normal'])
    output = nodes.new('ShaderNodeOutputMaterial')
    link(surface.outputs[0], output.inputs['Surface'])
    return mat


ground_mat = basalt('Impact basalt · coarse weathered crust', .80, (.86, .91, 1.0))
broken_mat = basalt('Impact basalt · freshly split faces', 1.21, (.95, .96, 1.0))
ash_mat = basalt('Impact basalt · ash-dusted faces', 1.14, (1.0, .87, .78))
rock_mats = [ground_mat, broken_mat, ash_mat]


def geological_noise(x, y, scale, seed):
    return noise.noise_vector(Vector((x * scale, y * scale, seed)), noise_basis='PERLIN_ORIGINAL').x


def polar(x, y):
    x, y = (x-cx)/rx, (y-cy)/ry
    return math.hypot(x, y), math.atan2(y, x)


def ridge_radius(t):
    return 1 + .072*sin(5*t+.6) + .048*sin(9*t-1.6) + .025*cos(16*t)


faults = [(tau*(i+rng.uniform(-.24,.24))/21, rng.uniform(.020,.050),
           rng.uniform(.11,.33), rng.uniform(.61,1.81)) for i in range(21)]


def unseated_height(x, y):
    r, a = polar(x, y)
    rim_r = ridge_radius(a)
    from_rim = r-rim_r
    front = .45 + .55 * max(0, .30+.70*sin(a))
    breach = 1 - .63 * exp(-((a+1.50)/.36)**2)
    height = .02 + (1-exp(-(r/.65)**2))*.12
    height += (1.13 + .22*sin(4*a+.8) + .18*cos(9*a)) * front * breach * exp(-(from_rim/.165)**2)
    height += (.29 + .20*cos(3*a-.36)) * front * exp(-((from_rim-.34)/.17)**2)
    height -= .22 * exp(-((from_rim+.20)/.135)**2)
    height -= .15 * exp(-((from_rim-.18)/.074)**2)
    height += (.27+.22*min(r,2)) * geological_noise(x,y,.58,11.3)
    height += (.12+.11*min(r,2)) * geological_noise(x,y,1.75,43.2)
    height += .11 * geological_noise(x,y,4.35,7.65)
    height += .052 * geological_noise(x,y,10.5,63.2)
    height += .15 * sin(x*.62+y*.42) * (1-exp(-(r/1.5)**2))
    height += .46 * max(0,min(1,(y-4)/8)) * (1+.35*cos(x*.49))
    for angle,width,depth,end in faults:
        # Crooked radial cuts deepen where they cross the raised inner rim.
        delta = (a-angle-.050*sin(11*r+angle)-.031*sin(24*r-angle)+math.pi) % tau-math.pi
        edge = max(0,min(1,(r-.21)*5,(end-r)*4))
        height -= depth * edge * exp(-((delta*r)/width)**2)
    return height


bed_offset = contact.z + .043 - unseated_height(contact.x, contact.y)


def height(x,y):
    seat = exp(-(((x-contact.x)/.56)**2+((y-contact.y)/.55)**2))
    return unseated_height(x,y) + seat * bed_offset


# The sloped outer apron extends beyond the shot. Sector ridges rise from a single bed.
columns, rows = 222, 164
vertices, faces = [], []
for j in range(rows+1):
    for i in range(columns+1):
        x = -17+i*37/columns
        y = -14+j*34/rows
        if 0 < i < columns and 0 < j < rows:
            x += rng.uniform(-.064,.064)
            y += rng.uniform(-.083,.083)
        vertices.append((x,y,height(x,y)))
for j in range(rows):
    for i in range(columns):
        a = j*(columns+1)+i
        b, c, d = a+1, a+columns+1, a+columns+2
        faces.extend(((a,b,c),(b,d,c)) if rng.random()<.5 else ((a,b,d),(a,d,c)))
bed = mesh_object('Crater · fractured terrain and radial fault cuts', vertices, faces, terrain_group, rock_mats)
bed_bvh = BVHTree.FromPolygons(vertices, faces, all_triangles=True)


def bed_z(x, y):
    point, _, _, _ = bed_bvh.ray_cast(Vector((x,y,9)), Vector((0,0,-1)))
    return point.z if point is not None else height(x,y)


# A small exposed contact shelf follows the actual forging vertex. It is embedded in the bed.
patch_v = [(contact.x,contact.y,contact.z + .044)]
patch_f = []
for k in range(12):
    a = tau*k/12
    x = contact.x+.38*cos(a)
    y = contact.y+.30*sin(a)
    patch_v.append((x,y,bed_z(x,y)-.035))
    patch_f.append((0,k+1,1+((k+1)%12)))
mesh_object('Crater · contact shelf beneath Uru', patch_v, patch_f, terrain_group, [ground_mat])
print(f'Forging seated {patch_v[0][2]-contact.z:.3f} Blender units into fractured contact shelf')


class RockBatch:
    def __init__(self):
        self.vertices, self.faces, self.indices = [], [], []

    def rock(self, x, y, z, sizes, angle, pitch, sharp=.35):
        base = len(self.vertices)
        n = rng.choice((5,6,7))
        sx, sy, sz = sizes
        cp, sp, ca, sa = cos(pitch), sin(pitch), cos(angle), sin(angle)
        outline = [(tau*k/n + rng.uniform(-.16,.16), rng.uniform(.76,1.14)) for k in range(n)]
        shear = rng.uniform(-.30,.26)
        crown = rng.uniform(-.22,.33)
        for radius, level in ((.73,-.60),(1.0,-.17),(.69, .59)):
            for a, distance in outline:
                xx = sx*(radius*distance*cos(a) + shear*level)
                yy = sy*(radius*distance*sin(a) + crown*level)
                zz = sz*(level+rng.uniform(-sharp,sharp))
                horizontal = xx*cp-zz*sp
                self.vertices.append((x+horizontal*ca-yy*sa, y+horizontal*sa+yy*ca, z+xx*sp+zz*cp))
        xx, yy, zz = sx*shear*.54, sy*crown*.56, sz*rng.uniform(.51,.79)
        horizontal = xx*cp-zz*sp
        top = len(self.vertices)
        self.vertices.append((x+horizontal*ca-yy*sa, y+horizontal*sa+yy*ca, z+xx*sp+zz*cp))
        self.faces.append(tuple(reversed(range(base,base+n))))
        self.indices.append(0)
        for k in range(n):
            nxt = (k+1)%n
            for j in (0,1):
                a, b = base+j*n+k, base+j*n+nxt
                c, d = a+n, b+n
                if rng.random()<.47:
                    self.faces.append((a,b,d,c))
                    self.indices.append(rng.choices((0,1,2),(.4,.51,.09))[0])
                else:
                    self.faces.extend(((a,b,c),(b,d,c)))
                    self.indices.extend(rng.choices((0,1,2),(.44,.45,.11),k=2))
            self.faces.append((base+2*n+k,base+2*n+nxt,top))
            self.indices.append(rng.choices((0,1,2),(.6,.22,.18))[0])

    def build(self, name):
        obj = mesh_object(name,self.vertices,self.faces,terrain_group,rock_mats)
        for face,index in zip(obj.data.polygons,self.indices):
            face.material_index = index
        return obj


rim = RockBatch()
for i in range(110):
    a = tau*i/110+rng.uniform(-.11,.11)
    tier = rng.choices((-.23,.00,.30),(.33,.51,.16))[0]
    r = ridge_radius(a)+tier+rng.uniform(-.12,.12)
    x, y = cx+rx*r*cos(a), cy+ry*r*sin(a)
    near = min(1,max(0,-sin(a)))
    breach = exp(-((a-4.77)/.39)**2)
    size = rng.uniform(.24,.90)*(1-.33*near)*(1-.40*breach)
    long = size*rng.uniform(.82,1.4)
    tall = size*rng.uniform(.55,1.19)
    rim.rock(x,y,bed_z(x,y)-.025,(long,size*.58,tall),a+rng.uniform(-.56,.54),
             rng.uniform(.35,.91),.28)
rim.build('Crater · upturned slabs across three rim tiers')
rim_bvh = BVHTree.FromPolygons(rim.vertices,rim.faces)


def rock_z(x,y):
    point,_,_,_ = rim_bvh.ray_cast(Vector((x,y,9)),Vector((0,0,-1)))
    return max(bed_z(x,y),point.z) if point is not None else bed_z(x,y)


ejecta = RockBatch()
for i in range(1290):
    a = rng.uniform(0,tau)
    r = rng.uniform(.37,2.38)
    band = 1+.08*sin(11*a+.7)+.14*sin(16*a+r)
    x,y = cx+rx*r*cos(a)*band, cy+ry*r*sin(a)*band
    if math.hypot(x-contact.x,y-contact.y)<.58 or (abs(x)<1.9 and abs(y)<.98):
        continue
    size = rng.uniform(.046,.33) if i<355 else rng.uniform(.014,.089)
    if i<90:
        size *= rng.uniform(1.0,1.92)
    h = rng.uniform(.39,1.10)*size
    ejecta.rock(x,y,bed_z(x,y)+h*.14,
                (size*rng.uniform(1.0,1.89),size*rng.uniform(.48,1.0),h),
                a+rng.uniform(-.62,.62),rng.uniform(-.36,.74),.30)
ejecta.build('Crater · basalt boulders, gravel and radial spall')

airborne = RockBatch()
for side in (-1,1):
    for k in range(28):
        x = side*rng.uniform(2.6,6.4)
        y = rng.uniform(-.38,4)
        z = bed_z(x,y)+rng.uniform(.24,2.25)
        size = rng.uniform(.019,.111) * (1.35 if k<9 else 1)
        airborne.rock(x,y,z,(size,size*.56,size*.8),rng.uniform(0,tau),rng.uniform(-1.3,1.3))
airborne.build('Crater · suspended fragments at the shock front')


def density_material(name, lobes, density, color, fine_scale):
    mat,nodes,link = material(name)
    generated = nodes.new('ShaderNodeTexCoord').outputs['Generated']
    warp_field = field(nodes,link,generated,3.8,2.3,.67,.10,'Turbulent shaping')
    warp = vector(nodes,link,'SUBTRACT',warp_field.outputs['Color'],(.5,.5,.5))
    coords = vector(nodes,link,'ADD',generated,vector(nodes,link,'SCALE',warp,.24))
    mass = 0
    for center, radii, weight in lobes:
        local = vector(nodes,link,'SUBTRACT',coords,center)
        sphere = vector(nodes,link,'MULTIPLY',local,tuple(1/r for r in radii))
        distance = vector(nodes,link,'LENGTH',sphere,(0,0,0))
        local_density = ramp(nodes,link,distance,[(.23,(1,1,1)),(1.0,(0,0,0))],'Soft-edged lobe')
        local_density = scalar(nodes,link,'MULTIPLY',local_density,weight)
        # Add rounded lobes with enough overlap to preserve rolling cloud contours.
        mass = scalar(nodes,link,'ADD',mass,local_density)
    fine = field(nodes,link,coords,fine_scale,3.1,.68,.23,'Billows and frayed edges')
    texture = ramp(nodes,link,fine.outputs['Fac'],
                   [(.24,(.025,.025,.025)),(.74,(1.27,1.27,1.27)),(.48,(.43,.43,.43))],
                   'Break apart the cloud body')
    # Explicit falloff keeps distortion from pulling density into a box boundary.
    border = vector(nodes,link,'SUBTRACT',generated,(.5,.5,.5))
    border = vector(nodes,link,'LENGTH',border,(0,0,0))
    soft = ramp(nodes,link,border,[(.26,(1,1,1)),(.52,(0,0,0))],'Fade out at domain boundary')
    density_field = scalar(nodes,link,'MULTIPLY',mass,texture)
    density_field = scalar(nodes,link,'MULTIPLY',density_field,
                           scalar(nodes,link,'MULTIPLY',soft,density))
    volume = nodes.new('ShaderNodeVolumePrincipled')
    volume.inputs['Color'].default_value = (*color,1)
    volume.inputs['Anisotropy'].default_value = .51
    link(density_field,volume.inputs['Density'])
    output = nodes.new('ShaderNodeOutputMaterial')
    link(volume.outputs[0],output.inputs['Volume'])
    return mat


tower = density_material('Impact vapor · ascending cauliflower billows',[
    ((.35,.49,.33),(.31,.36,.25),.95),
    ((.56,.46,.40),(.30,.29,.26),.8),
    ((.61,.53,.58),(.25,.27,.25),.88),
    ((.49,.47,.70),(.26,.26,.23),.77),
    ((.60,.53,.79),(.16,.18,.16),.56),
    ((.30,.54,.53),(.22,.23,.22),.64),
    ((.40,.62,.65),(.20,.20,.21),.50),
],2.65,(.69,.75,.86),5.2)
bank = density_material('Impact vapor · rolling wall of dust',[
    ((.22,.52,.45),(.22,.32,.28),.60),
    ((.41,.51,.48),(.27,.34,.31),.83),
    ((.54,.48,.61),(.25,.31,.29),.80),
    ((.68,.56,.63),(.25,.29,.29),.70),
    ((.77,.48,.46),(.19,.27,.23),.62),
    ((.43,.42,.29),(.23,.27,.23),.55),
],2.25,(.75,.68,.63),5.7)
sweep = density_material('Impact vapor · low wisps of pulverized basalt',[
    ((.28,.5,.50),(.24,.35,.30),.69),
    ((.46,.51,.51),(.30,.31,.32),.86),
    ((.67,.47,.47),(.26,.32,.29),.71),
    ((.77,.57,.60),(.18,.27,.25),.54),
],1.22,(.73,.69,.66),5.8)

box_v = [(-.5,-.5,-.5),(.5,-.5,-.5),(.5,.5,-.5),(-.5,.5,-.5),
         (-.5,-.5,.5),(.5,-.5,.5),(.5,.5,.5),(-.5,.5,.5)]
box_f = [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]


def cloud(name, location, dimensions, angle, mat):
    obj = mesh_object(name,box_v,box_f,plumes_group,[mat])
    obj.location = location
    obj.scale = dimensions
    obj.rotation_euler.z = angle
    return obj


cloud('Vapor · rising pink column',(-4.75,.95,1.54),(3.8,2.45,3.65),.23,tower)
cloud('Vapor · far left ejecta cloud',(-6.60,2.80,1.58),(4.5,3.3,3.1),-.29,bank)
cloud('Vapor · left curling lower flank',(-3.85,-1.55,.59),(4.70,2.05,1.43),-.22,sweep)
cloud('Vapor · violet crest', (4.72,1.43,1.70),(4.8,3.1,3.96),2.82,tower)
cloud('Vapor · distant violet billows',(5.26,4.05,2.15),(5.5,3.35,4.1),.29,bank)
cloud('Vapor · right rolling basin lip',(3.53,-1.55,.60),(5.1,2.0,1.55),.20,sweep)
cloud('Vapor · rear wall of the impact basin',(-.41,3.93,1.40),(6.1,2.15,2.22),-.09,bank)
cloud('Vapor · trailing shockwave at front left',(-4.1,-4.25,.25),(6.5,1.35,1.05),-.31,sweep)


def emit(name, rgb, strength):
    mat,nodes,link = material(name)
    emission = nodes.new('ShaderNodeEmission')
    emission.inputs['Color'].default_value = (*rgb,1)
    emission.inputs['Strength'].default_value = strength
    out = nodes.new('ShaderNodeOutputMaterial')
    link(emission.outputs[0],out.inputs['Surface'])
    mat.diffuse_color = (*rgb,1)
    return mat


def ground(x,y):
    return (x,y,rock_z(x,y)+.007)


def discharge(guide, amplitude, levels):
    points = [Vector(v) for v in guide]
    for i in range(levels):
        subdivided = []
        for a,b in zip(points,points[1:]):
            flow = b-a
            axis = flow.cross(Vector((.17,.77,1.0))).normalized()
            up = flow.cross(axis).normalized()
            reach = min(amplitude * (.61**i), flow.length*.47)
            middle = a.lerp(b, .50+rng.uniform(-.12,.12))
            middle += axis*rng.uniform(-reach,reach) + up*rng.uniform(-reach,reach)
            subdivided.extend((a,middle))
        points = subdivided+[points[-1]]
    return points


def filament(name, strokes, thickness, mat, trim=1):
    data = bpy.data.curves.new(name,'CURVE')
    data.dimensions = '3D'
    data.resolution_u = 1
    data.bevel_depth = thickness
    data.bevel_resolution = 1
    data.materials.append(mat)
    for points, start_radius, end_radius in strokes:
        spline = data.splines.new('POLY')
        spline.points.add(len(points)-1)
        for i,(vertex,point) in enumerate(zip(spline.points,points)):
            ratio = i/(len(points)-1)
            vertex.co = (*point,1)
            vertex.radius = (start_radius*(1-ratio)+end_radius*ratio) * trim
    obj = bpy.data.objects.new(name,data)
    arcs_group.objects.link(obj)
    return obj


def spark_volume(name, color, strength, at, radius, shadow=False, volume=1.5):
    data = bpy.data.lights.new(name,'POINT')
    data.color = color
    data.energy = strength
    data.shadow_soft_size = radius
    data.use_shadow = shadow
    if hasattr(data,'volume_factor'):
        data.volume_factor = volume
    obj = bpy.data.objects.new(name,data)
    arcs_group.objects.link(obj)
    obj.location = at
    return obj


palette = {
    'Hot pink': ((1,.008,.15),(1,.29,.57),(1,.037,.24)),
    'Violet': ((.25,.026,1),(.62,.42,1),(.287,.087,1)),
    'Coral': ((1,.13,.024),(1,.55,.29),(1,.215,.062)),
}
pink = [(-1.070,-.544,1.156),(-2.01,-.67,1.40),(-3.54,-.54,1.94),
        (-4.65,-.13,1.77),ground(-5.18,.05)]
violet = [(1.794,-.656,2.248),(2.87,-.25,2.44),(3.91,.52,2.76),
          (4.91,.12,2.02),ground(4.53,-.42)]
coral = [(1.525,-.899,1.503),(1.02,-1.38,1.01),(.69,-2.14,.66),
         (.13,-2.56,.62),ground(-.24,-3.22)]
strike_specs = {
    'Hot pink': (pink, [(-5.87,1.22,2.48),(-5.56,1.35,3.18),(-6.68,1.96,2.71),
                       ground(-5.52,-2.12)],
                 [((-1.64,-1.58,1.48),125,.43),((-3.44,-.68,1.79),117,.47),
                  ((-4.81,.18,2.38),208,.65),((-6.25,2.45,2.05),98,.76)]),
    'Violet': (violet, [(5.44,2.01,3.89),(6.82,2.88,3.36),(6.27,1.12,2.94),
                        ground(5.89,1.58)],
                [((2.26,-.77,1.89),145,.44),((3.91,.44,2.63),104,.38),
                 ((5.09,2.25,2.89),226,.73),((6.24,3.64,1.75),119,.69)]),
    'Coral': (coral, [ground(2.34,-2.95),(1.95,-3.40,.91),(-1.57,-3.53,.39)],
              [((1.11,-1.62,1.06),106,.32),((.36,-2.44,.81),88,.35),
               ((-2.36,-1.90,1.10),107,.61)]),
}

for color_name,(guide, branch_tips, lights) in strike_specs.items():
    glow, core, light = palette[color_name]
    glow_mat = emit(f'Strike · {color_name} corona',glow,4.2)
    core_mat = emit(f'Strike · {color_name} current',core,10.5)
    main = discharge(guide,.23 if color_name!='Coral' else .14,5)
    strokes = [(main,1.04,.60)]
    for i,tip in enumerate(branch_tips):
        t = (.52,.65,.76,.82)[i]
        root_point = main[round((len(main)-1)*t)]
        tip = Vector(tip)
        mid = root_point.lerp(tip,.45) + Vector((rng.uniform(-.25,.25),rng.uniform(-.28,.31),.16))
        branch = discharge([root_point,mid,tip],.19 if color_name!='Coral' else .11,4)
        strokes.append((branch,.58,.035))
        rootlet = branch[len(branch)//2]
        twig_tip = rootlet.lerp(tip,.63) + Vector((rng.uniform(-.46,.46),rng.uniform(-.29,.29),.33))
        strokes.append((discharge([rootlet,twig_tip],.095,4),.28,.015))
    filament(f'Strike · {color_name} corona',strokes,.014,glow_mat)
    filament(f'Strike · {color_name} filament',strokes,.0054,core_mat)
    at = Vector(guide[-1])
    spark_volume(f'Strike · {color_name} wall contact', light, 138 if color_name!='Coral' else 99,
                 at+Vector((0,-.14,.23)),.26,True,.87)
    for i,(point, watts, radius) in enumerate(lights):
        spark_volume(f'Strike · {color_name} pulse {i+1}', light, watts, point, radius,
                     i == 0, 1.4 if i<2 else 1.75)
    for i in range(3):
        at_branch = Vector(branch_tips[i])
        if i!=0 or color_name!='Coral':
            spark_volume(f'Strike · {color_name} fork radiance {i+1}',light,
                         24 if color_name!='Coral' else 18, at_branch,.22,False,1.1)

    # Short streaks reveal the flow away from the hammer and the flash at each anchor.
    sparks = []
    for i in range(53 if color_name!='Coral' else 40):
        branch, _, _ = strokes[rng.randrange(len(strokes))]
        origin = at if i<15 else branch[rng.randrange(len(branch))]
        a = origin + Vector((rng.gauss(0,.27),rng.gauss(0,.23),rng.uniform(.035,.43)))
        if a.z<rock_z(a.x,a.y)+.035:
            continue
        drift = Vector((a.x-cx,a.y-cy,rng.uniform(1.9,5.9))).normalized()
        length = rng.uniform(.018,.138) * (1.15 if i<15 else .75)
        b = a + drift*length
        sparks.append(([a,b], rng.uniform(.20,.56), .045))
    filament(f'Strike · {color_name} incandescent ejecta',sparks,.0083,core_mat)


studio = bpy.data.collections['06 · Studio and camera']
for obj in studio.objects:
    if obj.type == 'LIGHT':
        obj.data.energy = 0
rim_light = studio.objects['Rim · cool storm edge']
rim_light.location = (1.4,1.9,5.6)
rim_light.rotation_euler = (Vector((-.9,0,3.55))-rim_light.location).to_track_quat('-Z','Y').to_euler()
rim_light.data.energy = 48
rim_light.data.color = (.55,.53,1.0)
rim_light.data.volume_factor = .18

world = scene.world
world.use_nodes = True
background = world.node_tree.nodes.get('Background')
for edge in list(background.inputs['Color'].links):
    world.node_tree.links.remove(edge)
background.inputs['Color'].default_value = (.012,.008,.023,1)
background.inputs['Strength'].default_value = .24
CAMERA.data.dof.aperture_fstop = 10
scene.render.engine = 'BLENDER_EEVEE'
scene.render.resolution_x = 1920
scene.render.resolution_y = 1080

eevee = scene.eevee
for key,value in {
    'use_volume_custom_range': True,
    'volumetric_start': 15.0,
    'volumetric_end': 39.0,
    'volumetric_tile_size': '8',
    'volumetric_samples': 48,
    'volumetric_sample_distribution': .36,
    'use_volumetric_shadows': True,
    'volumetric_shadow_samples': 12,
    'use_raytracing': False,
    'taa_samples': 12,
    'taa_render_samples': 64,
}.items():
    if hasattr(eevee,key):
        setattr(eevee,key,value)

glare = scene.compositing_node_group.nodes.get('Glare')
if glare is not None and 'Strength' in glare.inputs:
    glare.inputs['Strength'].default_value = .53
    glare.inputs['Threshold'].default_value = 1.15
    glare.inputs['Size'].default_value = .36

print(f'Built {len(bed.data.polygons):,} terrain facets, {len(plumes_group.objects)} procedural cloud domains and three grounded lightning systems')
