"""Reframe the step-13 Mjölnir scene for 16:10 and extend the rear storm.

From the source scene run Blender with --python-exit-code 1, -P this script
and either -- --preview or -- --save. To render, open the saved edition
and run the same script with -- --render. Use --output to override the
default file location.
"""

import argparse
from dataclasses import dataclass
from math import hypot
from pathlib import Path
import random
import sys

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import step14_aspect_9x10 as framing

BASIN = "07 · Impact basin and ejecta"

# Film coordinates use the lower-left image corner as their origin.
# Each trunk starts at the end of one of the original rear channels.
LANDSCAPE_DESCENTS = (
    ("Magenta", 0, False, ((.16, .47), (.19, .40), (.14, .32), (.18, .24),
                            (.13, .18), (.20, .09), (.16, -.025)),
     ((.09, .31), (.04, .23), (.065, .16), (.014, .09))),
    ("Coral", 0, True, ((.35, .43), (.38, .36), (.33, .29), (.39, .19),
                        (.32, .13), (.37, .055), (.33, -.025)),
     ((.31, .26), (.29, .20), (.24, .16), (.24, .10))),
    ("Violet", 3, False, ((.80, .48), (.77, .39), (.83, .31), (.78, .23),
                           (.85, .17), (.81, .08), (.87, -.025)),
     ((.89, .30), (.92, .23), (.89, .19), (.96, .13))),
)


@dataclass(frozen=True)
class Edition:
    name: str
    width: int
    height: int
    preview_width: int
    lens: float
    shift_y: float
    wordmark_center: float
    wordmark_width: float
    sky_scale: float
    descents: tuple


LANDSCAPE = Edition("16x10_4k", 3840, 2400, 1152, 61.0, .018,
                    .742, .88, .79, LANDSCAPE_DESCENTS)


class Ground:
    """Find visible surfaces using only the solid impact-basin meshes."""

    def __init__(self, scene, film):
        self.camera = scene.camera.matrix_world.copy()
        self.inverse = self.camera.inverted()
        self.film = film
        depsgraph = bpy.context.evaluated_depsgraph_get()
        self.surfaces = []
        for obj in bpy.data.collections[BASIN].objects:
            if obj.type == "MESH" and "suspended fragments" not in obj.name:
                self.surfaces.append((BVHTree.FromObject(obj, depsgraph),
                                      obj.matrix_world.copy(), obj.matrix_world.inverted()))

    def point(self, u, v, depth):
        return self.camera @ framing.film_point(self.film, u, v, depth)

    def depth(self, u, v):
        origin = self.camera.translation
        direction = (self.point(u, v, 1) - origin).normalized()
        hits = []
        for tree, world, inverse in self.surfaces:
            location, _, _, _ = tree.ray_cast(inverse @ origin,
                                              inverse.to_3x3() @ direction)
            if location is not None:
                hits.append(-(self.inverse @ world @ location).z)
        if hits:
            return min(hits)
        # Match the crater's base plane where a ray leaves the sculpted mesh.
        return -(self.inverse @ (origin - direction * origin.z / direction.z)).z


def discharge_points(anchors, ground, rng, lift):
    """Sample a jagged polyline and keep its filament above the rock faces."""
    result = []
    for index, (start, end) in enumerate(zip(anchors, anchors[1:])):
        du, dv, dd = (b - a for a, b in zip(start, end))
        length = hypot(du, dv)
        count = max(4, round(length / .0065))
        bend = rng.uniform(-.014, .014)
        for sample in range(count):
            t = sample / count
            jitter = (4 * t * (1 - t) * bend + rng.uniform(-.0037, .0037)) if sample else 0
            u = start[0] + t * du - jitter * dv / length
            v = start[1] + t * dv + jitter * du / length
            depth = start[2] + t * dd
            if index or sample:
                depth = min(depth, ground.depth(u, v) - lift)
            result.append(ground.point(u, v, depth))
    u, v, depth = anchors[-1]
    result.append(ground.point(u, v, min(depth, ground.depth(u, v) - lift)))
    return result


def append_spline(obj, points, start_radius, end_radius):
    spline = obj.data.splines.new("POLY")
    spline.points.add(len(points) - 1)
    inverse = obj.matrix_world.inverted()
    for index, (point, world) in enumerate(zip(spline.points, points)):
        t = index / (len(points) - 1)
        point.co = (*(inverse @ world), 1)
        point.radius = start_radius + t * (end_radius - start_radius)


