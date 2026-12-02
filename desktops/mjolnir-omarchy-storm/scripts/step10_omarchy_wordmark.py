"""Extrude the official Omarchy SVG glyphs into the distant storm layer."""
import re
import xml.etree.ElementTree as ET

import bpy
from mathutils import Vector

SOURCE = 'https://github.com/basecamp/omarchy/blob/master/logo.svg'
SVG = '<svg fill="none" height="285" viewBox="0 0 1215 285" width="1215" xmlns="http://www.w3.org/2000/svg"><g fill="#000"><path clip-rule="evenodd" d="m720 120h-15v15h-14.998v14.999l-60.002.001v15.002l90-.002v.002h.002l-.002 89.998h-15v15h-13v15h-17v-89.998h-45v90l-45-.002v-89.998h-14.998v-30h14.998v-15.002h-14.998v-30.001h14.998v-75h15v-14.997h15v-15.002h105.002zm-90-.001h45v-74.997h-45z" fill-rule="evenodd"/><path clip-rule="evenodd" d="m105 30.002h15v14.997h15v180.001h-15v15h-15v15.002h-75v-15.002h-15v-15h-15v-180.001h15v-14.997h15v-15.002h75zm-60 194.998h45v-179.998h-45z" fill-rule="evenodd"/><path d="m300 15h60v15h15v14.999h15v180.001h-15v15h-15v15h-15l-.004-209.998h-44.994v-.002h-.002v210.002h-45v-210h-44.998v179.997h-.002v30.003h-15v-15.002h-15v-15h-14.998v-180.001h14.998v-14.999h15v-15h60v-15h45z"/><path clip-rule="evenodd" d="m555 225h-15v15h-15v15h-15v-105.001l-44.998.001v105.002h-45.002v-105.002h-15v-30.001h15v-75h15.002v-14.997h15v-15.002h105zm-89.998-105.001h44.998v-74.997h-44.998z" fill-rule="evenodd"/><path d="m885 75h-15v15h-15v15h-15v-59.998h-45v179.998h45v-59.998h15v14.997h15v15.001h15v30h-15v15h-15v15.002l-105-.002v-210.001h14.998v-14.997h15.002v-15.002h105z"/><path d="m960 119.999h45v-104.999h15v15h15v14.999h15v75.001h15v15h-15v90h-15v15h-15v15h-15v-105h-45v105.002l-45-.002v-105h-30v-15h15v-15.001h15v-75h15v-14.997h15v-15.002h15z"/><path d="m1125 119.999h45v-104.999h15v15h15v15h15v180h-15v15h-15v15.002l-75-.002v-15h-15v-15h-15v-45.001h15v-14.997-.002h30v60h45v-75h-90v-105.001h15v-14.997h15v-15.002h15z"/></g></svg>\n'


def svg_contours(path):
    """Read the relative line commands used by the source asset."""
    tokens = iter(re.findall(r'[mhvlz]|[-+]?(?:\d*\.\d+|\d+)', path))
    x, y = 0.0, 0.0
    points = []
    cmd = None
    for token in tokens:
        if token.isalpha():
            cmd = token
            if cmd == 'z':
                if points[-1] == points[0]:
                    points.pop()
                yield points
                x, y = points[0]
                points = []
                continue
            token = next(tokens)
        value = float(token)
        if cmd in ('m','l'):
            x += value
            y += float(next(tokens))
            if cmd == 'm':
                cmd = 'l'
        elif cmd == 'h':
            x += value
        elif cmd == 'v':
            y += value
        else:
            raise ValueError(f'Unsupported SVG command {cmd!r}')
        # The source contains subpixel line fragments from vector export.
        point = (round(x),round(y))
        if not points or point != points[-1]:
            points.append(point)


def area(contour):
    return sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(contour,contour[1:]+contour[:1]))


