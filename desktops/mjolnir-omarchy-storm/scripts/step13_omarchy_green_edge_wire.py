"""Fit fine EL wire to the front bevels of the extruded OMARCHY wordmark."""
from math import ceil, floor

import bpy
import numpy as np
from mathutils import Vector

WORDMARK = '10 · Omarchy wordmark behind the storm'
COLLECTION = '13 · Dark green OMARCHY edge wire'
WIRE_MATERIAL = 'OMARCHY · pine-green electroluminescent wire'
SPILL_IMAGE = 'OMARCHY · green light falloff along the stone bevels'


def contour_points(spline, inset=.050, corner=.023):
    """Offset toward the stone on both outer profiles and counters."""
    outline = [Vector(point.co[:2]) for point in spline.points]
    # The current curves are clockwise outside and counterclockwise in
    # their counters. In each case the inside of the stone is on the right.
    offset_outline = []
    for i, current in enumerate(outline):
        previous = outline[i-1]
        following = outline[(i+1) % len(outline)]
        incoming = (current-previous).normalized()
        outgoing = (following-current).normalized()
        right_in = Vector((incoming.y, -incoming.x))
        right_out = Vector((outgoing.y, -outgoing.x))
        bisector = (right_in+right_out) / max(.45, 1+right_in.dot(right_out))
        offset_outline.append(current+inset*bisector)

    # Round the small bends in the wire while preserving the original glyph.
    softened = []
    for i, current in enumerate(offset_outline):
        previous = offset_outline[i-1] - current
        following = offset_outline[(i+1) % len(offset_outline)] - current
        start = current + previous.normalized()*min(corner, .22*previous.length)
        stop = current + following.normalized()*min(corner, .22*following.length)
        for t in (0, .25, .50, .75, 1):
            softened.append(start.lerp(current, t).lerp(current.lerp(stop, t), t))
    return softened


def wire_material():
    material = bpy.data.materials.get(WIRE_MATERIAL) or bpy.data.materials.new(WIRE_MATERIAL)
    material.diffuse_color = (.012, .23, .037, 1)
    material.use_nodes = True
    tree = material.node_tree
    tree.nodes.clear()
    link = tree.links.new
    coordinates = tree.nodes.new('ShaderNodeTexCoord')
    coordinates.location = (-640, 140)
    noise = tree.nodes.new('ShaderNodeTexNoise')
    noise.label = 'Small changes in wire intensity'
    noise.location = (-430, 140)
    noise.inputs['Scale'].default_value = 1.55
    noise.inputs['Detail'].default_value = 1.3
    link(coordinates.outputs['Object'], noise.inputs['Vector'])

    variation = tree.nodes.new('ShaderNodeMapRange')
    variation.location = (-200, 140)
    variation.inputs['From Min'].default_value = .22
    variation.inputs['From Max'].default_value = .78
    variation.inputs['To Min'].default_value = .59
    variation.inputs['To Max'].default_value = 1.02
    link(noise.outputs['Fac'], variation.inputs['Value'])
    wire = tree.nodes.new('ShaderNodeEmission')
    wire.location = (30, 140)
    wire.inputs['Color'].default_value = (.008, .35, .044, 1)
    link(variation.outputs['Result'], wire.inputs['Strength'])
    output = tree.nodes.new('ShaderNodeOutputMaterial')
    output.location = (260, 140)
    link(wire.outputs[0], output.inputs['Surface'])
    return material


def add_wire(glyph, contours, collection, material):
    name = f"Green EL wire · {glyph.name.rsplit(' · ', 1)[-1]}"
    curve = bpy.data.curves.new(name, 'CURVE')
    curve.dimensions = '3D'
    curve.resolution_u = 1
    curve.bevel_depth = .010
    curve.bevel_resolution = 2
    curve.materials.append(material)
    front = glyph.data.extrude + glyph.data.bevel_depth + .0018
    for contour in contours:
        spline = curve.splines.new('POLY')
        spline.points.add(len(contour)-1)
        for point, xy in zip(spline.points, contour):
            point.co = (*xy, front, 1)
        spline.use_cyclic_u = True
    obj = bpy.data.objects.new(name, curve)
    collection.objects.link(obj)
    obj.parent = glyph
    return obj


