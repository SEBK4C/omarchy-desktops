"""Add the deep storm layer to the live Mjölnir scene."""
import random
from math import hypot

import bpy
from mathutils import Vector

PROJECT = '/home/seb/Projects/mjolnir'
COLLECTION_NAME = '11 · Deep storm mist and rear discharge'


def storm_collection(scene):
    group = bpy.data.collections.get(COLLECTION_NAME)
    if group is None:
        group = bpy.data.collections.new(COLLECTION_NAME)
        scene.collection.children.link(group)
    for obj in list(group.objects):
        data = obj.data
        materials = list(data.materials) if obj.type in {'MESH', 'CURVE'} else []
        stores = {'MESH': bpy.data.meshes, 'CURVE': bpy.data.curves, 'LIGHT': bpy.data.lights}
        store = stores[obj.type]
        bpy.data.objects.remove(obj, do_unlink=True)
        if data.users == 0:
            store.remove(data)
        for material in materials:
            if material.users == 0:
                bpy.data.materials.remove(material)
    return group


def mist_material():
    material = bpy.data.materials.new('Deep storm mist · layered smoke ribbons')
    material.use_nodes = True
    nodes = material.node_tree.nodes
    link = material.node_tree.links.new
    nodes.clear()

    def node(kind, name, x, y):
        result = nodes.new(kind)
        result.label = name
        result.location = x, y
        return result

    def feed(socket, value):
        if isinstance(value, bpy.types.NodeSocket):
            link(value, socket)
        else:
            socket.default_value = value

    def op(operation, a, b, name, x, y):
        math = node('ShaderNodeMath', name, x, y)
        math.operation = operation
        feed(math.inputs[0], a)
        feed(math.inputs[1], b)
        return math.outputs[0]

    def remap(value, source, target, name, x, y, interpolation='SMOOTHERSTEP'):
        mapping = node('ShaderNodeMapRange', name, x, y)
        mapping.interpolation_type = interpolation
        feed(mapping.inputs['Value'], value)
        for socket, setting in zip(('From Min', 'From Max', 'To Min', 'To Max'), (*source, *target)):
            mapping.inputs[socket].default_value = setting
        return mapping.outputs['Result']

    def vector_op(operation, a, b, name, x, y):
        math = node('ShaderNodeVectorMath', name, x, y)
        math.operation = operation
        feed(math.inputs[0], a)
        feed(math.inputs[1], b)
        return math.outputs['Vector']

    tex = node('ShaderNodeTexCoord', 'Coordinates within the storm box', -1280, 420)
    xyz = node('ShaderNodeSeparateXYZ', 'Camera-right, height, and camera depth', -1050, 540)
    link(tex.outputs['Generated'], xyz.inputs[0])
    x_axis, height, depth = xyz.outputs

    # Generated Z increases toward the camera. All six faces reach zero density.
    rear = remap(depth, (0.02, .25), (0, 1), 'Rear boundary into the clouds', -845, 740)
    front = remap(depth, (.33, 1.0), (1, 0), 'Thin veil over the hammer, then clear air', -845, 480)
    depth_profile = op('MULTIPLY', rear, front, 'Rear-weighted density', -565, 720)

    floor = remap(height, (.04, .40), (0, 1), 'Lift away from the floor', -845, 190)
    ceiling = remap(height, (.77, .98), (1, 0), 'Dissolve into the upper sky', -845, -70)
    height_profile = op('MULTIPLY', floor, ceiling, 'Height falloff', -565, 380)
    left = remap(x_axis, (.02, .15), (0, 1), 'Dissolve at left boundary', -845, -350)
    right = remap(x_axis, (.85, .98), (1, 0), 'Dissolve at right boundary', -845, -620)
    sides = op('MULTIPLY', left, right, 'Side falloff', -565, 110)

    center = vector_op('SUBTRACT', tex.outputs['Generated'], (.51, .58, 0), 'Center of the broad storm bank', -1050, -900)
    ellipse = vector_op('MULTIPLY', center, (1.45, 1.9, 0), 'Elliptical cross-section', -825, -900)
    radius = node('ShaderNodeVectorMath', 'Distance from the storm center', -610, -760)
    radius.operation = 'LENGTH'
    link(ellipse, radius.inputs[0])
    radial = remap(radius.outputs['Value'], (.25, 1.0), (1, .32), 'Gradual radial thinning', -380, -620)

    box = op('MULTIPLY', height_profile, sides, 'Graded width and height', -345, 350)
    envelope = op('MULTIPLY', box, depth_profile, 'Graded storm box', -120, 600)
    envelope = op('MULTIPLY', envelope, radial, 'Soft atmospheric envelope', 100, 550)

    def noise(stretch, scale, detail, name, y):
        basis = vector_op('MULTIPLY', tex.outputs['Generated'], stretch, 'Stretch along the wind', -1280, y)
        texture = node('ShaderNodeTexNoise', name, -1050, y)
        link(basis, texture.inputs['Vector'])
        texture.inputs['Scale'].default_value = scale
        texture.inputs['Detail'].default_value = detail
        texture.inputs['Roughness'].default_value = .59
        texture.inputs['Distortion'].default_value = .34
        return texture.outputs['Fac']

    billows = noise((.69, 1.25, 1.03), 6.2, 2.5, 'Broad cloud ribbons', -1230)
    wisps = noise((.58, 1.51, 1.08), 17.0, 2.1, 'Fine wavering seams', -1590)
    banks = remap(billows, (.27, .73), (.10, 1.0), 'Clouds separated by clear pockets', -810, -1230)
    wispy = remap(wisps, (.23, .79), (.28, 1.0), 'Thin vapor within the banks', -810, -1590)
    ribbons = op('MULTIPLY', banks, wispy, 'Break up the silhouette of each bank', -530, -1300)
    density = op('MULTIPLY', envelope, ribbons, 'Shape the mist inside the envelope', 320, 420)
    density = op('MULTIPLY', density, .104, 'Low atmospheric density', 540, 420)

    volume = node('ShaderNodeVolumePrincipled', 'Forward-scattering mist', 760, 420)
    volume.inputs['Color'].default_value = (.78, .77, .84, 1)
    volume.inputs['Anisotropy'].default_value = .62
    link(density, volume.inputs['Density'])
    output = node('ShaderNodeOutputMaterial', 'Participating medium', 1060, 420)
    link(volume.outputs[0], output.inputs['Volume'])
    return material