def material(camera):
    name = 'Omarchy · blackened stone in indirect storm light'
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.diffuse_color = (.033,.026,.043,1)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    link = mat.node_tree.links.new
    nodes.clear()
    shader = nodes.new('ShaderNodeBsdfPrincipled')
    shader.inputs['Base Color'].default_value = (.016,.012,.021,1)
    shader.inputs['Roughness'].default_value = .82
    shader.inputs['Specular IOR Level'].default_value = .13
    shader.inputs['Emission Color'].default_value = (.30,.24,.41,1)
    geom = nodes.new('ShaderNodeNewGeometry')
    coords = nodes.new('ShaderNodeTexNoise')
    coords.inputs['Scale'].default_value = .74
    coords.inputs['Detail'].default_value = 3.2
    link(geom.outputs['Position'],coords.inputs['Vector'])
    grade = nodes.new('ShaderNodeMapRange')
    grade.label = 'Faint tone across the cut faces'
    grade.inputs['To Min'].default_value = .018
    grade.inputs['To Max'].default_value = .055
    link(coords.outputs['Fac'],grade.inputs[0])
    direction = nodes.new('ShaderNodeVectorMath')
    direction.operation = 'DOT_PRODUCT'
    direction.inputs[1].default_value = camera.matrix_world.to_quaternion() @ Vector((-.55,.74,.34)).normalized()
    link(geom.outputs['Normal'],direction.inputs[0])
    grazing = nodes.new('ShaderNodeMapRange')
    grazing.label = 'Soft light on the upper bevel'
    grazing.inputs['From Min'].default_value = .38
    grazing.inputs['From Max'].default_value = 1.0
    grazing.inputs['To Min'].default_value = 0.0
    grazing.inputs['To Max'].default_value = .028
    link(direction.outputs['Value'],grazing.inputs[0])
    luminance = nodes.new('ShaderNodeMath')
    luminance.operation = 'ADD'
    link(grade.outputs[0],luminance.inputs[0])
    link(grazing.outputs[0],luminance.inputs[1])
    link(luminance.outputs[0],shader.inputs['Emission Strength'])
    bump = nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = .17
    bump.inputs['Distance'].default_value = .038
    grain = nodes.new('ShaderNodeTexNoise')
    grain.inputs['Scale'].default_value = 17
    link(geom.outputs['Position'],grain.inputs['Vector'])
    link(grain.outputs['Fac'],bump.inputs['Height'])
    link(bump.outputs['Normal'],shader.inputs['Normal'])
    output = nodes.new('ShaderNodeOutputMaterial')
    link(shader.outputs[0],output.inputs['Surface'])
    return mat


def place_wordmark():
    scene = bpy.context.scene
    camera = scene.camera
    root = ET.fromstring(SVG)
    paths = [list(svg_contours(p.attrib['d'])) for p in root.iter() if p.tag.endswith('}path')]
    paths.sort(key=lambda parts:min(x for x,y in parts[0]))
    assert len(paths) == len('OMARCHY')
    width,height = 1215,285
    depth, bevel = .46,.047
    distance = 34.8
    frame = camera.data.view_frame(scene=scene)
    near = -frame[0].z
    width_unit = (max(v.x for v in frame)-min(v.x for v in frame))/near
    height_unit = (max(v.y for v in frame)-min(v.y for v in frame))/near
    x_mid = sum(v.x for v in frame)/(4*near)*distance
    y_mid = sum(v.y for v in frame)/(4*near)*distance
    y_mid += (.766-.5)*height_unit*(distance-depth)
    world_per_svg_unit = .996 * width_unit * (distance-depth-bevel) / width
    world = camera.matrix_world
    origin = world @ Vector((x_mid,y_mid,-distance))
    mat = material(camera)

    group_name = '10 · Omarchy wordmark behind the storm'
    group = bpy.data.collections.get(group_name)
    if group:
        for obj in list(group.objects):
            data = obj.data
            bpy.data.objects.remove(obj,do_unlink=True)
            if data.users==0:
                bpy.data.curves.remove(data)
    else:
        group = bpy.data.collections.new(group_name)
        scene.collection.children.link(group)
    for letter, parts in zip('OMARCHY',paths):
        curve = bpy.data.curves.new(f'Omarchy logo · {letter}', 'CURVE')
        curve.dimensions = '2D'
        curve.fill_mode = 'BOTH'
        curve.extrude = depth
        curve.bevel_depth = bevel
        curve.bevel_resolution = 2
        curve.resolution_u = 1
        curve.materials.append(mat)
        for i,contour in enumerate(parts):
            if (area(contour)>0) != (i==0):
                contour.reverse()
            spline = curve.splines.new('POLY')
            spline.points.add(len(contour)-1)
            for point,(x,y) in zip(spline.points,contour):
                point.co = ((x-width/2)*world_per_svg_unit,
                            (height/2-y)*world_per_svg_unit,0,1)
            spline.use_cyclic_u = True
        obj = bpy.data.objects.new(curve.name,curve)
        group.objects.link(obj)
        obj.location = origin
        obj.rotation_euler = world.to_euler()
        obj['Vector source'] = SOURCE
    print('Placed seven extruded glyphs from the official Omarchy SVG behind the vapor')


place_wordmark()
