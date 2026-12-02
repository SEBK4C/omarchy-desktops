"""Refine the storm opacity and round the impact basin's weathered basalt."""
from math import radians
import random

import bmesh
import bpy
import numpy as np
from mathutils import Vector

STAGE = '12 · Weathered basalt and thinner storm'
BASIN = '07 · Impact basin and ejecta'
PLUMES = '08 · Impact dust and vapor'
STRIKES = '09 · Lightning strikes'
STORM = '11 · Deep storm mist and rear discharge'


def node_by_label(tree, label):
    return next(node for node in tree.nodes if node.label == label)


def volume_in(material):
    volume = next(node for node in material.node_tree.nodes if node.type == 'PRINCIPLED_VOLUME')
    return volume.inputs['Density']


def multiply_density(material, scale):
    tree = material.node_tree
    density = volume_in(material)
    node = tree.nodes.get('Weathered storm density') or tree.nodes.new('ShaderNodeMath')
    node.name = 'Weathered storm density'
    node.label = 'Thin the illuminated impact vapor'
    node.operation = 'MULTIPLY'
    node.inputs[1].default_value = scale
    if density.links[0].from_node != node:
        original = density.links[0].from_socket
        node.location = original.node.location + Vector((220, -180))
        tree.links.new(original, node.inputs[0])
        tree.links.new(node.outputs[0], density)


def thin_storm(scene):
    scales = {
        'Impact vapor · ascending cauliflower billows': .31,
        'Impact vapor · rolling wall of dust': .37,
        'Impact vapor · low wisps of pulverized basalt': .31,
    }
    for name, scale in scales.items():
        material = bpy.data.materials[name]
        multiply_density(material, scale)
        volume_in(material).node.inputs['Anisotropy'].default_value = .46

    for obj in bpy.data.collections[STRIKES].objects:
        if obj.type == 'LIGHT':
            light = obj.data
            original = light.get('Impact volume contribution', light.volume_factor)
            light['Impact volume contribution'] = original
            light.volume_factor = original * .83

    atmosphere = bpy.data.collections[STORM].objects['Atmosphere · diffuse storm mist']
    material = atmosphere.data.materials[0]
    tree = material.node_tree
    density = volume_in(material)
    base = node_by_label(tree, 'Low atmospheric density')
    base.inputs[1].default_value = .082
    node_by_label(tree, 'Thin veil over the hammer, then clear air').inputs['From Max'].default_value = .89

    def math(operation, name, a, b, x, y):
        node = tree.nodes.get(name) or tree.nodes.new('ShaderNodeMath')
        node.name = name
        node.label = name
        node.operation = operation
        node.location = (x, y)
        for socket, val in zip(node.inputs, (a, b)):
            if isinstance(val, bpy.types.NodeSocket):
                tree.links.new(val, socket)
            else:
                socket.default_value = val
        return node.outputs[0]

    # Reuse the storm domain's generated space and existing ribbon field.
    # The new pocket sits on the camera side of the O and falls to zero
    # before it reaches either the face of the hammer or the domain edges.
    generated = node_by_label(tree, 'Coordinates within the storm box').outputs['Generated']
    offset = tree.nodes.get('Position of the O veil') or tree.nodes.new('ShaderNodeVectorMath')
    offset.name = offset.label = 'Position of the O veil'
    offset.operation = 'SUBTRACT'
    offset.location = (100, -190)
    offset.inputs[1].default_value = ((-8.10+18)/39, (2.82+10)/22.5, (50-32.5)/40.5)
    tree.links.new(generated, offset.inputs[0])

    stretch = tree.nodes.get('Dimensions of the O veil') or tree.nodes.new('ShaderNodeVectorMath')
    stretch.name = stretch.label = 'Dimensions of the O veil'
    stretch.operation = 'MULTIPLY'
    stretch.location = (310, -190)
    stretch.inputs[1].default_value = (39/3.05, 22.5/3.43, 40.5/4.30)
    tree.links.new(offset.outputs['Vector'], stretch.inputs[0])

    length = tree.nodes.get('Distance from the O veil') or tree.nodes.new('ShaderNodeVectorMath')
    length.name = length.label = 'Distance from the O veil'
    length.operation = 'LENGTH'
    length.location = (510, -190)
    tree.links.new(stretch.outputs['Vector'], length.inputs[0])

    fade = tree.nodes.get('Soft O veil falloff') or tree.nodes.new('ShaderNodeMapRange')
    fade.name = fade.label = 'Soft O veil falloff'
    fade.location = (710, -190)
    fade.interpolation_type = 'SMOOTHERSTEP'
    fade.inputs['From Min'].default_value = .21
    fade.inputs['From Max'].default_value = 1.0
    fade.inputs['To Min'].default_value = .095
    fade.inputs['To Max'].default_value = 0.0
    tree.links.new(length.outputs['Value'], fade.inputs['Value'])
    ribbons = node_by_label(tree, 'Fine wavering seams').outputs['Fac']
    veil = math('MULTIPLY', 'Texture inside the O veil', fade.outputs[0], ribbons, 910, -190)
    total = math('ADD', 'Storm envelope and localized O veil', base.outputs[0], veil, 1100, 170)
    tree.links.new(total, density)

    group = bpy.data.collections.get(STAGE)
    if group is None:
        group = bpy.data.collections.new(STAGE)
        scene.collection.children.link(group)
    name = 'Storm veil · soft rose bounce across O'
    obj = group.objects.get(name)
    if obj is None:
        obj = bpy.data.objects.new(name, bpy.data.lights.new(name, 'POINT'))
        group.objects.link(obj)
    obj.location = scene.camera.matrix_world @ Vector((-10.32, 4.00, -33.30))
    light = obj.data
    light.energy = 156
    light.color = (1.0, .22, .39)
    light.shadow_soft_size = 1.95
    light.use_shadow = False
    light.use_custom_distance = True
    light.cutoff_distance = 7.1
    light.volume_factor = 1.58
    light.diffuse_factor = .44
    light.specular_factor = .15
    light.transmission_factor = 0.0