def illuminate(group, name, tint, position, watts, radius, reach):
    light = bpy.data.lights.new(name, "POINT")
    light.color = tint
    light.energy = watts
    light.shadow_soft_size = radius
    light.use_shadow = False
    light.use_custom_distance = True
    light.cutoff_distance = reach
    light.volume_factor = .08
    light.specular_factor = .18
    obj = bpy.data.objects.new(name, light)
    group.objects.link(obj)
    obj.location = position


def extend_discharge(scene, frame, edition):
    ground = Ground(scene, frame)
    group = bpy.data.collections[framing.STORM]
    rng = random.Random(4715)
    for color, spline_index, first_point, route, branch_route in edition.descents:
        prefix = f"Rear storm · {color}"
        core = group.objects[f"{prefix} filament"]
        corona = group.objects[f"{prefix} corona"]
        endpoint = core.data.splines[spline_index].points[0 if first_point else -1]
        origin = framing.film_coordinates(frame, ground.inverse @ core.matrix_world @ endpoint.co.xyz)
        trunk = [origin]
        for index, (u, v) in enumerate(route):
            depth = ground.depth(u, v)
            # Pull the first exposed segment down from the cloud onto the rim.
            trunk.append((u, v, depth - (.55 if index < 2 else .24)))
        branch = [trunk[3], *((u, v, ground.depth(u, v) - .13) for u, v in branch_route)]
        trunk_points = discharge_points(trunk, ground, rng, .22)
        branch_points = discharge_points(branch, ground, rng, .12)
        # A shorter fork above the rim echoes the fine filaments in the sky.
        u, v, depth = trunk[1]
        sign = -1 if color == "Magenta" else 1
        air_fork = [
            trunk[1], (u + sign * .035, v + .019, depth + .2),
            (u + sign * .056, v + .008, depth + .4),
            (u + sign * .081, v + .041, depth + .55),
        ]
        air_points = discharge_points(air_fork, ground, rng, .17)
        for obj in (core, corona):
            append_spline(obj, trunk_points, max(endpoint.radius, .38), .24)
            append_spline(obj, branch_points, .35, .046)
            append_spline(obj, air_points, .32, .055)
        tint = corona.data.materials[0].diffuse_color[:3]
        for index in (2, 3, 4, 5, 6):
            u, v, _ = trunk[index]
            if index == 6:
                v = min(v, .043)
            point = ground.point(u, v, ground.depth(u, v) - .25) + Vector((0, 0, .31))
            illuminate(group, f"{prefix} · basalt bounce {index}", tint, point,
                       34 if index < 5 else 27, .49, 3.8)
        print(f"{color} rear discharge from ({origin[0]:.3f}, {origin[1]:.3f}) "
              f"to film y={route[-1][1]:.3f}", flush=True)


def fit_wordmark(scene, frame, edition):
    group = bpy.data.collections[framing.WORDMARK]
    glyphs = list(group.objects)
    wires = list(bpy.data.collections[framing.WIRE].objects)
    if len(glyphs) != 7 or {wire.parent for wire in wires} != set(glyphs):
        raise RuntimeError("The original scene must have seven glyphs and their seven wires")

    placement = bpy.data.objects.new(f"OMARCHY · {edition.name} placement", None)
    group.objects.link(placement)
    placement.empty_display_size = .35
    for glyph in glyphs:
        glyph.parent = placement
        glyph.matrix_basis = Matrix.Identity(4)
    center_x, center_y, scale = .5, edition.wordmark_center, .6
    camera = scene.camera.matrix_world.copy()
    for _ in range(7):
        placement.matrix_world = (camera
                                  @ Matrix.Translation(framing.film_point(frame, center_x, center_y, 34.8))
                                  @ Matrix.Scale(scale, 4))
        x0, x1, y0, y1 = framing.projected_bounds(scene, glyphs + wires)
        center_x += .5 - (x0 + x1) / 2
        center_y += edition.wordmark_center - (y0 + y1) / 2
        scale *= edition.wordmark_width / (x1 - x0)
    if not (0 < x0 < x1 < 1 and 0 < y0 < y1 < 1):
        raise RuntimeError("Wordmark extends past the frame")
    print(f"OMARCHY bounds: x={x0:.3f}–{x1:.3f}, y={y0:.3f}–{y1:.3f}", flush=True)


