from math import cos, sin, pi, tau
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector

PROJECT = Path('/home/seb/Projects/mjolnir')


def collection(name):
    group = bpy.data.collections.get(name)
    if group is None:
        group = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(group)
    return group


def finish(obj, group, material=None, parent=None):
    if group not in obj.users_collection:
        group.objects.link(obj)
    for existing in tuple(obj.users_collection):
        if existing != group:
            existing.objects.unlink(obj)
    if material:
        obj.data.materials.append(bpy.data.materials[material])
    obj.parent = parent
    return obj


def normals(mesh):
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()


def mesh_obj(name, vertices, faces, group, material=None, parent=None, recalc=True):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    if recalc:
        normals(mesh)
    return finish(bpy.data.objects.new(name, mesh), group, material, parent)


def bevel(obj, width, segments=2):
    if width:
        mod = obj.modifiers.new('Machined edges', 'BEVEL')
        mod.width = width
        mod.segments = segments
        mod.limit_method = 'ANGLE'
    for face in obj.data.polygons:
        face.use_smooth = True
    mod = obj.modifiers.new('Weighted face normals', 'WEIGHTED_NORMAL')
    mod.keep_sharp = True
    return obj


def box(name, dimensions, center, width, group, material, parent=None, segments=2):
    x, y, z = (d / 2 for d in dimensions)
    vertices = [(i*x+center[0], j*y+center[1], k*z+center[2])
                for i, j, k in [(-1,-1,-1), (1,-1,-1), (1,1,-1), (-1,1,-1),
                                (-1,-1,1), (1,-1,1), (1,1,1), (-1,1,1)]]
    faces = [(0,3,2,1), (4,5,6,7), (0,1,5,4), (1,2,6,5), (2,3,7,6), (3,0,4,7)]
    return bevel(mesh_obj(name, vertices, faces, group, material, parent), width, segments)


def tubes(name, strokes, radius, group, material, parent=None, sides=2):
    curve = bpy.data.curves.new(name, 'CURVE')
    curve.dimensions = '3D'
    curve.bevel_depth = radius
    curve.bevel_resolution = sides
    curve.use_fill_caps = True
    for points, closed in strokes:
        seg = curve.splines.new('POLY')
        seg.points.add(len(points)-1)
        for control, point in zip(seg.points, points):
            control.co = (*point[:3], 1)
            if len(point) == 4:
                control.radius = point[3]
        seg.use_cyclic_u = closed
    return finish(bpy.data.objects.new(name, curve), group, material, parent)


def octagon(x, y, cut):
    return [(-x+cut,-y), (x-cut,-y), (x,-y+cut), (x,y-cut),
            (x-cut,y), (-x+cut,y), (-x,y-cut), (-x,-y+cut)]


def plate(name, outline, surface, depth, width, group, material, parent):
    vertices = [surface(u, v, d) for d in (0, depth) for u, v in outline]
    n = len(outline)
    faces = [tuple(reversed(range(n))), tuple(range(n, 2*n))]
    faces += [(i, (i+1)%n, (i+1)%n+n, i+n) for i in range(n)]
    return bevel(mesh_obj(name, vertices, faces, group, material, parent), width)


def lathe(name, profile, group, material, parent, sides=64):
    vertices = [(radius*cos(tau*i/sides), radius*sin(tau*i/sides), z)
                for z, radius in profile for i in range(sides)]
    faces = [(j*sides+i, j*sides+(i+1)%sides, (j+1)*sides+(i+1)%sides, (j+1)*sides+i)
             for j in range(len(profile)-1) for i in range(sides)]
    faces.extend((tuple(reversed(range(sides))), tuple(range(len(vertices)-sides, len(vertices)))))
    obj = mesh_obj(name, vertices, faces, group, material, parent)
    for face in obj.data.polygons[:-2]:
        face.use_smooth = True
    return obj


def ring(name, z, radius, bead, group, material, parent):
    profile = [(z+bead*sin(tau*i/12), radius+bead*cos(tau*i/12)) for i in range(13)]
    # A seamless, hollow torus follows the shoulder without capping its interior.
    vertices = [(r*cos(tau*j/72), r*sin(tau*j/72), h)
                for h, r in profile[:-1] for j in range(72)]
    faces = [(i*72+j, i*72+(j+1)%72, ((i+1)%12)*72+(j+1)%72, ((i+1)%12)*72+j)
             for i in range(12) for j in range(72)]
    obj = mesh_obj(name, vertices, faces, group, material, parent)
    for face in obj.data.polygons:
        face.use_smooth = True
    return obj


def view(target, distance, direction=(3, -9, 3.2)):
    rotation = Vector(direction).to_track_quat('Z', 'Y')
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            if area.type == 'VIEW_3D':
                space = area.spaces.active
                space.overlay.show_overlays = False
                space.shading.type = 'SOLID'
                space.shading.color_type = 'MATERIAL'
                space.shading.show_cavity = True
                space.shading.cavity_type = 'BOTH'
                region = space.region_3d
                region.view_perspective = 'PERSP'
                region.view_rotation = rotation
                region.view_location = target
                region.view_distance = distance
                area.tag_redraw()
