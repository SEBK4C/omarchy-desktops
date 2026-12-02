import runpy

globals().update(runpy.run_path('/home/seb/Projects/mjolnir/mjolnir_geometry.py',
                               run_name='mjolnir_geometry'))
root = bpy.data.objects['Mjolnir_Root']
group = collection('02 · Engraving and silverwork')
silver = 'Silver | burnished inlay'
iron = 'Iron | recessed panels'
steel = 'Uru | forged steel'


def outline_stroke(outline, surface, height):
    return ([surface(u, v, height) for u, v in outline], True)


def engraving(surface, u, v, scale, angle=0, height=.056):
    points = []
    for i in range(168):
        t = i*tau/168 + pi/2
        radius = (1 + .38*cos(3*t)) * scale
        points.append(surface(u + radius*cos(2*t+angle),
                              v + radius*sin(2*t+angle), height+.014*sin(3*t)))
    return points, True


# Rune strokes follow forms from Elder Futhark and form two ornamental registers.
runes = [
    [[(0,-1),(0,1)], [(0,.75),(.68,.35),(0,0)]],
    [[(-.52,1),(-.52,-1)], [(-.52,.98),(.52,.98),(.52,-1)]],
    [[(0,-1),(0,1)], [(0,.8),(.65,.48),(0,.17)], [(0,.17),(.65,-.19)]],
    [[(0,-1),(0,1)], [(0,.55),(-.65,.91)], [(0,.55),(.65,.91)]],
    [[(-.65,-1),(.62,0),(-.65,1)], [(0,-.52),(-.65,0),(0,.52)]],
    [[(0,1),(0,-1)], [(0,-.52),(.63,-.12)], [(0,-.52),(-.63,-.12)]],
    [[(-.61,.85),(.57,-.85)], [(-.61,-.85),(.57,.85)]],
    [[(-.54,-1),(-.54,1)], [(-.54,.95),(.58,.58),(-.54,.28),(.58,-.06),(-.54,-.38)]],
]

for sign, face in ((-1, 'Front'), (1, 'Rear')):
    def side(u, v, depth):
        return u, sign*(.873+depth), v

    plate(face+' · flush frame', octagon(1.927,.518,.145), side, .044,.018,group,steel,root)
    plate(face+' · recessed field', octagon(1.80,.398,.12), side, .051,.012,group,iron,root)
    tubes(face+' · silver outer bead', [outline_stroke(octagon(1.862,.449,.126),side,.050)],
          .017,group,silver,root)
    tubes(face+' · inner keyline', [outline_stroke(octagon(1.763,.365,.096),side,.055)],
          .010,group,silver,root)

    plate(face+' · central escutcheon',
          [(.42*cos(i*tau/48),.296*sin(i*tau/48)) for i in range(48)],
          side,.070,.012,group,steel,root)
    motif = [engraving(side,0,0,.209,pi/2,.095)]
    motif.append(([
        side(.392*cos(tau*i/96), .268*sin(tau*i/96), .079) for i in range(96)
    ],True))
    for j,u in enumerate((-1.47,-1.23,-.99,-.75,.75,.99,1.23,1.47)):
        for path in runes[j]:
            motif.append(([side(u+x*.095, z*.145, .063) for x,z in path], False))
    for u in (-1.659,-.537,.537,1.659):
        motif.append(([side(u, .124, .067),side(u+.054, 0, .067),
                       side(u,-.124,.067),side(u-.054,0,.067)],True))
    tubes(face+' · medallion and runes',motif,.016,group,silver,root)

    for zsign, edge_name in ((-1,'lower'),(1,'upper')):
        def chamfer(u, v, depth):
            return u, sign*(.770+.707*(v+depth)), zsign*(.650+.707*(depth-v))

        name = f'{face} {edge_name} chamfer'
        plate(name+' · channel',octagon(1.86,.119,.05),chamfer,.019,.009,group,iron,root)
        braid = [outline_stroke(octagon(1.827,.096,.041),chamfer,.022)]
        for parity in (-1,1):
            braid.append(([
                chamfer(-1.75+3.5*i/252, parity*.054*sin(tau*14*i/252),
                        .031+parity*.009*cos(tau*14*i/252))
                for i in range(253)
            ],False))
        tubes(name+' · braided wire',braid,.0115,group,silver,root)

for sign, label in ((-1,'Left'),(1,'Right')):
    def end(u, v, depth):
        return sign*(2.178+depth), u, v

    plate(label+' · striking end',octagon(.64,.515,.105),end,.086,.038,group,steel,root)
    plate(label+' · sunk die',octagon(.535,.399,.087),end,.092,.012,group,iron,root)
    strokes = [outline_stroke(octagon(.567,.431,.091),end,.087),
               outline_stroke(octagon(.478,.354,.080),end,.101),
               engraving(end,0,0,.242,pi/2,.111)]
    for corner in (-1,1):
        for height in (-1,1):
            u,v = corner*.378, height*.273
            strokes.append(([end(u+.026*cos(i*tau/12),v+.026*sin(i*tau/12),.109)
                             for i in range(12)], True))
    tubes(label+' · struck knot and borders',strokes,.016,group,silver,root)

view((0,0,0),8.4,(4.5,-9,3.8))
print(f'Stage 2: {len(group.objects)} panel, knot, rune, and braid objects')