def fit_sky(scene, old_camera, old_frame, frame, edition):
    camera = scene.camera.matrix_world.copy()
    old_inverse = old_camera.inverted()
    group = bpy.data.collections[framing.STORM]

    def remap(local):
        u, v, depth = framing.film_coordinates(old_frame, local)
        return framing.film_point(frame, .5 + edition.wordmark_width * (u - .5),
                                  edition.wordmark_center + edition.sky_scale * (v - .766), depth)

    for obj in group.objects:
        if obj.type == "CURVE":
            local = obj.matrix_world.inverted()
            for spline in obj.data.splines:
                for point in spline.points:
                    mapped = remap(old_inverse @ obj.matrix_world @ point.co.xyz)
                    point.co = (*(local @ camera @ mapped), point.co.w)
        elif obj.type == "LIGHT":
            obj.location = camera @ remap(old_inverse @ obj.location)

    rose = bpy.data.collections["12 · Weathered basalt and thinner storm"].objects[
        "Storm veil · soft rose bounce across O"]
    rose.location = camera @ remap(old_inverse @ rose.location)

    mist = group.objects["Atmosphere · diffuse storm mist"]
    lower = Vector((-18., -17., -50.))
    upper = Vector((18., 22., -9.5))
    for vertex in mist.data.vertices:
        x, y, z = vertex.co
        vertex.co = (lower.x if x < 0 else upper.x, lower.y if y < 0 else upper.y, z)
    mist.data.update()
    mist.matrix_world = camera
    nodes = mist.data.materials[0].node_tree.nodes
    position = remap(Vector((-8.10, 2.82, -32.5)))
    nodes["Position of the O veil"].inputs[1].default_value = tuple(
        (center - low) / (high - low) for center, low, high in zip(position, lower, upper))
    nodes["Dimensions of the O veil"].inputs[1].default_value = tuple(
        (high - low) / radius for low, high, radius in zip(lower, upper, (2.72, 3.43, 4.30)))
    next(node for node in nodes if node.label == "Low atmospheric density").inputs[1].default_value = .091


def configure(scene, edition):
    old_frame = framing.frustum(scene, scene.camera)
    old_camera = scene.camera.matrix_world.copy()
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = edition.width
    scene.render.resolution_y = edition.height
    scene.render.resolution_percentage = 100
    scene.render.pixel_aspect_x = scene.render.pixel_aspect_y = 1
    scene.render.use_border = False
    scene.render.use_persistent_data = False
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    scene.render.image_settings.compression = 15
    scene.render.filepath = f"//mjolnir_{edition.name}_raw.png"
    scene.eevee.taa_render_samples = 64
    scene.eevee.volumetric_tile_size = "8"
    scene.eevee.use_raytracing = False
    scene.eevee.volumetric_samples = 32
    scene.eevee.shadow_pool_size = "128"
    scene.eevee.shadow_resolution_scale = .5
    for obj in scene.objects:
        if obj.type == "LIGHT" and obj.data.type == "POINT" and obj.data.use_shadow:
            obj.data.shadow_maximum_resolution = max(obj.data.shadow_maximum_resolution, .050)

    scene.camera.data.sensor_fit = "HORIZONTAL"
    scene.camera.data.lens = edition.lens
    scene.camera.data.shift_y = edition.shift_y
    bpy.context.view_layer.update()
    frame = framing.frustum(scene, scene.camera)
    fit_wordmark(scene, frame, edition)
    fit_sky(scene, old_camera, old_frame, frame, edition)
    framing.fit_foreground(scene, frame)
    fill = bpy.data.objects["9:10 · soft reflected sky across the foreground"]
    fill.name = "Soft reflected sky across the foreground"
    fill.data.energy = 210 if edition.height > edition.width else 175
    extend_discharge(scene, frame, edition)


def main(edition=LANDSCAPE):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--preview", action="store_true")
    mode.add_argument("--save", action="store_true")
    mode.add_argument("--render", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    source = Path(bpy.data.filepath).resolve()
    scene = bpy.context.scene
    stem = f"mjolnir_{edition.name}"
    if args.render:
        if (scene.render.resolution_x, scene.render.resolution_y) != (edition.width, edition.height):
            parser.error("open the saved edition before rendering")
        framing.render(scene, args.output or source.with_name(stem + "_raw.png"))
        return

    if source.name not in {"mjolnir.blend", "mjolnir-omarchy-storm.blend"}:
        parser.error("open the original 16:9 Mjölnir scene before reframing")
    configure(scene, edition)
    if args.preview:
        scene.render.resolution_x = edition.preview_width
        scene.render.resolution_y = round(edition.preview_width * edition.height / edition.width)
        scene.eevee.taa_render_samples = 16
        framing.render(scene, args.output or source.with_name(stem + "_preview.png"))
    else:
        output = args.output or source.with_name(stem + ".blend")
        protected = {"mjolnir.blend", "mjolnir-omarchy-storm.blend",
                     "mjolnir_9x10.blend", "mjolnir-omarchy-storm-9x10.blend"}
        if output.resolve().name in protected:
            parser.error("the output would overwrite an original scene")
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(output))


if __name__ == "__main__":
    main()