def smooth_terrain(obj, contact, iterations, maximum):
    mesh = obj.data
    if mesh.get(STAGE):
        return
    coords = np.empty(len(mesh.vertices)*3, dtype=np.float32)
    mesh.vertices.foreach_get('co', coords)
    coords = coords.reshape((-1, 3))
    pairs = np.empty(len(mesh.edges)*2, dtype=np.int32)
    mesh.edges.foreach_get('vertices', pairs)
    pairs = pairs.reshape((-1, 2))
    starts = pairs.ravel()
    ends = pairs[:, ::-1].ravel()
    original = coords[:, 2].copy()
    difference = original[starts] - original[ends]
    weights = .28 + .72*np.exp(-(difference/.19)**2)
    weight_sum = np.bincount(starts, weights, minlength=len(original))
    heights = original
    for _ in range(iterations):
        total = np.bincount(starts, weights*heights[ends], minlength=len(original))
        mean = np.divide(total, weight_sum, out=heights.copy(), where=weight_sum != 0)
        heights = .54*heights + .46*mean
    horizontal_distance = np.hypot(coords[:, 0]-contact.x, coords[:, 1]-contact.y)
    keep_contact = np.clip((horizontal_distance-.36)/.47, 0.0, 1.0)
    coords[:, 2] = original + np.clip(heights-original, -maximum, maximum)*keep_contact
    mesh.vertices.foreach_set('co', coords.ravel())
    mesh.polygons.foreach_set('use_smooth', np.full(len(mesh.polygons), True))
    mesh.update()
    mesh[STAGE] = True


def rock_islands(mesh):
    adjacent = [[] for _ in mesh.vertices]
    for edge in mesh.edges:
        a, b = edge.vertices
        adjacent[a].append(b)
        adjacent[b].append(a)
    islands = []
    owner = [-1]*len(adjacent)
    for first in range(len(adjacent)):
        if owner[first] != -1:
            continue
        index = len(islands)
        pending = [first]
        owner[first] = index
        vertices = []
        while pending:
            vertex = pending.pop()
            vertices.append(vertex)
            for neighbor in adjacent[vertex]:
                if owner[neighbor] == -1:
                    owner[neighbor] = index
                    pending.append(neighbor)
        islands.append((vertices, []))
    for polygon in mesh.polygons:
        islands[owner[polygon.vertices[0]]][1].append(polygon)
    return islands


