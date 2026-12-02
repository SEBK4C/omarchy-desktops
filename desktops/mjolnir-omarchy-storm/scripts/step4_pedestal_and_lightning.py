import runpy
from math import radians
from random import Random

globals().update(runpy.run_path('/home/seb/Projects/mjolnir/mjolnir_geometry.py',
                               run_name='mjolnir_geometry'))
scene = bpy.context.scene
root = bpy.data.objects['Mjolnir_Root']
bpy.data.objects['Haft · continuous overlapping spiral wrap'].modifiers['Leather strip backing'].offset = -1
root.rotation_euler = (radians(-4),radians(157),radians(-9))
root.location = (.40,.13,0)
bpy.context.view_layer.update()
depsgraph = bpy.context.evaluated_depsgraph_get()
lowest = Vector((0,0,float('inf')))
for child in root.children:
    evaluated = child.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    if mesh is None:
        continue
    for vertex in mesh.vertices:
        world = evaluated.matrix_world @ vertex.co
        if world.z < lowest.z:
            lowest = world
    evaluated.to_mesh_clear()
root.location.z = .025-lowest.z
contact = (lowest.x,lowest.y,.025)
bpy.context.view_layer.update()

rocks = collection('04 · Basalt pedestal')
basalt = 'Basalt | volcanic stone'
fissure = 'Basalt | fractured seams'
rng = Random(53)
count = 40
angles = [(i+rng.uniform(-.24,.24))*tau/count for i in range(count)]
silhouette = [rng.uniform(.91,1.08) for _ in angles]
rings = [
    (.26, 0), (.49, 0), (.71, 0), (.89, 0),
    (1.0, -.12), (1.055,-.29), (1.07,-.63), (.99,-.92), (.90,-1.035),
]
center = (-.13,.14)
vertices = [(center[0],center[1],-.015)]
for row,(fraction,height) in enumerate(rings):
    for i,angle in enumerate(angles):
        rad = fraction * silhouette[i] * rng.uniform(.977,1.029)
        x = center[0] + 3.56*cos(angle)*rad
        y = center[1] + 1.77*sin(angle)*rad + .13*cos(angle*2)*rad
        if row < 4:
            z = min(.025, -.016 + rng.uniform(-.105,.075)*fraction*1.6)
            # The crown is a planar patch under the actual deformed mesh contact.
            if (x-contact[0])**2+(y-contact[1])**2 < .83**2:
                z = .025
        else:
            z = height + rng.uniform(-.084,.070)
            if row == 4:
                z = min(.008,z)
            if row == len(rings)-1:
                z = height
        vertices.append((x,y,z))
faces = [(0,1+i,1+(i+1)%count) for i in range(count)]
for row in range(len(rings)-1):
    for i in range(count):
        j = (i+1)%count
        a,b = 1+row*count+i, 1+row*count+j
        c,d = b+count,a+count
        if row % 2 == i % 2:
            faces.extend(((a,b,c),(a,c,d)))
        else:
            faces.extend(((a,b,d),(b,c,d)))
faces.append(tuple(range(len(vertices)-count,len(vertices))))
stone = mesh_obj('Basalt · fractured plinth',vertices,faces,rocks,basalt)
stone.data.materials.append(bpy.data.materials[fissure])
for face in stone.data.polygons[count*5:]:
    if rng.random() < .15:
        face.material_index = 1

hit, anchor, normal, _ = stone.ray_cast((contact[0],contact[1],.18),(0,0,-1))
if not hit:
    raise RuntimeError('No pedestal directly beneath the hammer')
stone.location.z += contact[2]-anchor.z
bpy.context.view_layer.update()
print(f'Physical contact at {tuple(round(v,3) for v in contact)}, '
      f'pedestal surface Z={anchor.z+stone.location.z:.5f}')

# Trace fine fissures across the triangulated top and its broken outer edge.
seams = []
paths = [
    [(-2.87,-.57),(-2.58,-.50),(-2.29,-.31),(-1.88,-.27),(-1.60,.07),(-1.15,.17),(-.83,.38)],
    [(-2.28,-.31),(-2.11,-.52),(-1.75,-.74),(-1.44,-1.13),(-1.07,-1.49)],
    [(-.45,-1.51),(-.57,-1.17),(-.41,-.98),(-.45,-.66),(-.21,-.35),(-.11,-.14),(.31,-.08),(.57,.15)],
    [(-.44,-.66),(-.70,-.58),(-.93,-.62),(-1.18,-.46)],
    [(1.26,-1.53),(1.30,-1.30),(1.11,-.99),(1.31,-.70),(1.27,-.32),(1.56,-.11),(1.68,.22)],
    [(1.30,-.70),(1.62,-.64),(1.84,-.50),(2.14,-.58),(2.41,-.42),(2.91,-.36)],
    [(2.95,.58),(2.52,.62),(2.18,.41),(1.81,.49),(1.39,.38)],
    [(-2.79,.98),(-2.44,.72),(-2.11,.79),(-1.79,.64),(-1.52,.69),(-1.15,.47)],
]
for k,path in enumerate(paths):
    points = []
    for (x1,y1),(x2,y2) in zip(path,path[1:]):
        for i in range(10):
            t = i/10
            x = x1+(x2-x1)*t + rng.uniform(-.013,.013)*sin(pi*t)
            y = y1+(y2-y1)*t + rng.uniform(-.013,.013)*sin(pi*t)
            hit,p,_,_ = stone.ray_cast((x,y,1),(0,0,-1))
            if hit:
                width = .30+.62*(sin(pi*(len(points)+1)/(10*len(path)))**.6)
                points.append((x,y,p.z+stone.location.z+.001,width))
    if len(points)>1:
        seams.append((points,False))