def bake_light_falloff(contours):
    """Rasterize distances from the wire for the stone's narrow light spill."""
    width, height = 2048, 512
    lower_x, upper_x = -10.4, 10.4
    lower_y, upper_y = -2.7, 2.7
    dx = (upper_x-lower_x)/width
    dy = (upper_y-lower_y)/height
    xs = lower_x+(np.arange(width, dtype=np.float32)+.5)*dx
    ys = lower_y+(np.arange(height, dtype=np.float32)+.5)*dy
    radius = .32
    distance2 = np.full((height, width), radius**2, dtype=np.float32)
    for outline in contours:
        for start, end in zip(outline, outline[1:] + outline[:1]):
            x0, y0 = start
            x1, y1 = end
            lo_x = max(0, floor((min(x0, x1)-radius-lower_x)/dx))
            hi_x = min(width, ceil((max(x0, x1)+radius-lower_x)/dx))
            lo_y = max(0, floor((min(y0, y1)-radius-lower_y)/dy))
            hi_y = min(height, ceil((max(y0, y1)+radius-lower_y)/dy))
            vx, vy = x1-x0, y1-y0
            length2 = vx*vx+vy*vy
            if length2 < 1e-10:
                continue
            x = xs[None, lo_x:hi_x]-x0
            y = ys[lo_y:hi_y, None]-y0
            t = np.clip((x*vx+y*vy)/length2, 0, 1)
            local = (x-t*vx)**2 + (y-t*vy)**2
            window = distance2[lo_y:hi_y, lo_x:hi_x]
            np.minimum(window, local, out=window)

    spill = .70*np.exp(-distance2/.054**2) + .30*np.exp(-distance2/.102**2)
    spill[distance2 >= .31**2] = 0
    pixels = np.ones((height, width, 4), dtype=np.float32)
    pixels[:, :, :3] = spill[:, :, None]
    image = bpy.data.images.new(SPILL_IMAGE, width, height, alpha=False, float_buffer=False)
    image.colorspace_settings.name = 'Non-Color'
    image.pixels.foreach_set(pixels.ravel())
    image.update()
    image.pack()
    return image, (1/(upper_x-lower_x), 1/(upper_y-lower_y), 0)


def light_the_stone(material, image, mapping):
    tree = material.node_tree
    link = tree.links.new

    def node(kind, label, location):
        item = tree.nodes.get(label) or tree.nodes.new(kind)
        item.name = item.label = label
        item.location = location
        return item

    source = node('ShaderNodeTexCoord', 'Coordinates on the stone bevel', (-820, -420))
    uv = node('ShaderNodeVectorMath', 'Scene-wide alignment of the light spill', (-590, -420))
    uv.operation = 'MULTIPLY_ADD'
    uv.inputs[1].default_value = mapping
    uv.inputs[2].default_value = (.5, .5, 0)
    link(source.outputs['Object'], uv.inputs[0])
    texture = node('ShaderNodeTexImage', 'Falloff from the green EL wire', (-345, -420))
    old_image = texture.image
    texture.image = image
    texture.extension = 'CLIP'
    link(uv.outputs['Vector'], texture.inputs['Vector'])
    if old_image and old_image.users == 0:
        bpy.data.images.remove(old_image)
        image.name = SPILL_IMAGE

    axes = node('ShaderNodeSeparateXYZ', 'Front depth of the original stone', (-585, -710))
    link(source.outputs['Object'], axes.inputs['Vector'])
    front = node('ShaderNodeMapRange', 'Fade the green spill across the bevel', (-345, -730))
    front.interpolation_type = 'SMOOTHERSTEP'
    front.inputs['From Min'].default_value = .465
    front.inputs['From Max'].default_value = .507
    link(axes.outputs['Z'], front.inputs['Value'])

    intensity = node('ShaderNodeMath', 'Localized reflected green', (-75, -485))
    intensity.operation = 'MULTIPLY'
    link(texture.outputs['Color'], intensity.inputs[0])
    link(front.outputs['Result'], intensity.inputs[1])
    spill = node('ShaderNodeEmission', 'Faint green bounce on the dark stone', (145, -480))
    spill.inputs['Color'].default_value = (.004, .064, .010, 1)
    link(intensity.outputs[0], spill.inputs['Strength'])

    output = next(n for n in tree.nodes if n.type == 'OUTPUT_MATERIAL')
    rock = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED')
    combined = node('ShaderNodeAddShader', 'Original stone with local green spill', (400, -160))
    link(rock.outputs['BSDF'], combined.inputs[0])
    link(spill.outputs[0], combined.inputs[1])
    link(combined.outputs[0], output.inputs['Surface'])
    output.location = (650, 90)


def fit_edge_wire():
    scene = bpy.context.scene
    wordmark = bpy.data.collections[WORDMARK]
    glyphs = list(wordmark.objects)
    assert len(glyphs) == 7
    collection = bpy.data.collections.get(COLLECTION)
    if collection is None:
        collection = bpy.data.collections.new(COLLECTION)
        scene.collection.children.link(collection)
    for obj in list(collection.objects):
        curve = obj.data
        bpy.data.objects.remove(obj, do_unlink=True)
        if curve.users == 0:
            bpy.data.curves.remove(curve)

    material = wire_material()
    all_paths = []
    for glyph in glyphs:
        paths = [contour_points(spline) for spline in glyph.data.splines]
        add_wire(glyph, paths, collection, material)
        all_paths.extend(paths)
    image, mapping = bake_light_falloff(all_paths)
    light_the_stone(glyphs[0].data.materials[0], image, mapping)
    print(f'Fitted {len(all_paths)} wire contours across {len(glyphs)} letters. Packed the green light falloff.')


fit_edge_wire()