def bevel_rocks(obj, ratio, seed, contact_rock=False):
    mesh = obj.data
    if mesh.get(STAGE):
        return
    rng = random.Random(seed)
    source_co = [v.co.copy() for v in mesh.vertices]
    out_vertices, out_faces, out_materials = [], [], []
    islands = rock_islands(mesh)
    for vertex_ids, polygons in islands:
        if not polygons:
            continue
        rock = bmesh.new()
        original_verts = {index: rock.verts.new(source_co[index]) for index in vertex_ids}
        for polygon in polygons:
            rock.faces.new(tuple(original_verts[index] for index in polygon.vertices))
        rock.normal_update()

        span = sorted(max(vertex.co[axis] for vertex in rock.verts) -
                      min(vertex.co[axis] for vertex in rock.verts) for axis in range(3))
        size = min(span[1], span[0]*2)
        bmesh.ops.dissolve_limit(rock, angle_limit=radians(8),
                                 verts=list(rock.verts), edges=list(rock.edges))
        rock.normal_update()
        # A coherent coating on each stone avoids a separate color on every
        # construction triangle. A few broad faces retain lighter splits.
        material_index = rng.choices((0, 1, 2), (.77, .12, .11))[0]
        if contact_rock:
            material_index = 0
        for face in rock.faces:
            face.material_index = min(material_index, len(mesh.materials)-1)
        if size > .38 and material_index == 0:
            exposed = [face for face in rock.faces if len(face.verts) >= 4 and face.normal.z > -.4]
            if exposed:
                max(exposed, key=lambda face: face.calc_area()).material_index = 1

        edges = [edge for edge in rock.edges if edge.is_manifold and
                 edge.calc_face_angle(0.0) > radians(20)]
        if edges and size > .001:
            bmesh.ops.bevel(rock, geom=edges, offset=ratio*size*rng.uniform(.78, 1.20),
                           segments=3 if size > .17 else 2, profile=.54,
                           affect='EDGES', clamp_overlap=True, loop_slide=True)
        rock.verts.index_update()
        base = len(out_vertices)
        out_vertices.extend(tuple(v.co) for v in rock.verts)
        for face in rock.faces:
            out_faces.append(tuple(base+v.index for v in face.verts))
            out_materials.append(face.material_index)
        rock.free()

    rounded = bpy.data.meshes.new(mesh.name + ' · weathered edges')
    rounded.from_pydata(out_vertices, [], out_faces)
    for material in mesh.materials:
        rounded.materials.append(material)
    rounded.polygons.foreach_set('material_index', out_materials)
    rounded.polygons.foreach_set('use_smooth', np.full(len(out_faces), True))
    rounded.validate()
    rounded.update()
    rounded[STAGE] = True
    obj.data = rounded
    if mesh.users == 0:
        bpy.data.meshes.remove(mesh)
    normal = obj.modifiers.get('Weathered faces · area-weighted normals')
    if normal is None:
        normal = obj.modifiers.new('Weathered faces · area-weighted normals', 'WEIGHTED_NORMAL')
    normal.weight = 20
    normal.thresh = .016
    print(f'{obj.name}: rounded {len(islands)} stones, {len(rounded.polygons)} faces')


def soften_materials():
    roles = {
        'Impact basalt · coarse weathered crust': (.010, .33, .036, .29),
        'Impact basalt · freshly split faces': (.012, .35, .040, .32),
        'Impact basalt · ash-dusted faces': (.008, .29, .028, .25),
    }
    for name, (fine_depth, fine_strength, coarse_depth, coarse_strength) in roles.items():
        mat = bpy.data.materials[name]
        tree = mat.node_tree
        fine, coarse = (tree.nodes[key] for key in ('Bump', 'Bump.001'))
        for node, depth, strength in ((fine, fine_depth, fine_strength), (coarse, coarse_depth, coarse_strength)):
            node.inputs['Distance'].default_value = depth
            node.inputs['Strength'].default_value = strength
        node_by_label(tree, 'Fine pitting').inputs['Scale'].default_value = 57
        flakes = node_by_label(tree, 'Cooled lava flakes')
        flakes.inputs['Scale'].default_value = 10.1
        flakes.inputs['Roughness'].default_value = .56
        shader = next(node for node in tree.nodes if node.type == 'BSDF_PRINCIPLED')
        shader.inputs['Specular IOR Level'].default_value = .27


def polish():
    scene = bpy.context.scene
    basin = bpy.data.collections[BASIN]
    shelf = basin.objects['Crater · contact shelf beneath Uru']
    contact = shelf.data.vertices[0].co.copy()
    floor = basin.objects['Crater · fractured terrain and radial fault cuts']
    smooth_terrain(floor, contact, 3, .093)
    contour = floor.modifiers.get('Weathered basin · smooth ground contours')
    if contour is None:
        contour = floor.modifiers.new('Weathered basin · smooth ground contours', 'SUBSURF')
    contour.levels = 1
    contour.render_levels = 1
    smooth_terrain(shelf, contact, 1, .0)
    bevel_rocks(basin.objects['Crater · upturned slabs across three rim tiers'], .17, 1871)
    bevel_rocks(basin.objects['Crater · basalt boulders, gravel and radial spall'], .20, 1937)
    bevel_rocks(basin.objects['Crater · suspended fragments at the shock front'], .125, 1999)
    bevel_rocks(basin.objects['Crater · split basalt gripping the lower striking corner'], .12, 2081, contact_rock=True)
    soften_materials()
    thin_storm(scene)
    print('Thinned strike vapor, added the localized O veil and softened the basalt.')


polish()