tubes('Basalt · hairline fault network',seams,.013,rocks,fissure,sides=0)

for i in range(19):
    angle = rng.uniform(0,tau)
    x = center[0]+rng.uniform(3.43,4.0)*cos(angle)
    y = center[1]+rng.uniform(1.69,2.1)*sin(angle)
    d = rng.uniform(.072,.245)
    bottom = -1.022+stone.location.z
    n = 6
    shard = []
    for j in range(3):
        for k in range(n):
            t = k*tau/n + j*.14
            r = d*rng.uniform(.78,1.14)*[.73,1,.62][j]
            shard.append((x+r*cos(t),y+r*sin(t)*.77,bottom+j*d*.38*rng.uniform(.65,1.16)))
    polygons = [tuple(range(n)), tuple(range(2*n,3*n))]
    polygons += [(j*n+k,j*n+(k+1)%n,(j+1)*n+(k+1)%n,(j+1)*n+k)
                 for j in range(2) for k in range(n)]
    mesh_obj(f'Basalt spall {i+1:02d}',shard,polygons,rocks,basalt)

stage = collection('06 · Studio and camera')
floor_z = -1.032+stone.location.z
mesh_obj('Charcoal cyclorama', [(-200,-200,floor_z),(200,-200,floor_z),
         (200,200,floor_z),(-200,200,floor_z)],[(0,1,2,3)],stage,'Stage | charcoal',
         recalc=False)

energy = collection('05 · Storm discharge')
rng = Random(887)


def from_hammer(co):
    return tuple(root.matrix_world @ Vector(co))


def ground(x, y):
    hit, p, _, _ = stone.ray_cast((x,y,1),(0,0,-1))
    return (x,y,p.z+stone.location.z+.009) if hit else (x,y,.015)


arcs = [
    ([from_hammer((-2.22,-.54,-.27)), (2.54,-.42,1.88),(2.97,-.30,1.90),
      (3.17,-.43,1.57),(3.36,-.57,1.48),(3.21,-.77,1.05),(3.32,-.86,.68),
      (3.06,-.95,.56),ground(2.81,-1.02)],.91,2),
    ([from_hammer((1.69,-.87,-.40)),(-1.93,-1.10,1.34),(-2.28,-1.17,1.50),
      (-2.28,-1.27,1.20),(-2.69,-1.22,1.11),(-2.77,-1.10,.77),(-3.10,-.90,.57),
      ground(-3.19,-.66)],.84,2),
    ([from_hammer((-.24,.55,-.89)),(.29,.83,2.20),(-.13,1.10,2.49),
      (-.58,1.43,2.56),(-.84,1.59,2.43)],.52,1),
    ([from_hammer((-1.58,-.86,.31)),(1.67,-1.02,.92),(1.84,-1.24,.81),
      (1.69,-1.36,.55),(1.79,-1.41,.29),ground(1.58,-1.45)],.59,1),
]
bolts = []


def bolt(keys, weight, branches):
    points = []
    for a,b in zip(keys,keys[1:]):
        a,b = Vector(a),Vector(b)
        for i in range(6):
            t = i/6
            p = a.lerp(b,t)
            jitter = min((b-a).length*.18,.037)*sin(pi*t)
            p += Vector((rng.uniform(-1,1)*jitter,rng.uniform(-1,1)*jitter,
                         rng.uniform(-1,1)*jitter))
            v = (len(points)+1)/(6*(len(keys)-1)+1)
            points.append((*p,weight*(.57+.43*sin(pi*v)**.44)))
    points.append((*keys[-1],weight*.34))
    bolts.append((points,False))
    for k in range(branches):
        source = points[int((k+1)*len(points)/(branches+1))]
        x,y,z = source[:3]
        f = -1 if k%2 else 1
        bolt([(x,y,z),(x+f*.23,y-.09,z+.12),(x+f*.36,y-.05,z+.10),
              (x+f*.52,y-.15,z+.21)],weight*.47,0)


for points,weight,branches in arcs:
    bolt(points,weight,branches)
tubes('Storm · blue corona',bolts,.018,energy,'Arc | cyan corona',sides=1)
tubes('Storm · white-hot channels',bolts,.006,energy,'Arc | hot filament',sides=1)
view((-.50,0,1.52),12.8,(3.2,-11,4.5))
print(f'Stage 4: {len(rocks.objects)} stone objects and {len(bolts)} discharge paths')
