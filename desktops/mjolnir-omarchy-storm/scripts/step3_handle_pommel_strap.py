import runpy

globals().update(runpy.run_path('/home/seb/Projects/mjolnir/mjolnir_geometry.py',
                               run_name='mjolnir_geometry'))
root = bpy.data.objects['Mjolnir_Root']
group = collection('03 · Haft, pommel and wrist strap')
steel = 'Uru | forged steel'
silver = 'Silver | burnished inlay'
leather = 'Leather | raised grain'
backing = 'Leather | dark backing'
thread = 'Thread | flax'

lathe('Socket · bell and stepped collar',
      [(-.718,.53),(-.787,.53),(-.822,.48),(-.858,.48),(-.906,.416),
       (-.982,.357),(-1.035,.328),(-1.145,.322),(-1.183,.344),
       (-1.229,.344),(-1.253,.298)], group,steel,root)
for z,r,b in ((-.792,.499,.024),(-.881,.447,.016),(-1.06,.322,.016),
              (-1.208,.338,.020),(-1.248,.303,.012)):
    ring('Socket · silver bead', z,r,b,group,silver,root)
socket_etch = []
for k in range(16):
    t = tau*k/16
    socket_etch.append(([(r*cos(a),r*sin(a),h) for a,r,h in (
        (t-.044,.326,-1.126),(t,.334,-1.076),(t+.044,.326,-1.126),
        (t,.326,-1.162))],True))
tubes('Socket · punched diamonds',socket_etch,.009,group,silver,root)

lathe('Haft · tapered leather core', [(-1.205,.272),(-1.42,.258),(-2.39,.222),
      (-3.03,.227),(-3.53,.252),(-3.62,.259)], group,backing,root)


def grip_radius(z):
    return .225 + .026*((z+2.60)/1.26)**2


turns = 9.3
steps = 468
pitch = .225
width_segments = 8
grip_vertices = []
for i in range(steps+1):
    f = i/steps
    theta = tau*turns*f
    z = -1.32 - turns*pitch*f
    for j in range(width_segments+1):
        across = j/width_segments
        r = grip_radius(z) + .008 + .043*sin(pi*across)**.7
        grip_vertices.append((r*cos(theta),r*sin(theta), z + .099*(2*across-1)))
row = width_segments+1
grip_faces = [(i*row+j,(i+1)*row+j,(i+1)*row+j+1,i*row+j+1)
              for i in range(steps) for j in range(width_segments)]
grip = mesh_obj('Haft · continuous overlapping spiral wrap',grip_vertices,grip_faces,
                group,leather,root,recalc=False)
for face in grip.data.polygons:
    face.use_smooth = True
solid = grip.modifiers.new('Leather strip backing', 'SOLIDIFY')
solid.thickness = .024
solid.offset = 1
# The rolled edge and sparse stitches remain visible even at the hero camera scale.
binding = []
for offset in (-.080,.078):
    pts = []
    for i in range(steps+1):
        t = i/steps
        theta = tau*turns*t
        z = -1.32-turns*pitch*t
        r = grip_radius(z)+.037
        pts.append((r*cos(theta),r*sin(theta),z+offset))
    binding.append((pts,False))
tubes('Haft · rolled leather edges',binding,.008,group,backing,root,sides=1)

stitches = []
for i in range(3,steps-3,3):
    f = i/steps
    theta = tau*turns*f
    z = -1.32-turns*pitch*f
    r = grip_radius(z)+.043
    stitches.append(([(r*cos(theta-.027),r*sin(theta-.027),z+.069),
                      ((r+.002)*cos(theta),(r+.002)*sin(theta),z+.064),
                      (r*cos(theta+.032),r*sin(theta+.032),z+.058)],False))
tubes('Haft · saddle stitches',stitches,.0045,group,thread,root,sides=1)

lathe('Pommel · flared forged cap', [(-3.445,.266),(-3.485,.282),(-3.525,.296),
      (-3.556,.296),(-3.604,.274),(-3.676,.299),(-3.713,.332),
      (-3.766,.331),(-3.814,.258),(-3.844,.149)], group,steel,root)
for z,r,b in ((-3.489,.278,.019),(-3.574,.284,.013),(-3.740,.330,.021),
              (-3.802,.279,.014)):
    ring('Pommel · silver ferrule',z,r,b,group,silver,root)
lathe('Pommel · eyelet boss',[(-3.784,.173),(-3.842,.143),(-3.878,.102)],group,steel,root)
tubes('Pommel · forged eyelet', [([
    (.105*cos(i*tau/56),-.025,-3.942+.119*sin(i*tau/56)) for i in range(56)
],True)],.026,group,silver,root)


def closed_spline(points, subdivisions=12):
    control = [Vector(p) for p in points]
    result = []
    n = len(control)
    for i in range(n):
        a,b,c,d = (control[j%n] for j in (i-1,i,i+1,i+2))
        for j in range(subdivisions):
            t = j/subdivisions
            result.append(.5*((2*b)+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+
                              (-a+3*b-3*c+d)*t*t*t))
    return result


strap_points = closed_spline([
    (.051,-.026,-3.988),(.20,-.11,-4.034),(.48,-.17,-3.944),
    (.78,-.20,-3.69),(1.00,-.25,-3.31),(1.12,-.29,-2.91),
    (1.025,-.31,-2.69),(.85,-.37,-2.74),(.69,-.39,-3.04),
    (.59,-.34,-3.38),(.39,-.28,-3.71),(.19,-.17,-3.94),
])
strap_vertices = []
strap_seams = [[],[]]
strands = [[],[],[]]
for i, point in enumerate(strap_points):
    tangent = (strap_points[(i+1)%len(strap_points)]-strap_points[i-1]).normalized()
    side = Vector((-tangent.z,0,tangent.x)).normalized()
    front = side.cross(tangent).normalized()
    half_width = .067 - .017*cos(tau*i/len(strap_points))
    for thickness in (-.019,.019):
        for offset in (-half_width,half_width):
            strap_vertices.append(tuple(point + offset*side + thickness*front))
    for s, points in enumerate(strap_seams):
        points.append(tuple(point + (2*s-1)*.84*half_width*side + .025*front))
    for s, points in enumerate(strands):
        t = tau*(12*i/len(strap_points)+s/3)
        points.append(tuple(point + .57*half_width*sin(t)*side +
                            (.024+.006*cos(t))*front))
strap_faces = [(i*4+k,i*4+j,((i+1)%len(strap_points))*4+j,((i+1)%len(strap_points))*4+k)
               for i in range(len(strap_points)) for k,j in ((0,1),(1,3),(3,2),(2,0))]
strap = mesh_obj('Wrist strap · shaped leather loop',strap_vertices,strap_faces,group,backing,root)
bevel(strap,.011,3)
tubes('Wrist strap · stitched edges',[(pts,True) for pts in strap_seams],
      .006,group,thread,root,sides=1)
tubes('Wrist strap · three interwoven leather cords',[(pts,True) for pts in strands],
      .012,group,leather,root,sides=2)

view((0,0,-1.63),9.2,(3.4,-9,2.4))
print(f'Stage 3: {len(group.objects)} objects, spiral-wrapped haft and braided loop installed')