def add_mist(group, camera):
    # These are camera-space bounds. The fog starts well ahead of the crater,
    # extends past the rear discharge, and encloses the render frustum.
    x0, x1 = -18.0, 21.0
    y0, y1 = -10.0, 12.5
    z0, z1 = -50.0, -9.5
    mesh = bpy.data.meshes.new('Deep storm mist bounds')
    vertices = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    faces = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4),
             (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new('Atmosphere · diffuse storm mist', mesh)
    obj.matrix_world = camera.matrix_world
    obj.display_type = 'WIRE'
    group.objects.link(obj)
    mesh.materials.append(mist_material())
    return obj


def emission(name, color, strength, opacity=1.0):
    material = bpy.data.materials.new(name)
    material.diffuse_color = (*color, 1)
    material.use_nodes = True
    nodes = material.node_tree.nodes
    nodes.clear()
    light = nodes.new('ShaderNodeEmission')
    light.inputs['Color'].default_value = (*color, 1)
    light.inputs['Strength'].default_value = strength
    link = material.node_tree.links.new
    surface = light.outputs[0]
    if opacity < 1.0:
        transparent = nodes.new('ShaderNodeBsdfTransparent')
        corona = nodes.new('ShaderNodeMixShader')
        corona.label = 'Let the hot inner filament show through'
        corona.inputs[0].default_value = opacity
        link(transparent.outputs[0], corona.inputs[1])
        link(surface, corona.inputs[2])
        surface = corona.outputs[0]
    out = nodes.new('ShaderNodeOutputMaterial')
    link(surface, out.inputs['Surface'])
    return material


def jagged_path(knots, rng, roughness):
    points = [knots[0]]
    for start, end in zip(knots, knots[1:]):
        x, y, d = start
        dx, dy, dd = (b-a for a, b in zip(start, end))
        length = hypot(dx, dy)
        segments = max(3, round(length/.010))
        for i in range(1, segments):
            t = i/segments
            offset = rng.uniform(-1.0, 1.0) * roughness
            points.append((x + t*dx - offset*dy/length,
                           y + t*dy + offset*dx/length,
                           d + t*dd + rng.uniform(-.13, .13)))
        points.append(end)
    return points


def channel(group, name, branches, material, radius):
    data = bpy.data.curves.new(name, 'CURVE')
    data.dimensions = '3D'
    data.resolution_u = 1
    data.bevel_depth = radius
    data.bevel_resolution = 0
    data.materials.append(material)
    obj = bpy.data.objects.new(name, data)
    group.objects.link(obj)
    for points, widths in branches:
        spline = data.splines.new('POLY')
        spline.points.add(len(points)-1)
        for index, (point, location) in enumerate(zip(spline.points, points)):
            t = index/(len(points)-1)
            point.co = (*location, 1)
            point.radius = widths[0]*(1-t) + widths[1]*t
    return obj


def point_light(group, name, color, position, watts, radius, reach, scatter, diffuse, shadow):
    data = bpy.data.lights.new(name, 'POINT')
    data.color = color
    data.energy = watts
    data.shadow_soft_size = radius
    data.use_custom_distance = True
    data.cutoff_distance = reach
    data.volume_factor = scatter
    data.diffuse_factor = diffuse
    data.specular_factor = .14 if diffuse else 0.0
    data.transmission_factor = 0.0
    data.use_shadow = shadow
    obj = bpy.data.objects.new(name, data)
    group.objects.link(obj)
    obj.location = position
    return obj


def add_discharge(group, scene, camera):
    frame = camera.data.view_frame(scene=scene)
    plane = -frame[0].z
    left, right = min(v.x for v in frame), max(v.x for v in frame)
    low, high = min(v.y for v in frame), max(v.y for v in frame)

    def camera_point(u, v, distance):
        scale = distance/plane
        return camera.matrix_world @ Vector(((left+(right-left)*u)*scale,
                                              (low+(high-low)*v)*scale, -distance))

    # Each branch starts at a trunk knot. Framing places visible lengths in
    # counters and gaps, with the opaque letter faces occluding the rest.
    strikes = [
        ('Magenta', (.99, .10, .35), (1.0, .011, .20), .026, [
            ([(.008, 1.035, 39.8), (.046, .956, 39.1), (.064, .885, 38.3),
              (.057, .817, 37.9), (.085, .755, 37.4), (.125, .733, 37.2),
              (.137, .657, 37.9)], (1.0, .44)),
            ([(.064, .885, 38.3), (.113, .922, 38.8), (.157, .944, 38.7),
              (.189, .911, 38.2), (.194, .863, 37.4), (.212, .807, 37.2)], (.48, .07)),
            ([(.057, .817, 37.9), (.039, .780, 38.5), (.029, .747, 38.5)], (.52, .05)),
            ([(.157, .944, 38.7), (.197, .979, 39.0), (.228, .984, 39.4),
              (.265, 1.019, 40.1)], (.45, .05)),
            ([(.125, .733, 37.2), (.174, .761, 37.8), (.204, .728, 38.7),
              (.249, .761, 39.2), (.279, .826, 39.4)], (.44, .08)),
        ], [
            ('pulse through O', (.071, .808, 38.3), 365, 1.35, 10.8, 3.25, .30, True),
            ('upper crown', (.163, .965, 38.5), 395, 1.75, 12.5, 2.75, .22, True),
            ('inner bevels', (.246, .830, 35.8), 105, .70, 5.5, 2.0, .49, False),
        ]),
        ('Coral', (1.0, .48, .19), (1.0, .19, .046), .018, [
            ([(.368, .647, 38.5), (.417, .704, 37.8), (.456, .693, 37.2),
              (.490, .723, 37.7), (.538, .708, 37.5), (.580, .762, 37.3),
              (.606, .749, 37.4), (.654, .799, 38.2), (.680, .785, 38.5)], (.44, .53)),
            ([(.538, .708, 37.5), (.524, .763, 37.1), (.544, .826, 37.0),
              (.536, .881, 36.9)], (.68, .10)),
            ([(.606, .749, 37.4), (.601, .800, 37.7), (.604, .854, 38.1),
              (.621, .881, 38.3)], (.61, .10)),
            ([(.417, .704, 37.8), (.391, .748, 37.3), (.407, .782, 37.0),
              (.394, .842, 36.6)], (.46, .10)),
        ], [
            ('low flare', (.517, .710, 37.3), 280, 1.65, 10.5, 2.7, .31, True),
            ('light through R and C', (.604, .792, 36.2), 145, .80, 7.8, 2.2, .36, False),
            ('smolder behind the handle', (.419, .748, 36.8), 160, 1.50, 8.4, 2.2, .19, True),
            ('return scatter over the basin', (.526, .605, 32.8), 86, 2.0, 7.5, 1.5, 0.0, False),
        ]),
        ('Violet', (.49, .30, 1.0), (.21, .049, 1.0), .025, [
            ([(1.026, 1.013, 39.7), (.977, .974, 39.2), (.933, .977, 38.7),
              (.899, .929, 38.1), (.885, .883, 37.8), (.842, .857, 37.2),
              (.797, .792, 36.9), (.767, .806, 37.5), (.712, .752, 38.3)], (1.0, .34)),
            ([(.933, .977, 38.7), (.903, .991, 39.2), (.873, .974, 39.4),
              (.847, .986, 39.7), (.815, .964, 39.9), (.781, .978, 40.2)], (.49, .08)),
            ([(.885, .883, 37.8), (.891, .830, 37.6), (.881, .784, 37.7),
              (.914, .744, 38.2)], (.61, .08)),
            ([(.797, .792, 36.9), (.804, .738, 36.7), (.786, .687, 37.8)], (.43, .06)),
            ([(.767, .806, 37.5), (.737, .865, 37.1), (.691, .904, 36.9),
              (.681, .962, 37.7)], (.64, .07)),
        ], [
            ('over Y', (.925, .946, 38.8), 380, 1.55, 11.6, 2.85, .25, True),
            ('behind H', (.815, .846, 37.25), 325, 1.25, 10.8, 3.0, .29, True),
            ('inside C', (.686, .815, 35.95), 100, .75, 6.6, 2.15, .55, False),
        ]),
    ]
    rng = random.Random(1422)
    for name, core_color, tint, radius, paths, lights in strikes:
        branches = [
            ([camera_point(*p) for p in jagged_path(knots, rng, .0019 if index == 0 else .0027)], widths)
            for index, (knots, widths) in enumerate(paths)
        ]
        prefix = f'Rear storm · {name}'
        corona = emission(f'{prefix} corona', tint, 1.35, opacity=.32)
        core = emission(f'{prefix} filament', core_color, 4.8)
        channel(group, f'{prefix} corona', branches, corona, radius)
        channel(group, f'{prefix} filament', branches, core, radius*.55)
        for label, at, watts, size, reach, scatter, diffuse, shadow in lights:
            point_light(group, f'{prefix} · {label}', tint, camera_point(*at),
                        watts, size, reach, scatter, diffuse, shadow)


def build():
    scene = bpy.context.scene
    camera = scene.camera
    assert camera is not None
    assert len(bpy.data.collections['10 · Omarchy wordmark behind the storm'].objects) == 7
    group = storm_collection(scene)
    add_mist(group, camera)
    add_discharge(group, scene, camera)
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    settings = {
        'use_volume_custom_range': True,
        'volumetric_start': 9.0,
        'volumetric_end': 51.0,
        'volumetric_tile_size': '8',
        'volumetric_samples': 56,
        'volumetric_sample_distribution': .32,
        'use_volumetric_shadows': True,
        'volumetric_shadow_samples': 12,
        'use_raytracing': False,
        'taa_samples': 19,
        'taa_render_samples': 64,
    }
    for prop, value in settings.items():
        setattr(scene.eevee, prop, value)
    print(f'Added {len(group.objects)} objects in {group.name}')
    print(f'Volume range {scene.eevee.volumetric_start:g}–{scene.eevee.volumetric_end:g} '
          f'with {scene.eevee.volumetric_samples} samples and ray tracing disabled')


build()
