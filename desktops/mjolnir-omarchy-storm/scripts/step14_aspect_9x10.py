"""Reframe the step-13 Mjölnir scene for 9:10. Run with Blender in background.

Open mjolnir.blend for --preview or --save. Open mjolnir_9x10.blend
for --render once the preview has been approved locally.
"""
import argparse
from math import radians
from pathlib import Path
import subprocess
import sys
import threading
import time

import bpy
import gpu
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector


PROJECT = Path(__file__).resolve().parent
SCENE_FILE = PROJECT / "mjolnir_9x10.blend"
RAW = PROJECT / "mjolnir_9x10_raw.png"
PREVIEW = PROJECT / "mjolnir_9x10_preview.png"
WORDMARK = "10 · Omarchy wordmark behind the storm"
WIRE = "13 · Dark green OMARCHY edge wire"
STORM = "11 · Deep storm mist and rear discharge"
CENTER = 0.746
WIDTH = 0.865


def frustum(scene, camera):
    frame = camera.data.view_frame(scene=scene)
    plane = -frame[0].z
    return (min(v.x for v in frame) / plane, max(v.x for v in frame) / plane,
            min(v.y for v in frame) / plane, max(v.y for v in frame) / plane)


def film_point(bounds, u, v, depth):
    left, right, bottom, top = bounds
    return Vector(((left + (right-left)*u)*depth,
                   (bottom + (top-bottom)*v)*depth, -depth))


def film_coordinates(bounds, point):
    left, right, bottom, top = bounds
    depth = -point.z
    return ((point.x/depth-left)/(right-left),
            (point.y/depth-bottom)/(top-bottom), depth)


def projected_bounds(scene, objects):
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    corners = []
    for obj in objects:
        evaluated = obj.evaluated_get(depsgraph)
        corners.extend(world_to_camera_view(scene, scene.camera,
                                            evaluated.matrix_world @ Vector(corner))
                       for corner in evaluated.bound_box)
    return (min(v.x for v in corners), max(v.x for v in corners),
            min(v.y for v in corners), max(v.y for v in corners))


def fit_wordmark(scene, frame):
    glyphs = list(bpy.data.collections[WORDMARK].objects)
    wires = list(bpy.data.collections[WIRE].objects)
    assert len(glyphs) == len(wires) == 7
    assert {wire.parent for wire in wires} == set(glyphs)
    # The seven glyphs share the same origin. Each wire is already a child
    # of its glyph, and the packed spill map uses the original coordinates.
    placement = bpy.data.objects.new("OMARCHY · 9:10 placement", None)
    bpy.data.collections[WORDMARK].objects.link(placement)
    placement.empty_display_size = 0.35
    for glyph in glyphs:
        glyph.parent = placement
        glyph.matrix_basis = Matrix.Identity(4)
    distance = 34.8
    width = (frame[1]-frame[0])*distance*WIDTH
    local_width = max(p.co.x for g in glyphs for s in g.data.splines for p in s.points)
    local_width -= min(p.co.x for g in glyphs for s in g.data.splines for p in s.points)
    scale = width / local_width
    placement.matrix_world = (scene.camera.matrix_world
                              @ Matrix.Translation(film_point(frame, 0.5, CENTER, distance))
                              @ Matrix.Scale(scale, 4))
    x0, x1, y0, y1 = projected_bounds(scene, glyphs + wires)
    print(f"OMARCHY bounds: x={x0:.3f}–{x1:.3f}, y={y0:.3f}–{y1:.3f}; scale={scale:.3f}", flush=True)
    assert 0.008 < x0 < x1 < 0.992 and 0.60 < y0 < y1 < 0.94


def fit_storm(scene, old_camera, old_frame, frame):
    camera = scene.camera
    old_inverse = old_camera.inverted()
    group = bpy.data.collections[STORM]
    mist = group.objects["Atmosphere · diffuse storm mist"]
    rose = bpy.data.collections["12 · Weathered basalt and thinner storm"].objects[
        "Storm veil · soft rose bounce across O"]

    def remap(local, vertical):
        u, v, depth = film_coordinates(old_frame, local)
        return film_point(frame, 0.5 + WIDTH*(u-0.5), CENTER + vertical*(v-0.766), depth)

    for obj in group.objects:
        if obj.type != "CURVE":
            continue
        inverse = obj.matrix_world.inverted()
        for spline in obj.data.splines:
            for point in spline.points:
                old_local = old_inverse @ (obj.matrix_world @ point.co.xyz)
                new_local = remap(old_local, 0.86)
                point.co = (*(inverse @ (camera.matrix_world @ new_local)), point.co.w)

    for light in [obj for obj in group.objects if obj.type == "LIGHT"] + [rose]:
        vertical = 0.51 if light == rose else 0.86
        light.location = camera.matrix_world @ remap(old_inverse @ light.location, vertical)

    # Pad the faded volume around the wider vertical frustum. Keep its rear
    # and front limits so the densest mist stays behind the hammer.
    lower = Vector((-18.0, -16.0, -50.0))
    upper = Vector((18.0, 29.0, -9.5))
    for vertex in mist.data.vertices:
        x, y, z = vertex.co
        vertex.co = (lower.x if x < 0 else upper.x,
                     lower.y if y < 0 else upper.y, z)
    mist.data.update()
    mist.matrix_world = camera.matrix_world
    tree = mist.data.materials[0].node_tree
    rose_center = remap(Vector((-8.10, 2.82, -32.5)), 0.51)
    radii = Vector((2.72, 3.43, 4.30))
    next(n for n in tree.nodes if n.label == "Low atmospheric density").inputs[1].default_value = 0.094
    tree.nodes["Position of the O veil"].inputs[1].default_value = tuple(
        (c-a)/(b-a) for c, a, b in zip(rose_center, lower, upper))
    tree.nodes["Dimensions of the O veil"].inputs[1].default_value = tuple(
        (b-a)/r for a, b, r in zip(lower, upper, radii))


def fit_foreground(scene, frame):
    camera = scene.camera.matrix_world
    inverse_camera = camera.inverted()
    strikes = bpy.data.collections["09 · Lightning strikes"]

    def tuck(world):
        u, v, depth = film_coordinates(frame, inverse_camera @ world)
        # Leave the channels at the hammer alone and move the sides gradually.
        edge = u - 0.5
        u -= 0.31 * edge * min(1.0, abs(edge) / 0.5) ** 2
        return camera @ film_point(frame, u, v, depth)

    for obj in strikes.objects:
        if not any(tint in obj.name.lower() for tint in ("pink", "violet")):
            continue
        if obj.type == "LIGHT":
            obj.location = tuck(obj.location)
        elif obj.type == "CURVE":
            world = obj.matrix_world
            inverse = world.inverted()
            for spline in obj.data.splines:
                for point in spline.points:
                    point.co = (*(inverse @ tuck(world @ point.co.xyz)), point.co.w)

    basin = bpy.data.collections["07 · Impact basin and ejecta"]
    name = "9:10 · soft reflected sky across the foreground"
    data = bpy.data.lights.new(name, "AREA")
    fill = bpy.data.objects.new(name, data)
    basin.objects.link(fill)
    fill.location = (1.0, -8.0, 5.2)
    fill.rotation_euler = (Vector((0.3, -9.0, 0.0)) - fill.location).to_track_quat("-Z", "Y").to_euler()
    data.energy = 150
    data.color = (0.50, 0.36, 0.63)
    data.shape = "DISK"
    data.size = 9.0
    data.use_shadow = False
    data.volume_factor = 0.0
    data.specular_factor = 0.15


def configure(scene):
    camera = scene.camera
    old_camera = camera.matrix_world.copy()
    old_frame = frustum(scene, camera)
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 2160
    scene.render.resolution_y = 2400
    scene.render.resolution_percentage = 100
    scene.render.pixel_aspect_x = scene.render.pixel_aspect_y = 1
    scene.render.use_border = False
    scene.render.use_persistent_data = False
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    scene.render.image_settings.compression = 15
    scene.render.filepath = "//mjolnir_9x10_raw.png"
    scene.eevee.taa_render_samples = 64
    scene.eevee.volumetric_tile_size = "8"
    scene.eevee.use_raytracing = False
    # Keep eight-pixel XY froxels and reduce allocations along the depth axis.
    scene.eevee.volumetric_samples = 32
    scene.eevee.shadow_resolution_scale = 0.6
    for obj in scene.objects:
        if obj.type == "LIGHT" and obj.data.type == "POINT" and obj.data.use_shadow:
            obj.data.shadow_maximum_resolution = max(obj.data.shadow_maximum_resolution, 0.035)

    camera.data.sensor_fit = "HORIZONTAL"
    camera.data.lens = 67.0
    camera.data.shift_x = 0.038
    camera.data.shift_y = 0.096
    camera.rotation_euler.x += radians(1.7)
    bpy.context.view_layer.update()
    frame = frustum(scene, camera)
    fit_wordmark(scene, frame)
    fit_storm(scene, old_camera, old_frame, frame)
    fit_foreground(scene, frame)

    for names in [("01", "03"), ("09",)]:
        objects = [obj for collection in bpy.data.collections if collection.name[:2] in names
                   for obj in collection.objects if obj.type in {"MESH", "CURVE"}]
        print(f"Projected {names}: {tuple(round(v,3) for v in projected_bounds(scene, objects))}", flush=True)


def render(scene, output):
    pending = output.with_name(output.stem + ".pending.png")
    scene.render.filepath = str(pending)
    query = ["nvidia-smi", "--query-gpu=memory.used,memory.free",
             "--format=csv,noheader,nounits"]
    readings = []
    stop = threading.Event()

    def sample():
        while not stop.is_set():
            result = subprocess.run(query, capture_output=True, text=True, timeout=5, check=True)
            readings.append(tuple(int(value) for value in result.stdout.splitlines()[0].split(",")))
            stop.wait(0.25)

    gpu.init()
    renderer = gpu.platform.renderer_get()
    print(f"GPU: {renderer} | {gpu.platform.backend_type_get()}", flush=True)
    if "GTX 1070" not in renderer:
        raise RuntimeError(f"Expected the GTX 1070 renderer, got {renderer}")
    print(f"{scene.render.engine} | {scene.render.resolution_x}×{scene.render.resolution_y} | "
          f"{scene.eevee.taa_render_samples} samples | "
          f"{scene.eevee.volumetric_tile_size}px volume tiles", flush=True)
    monitor = threading.Thread(target=sample, daemon=True)
    monitor.start()
    start = time.perf_counter()
    try:
        if "FINISHED" not in bpy.ops.render.render(write_still=True):
            raise RuntimeError("Blender did not finish rendering")
        with pending.open("rb") as file:
            if file.read(8) != b"\x89PNG\r\n\x1a\n":
                raise RuntimeError("Render output is not a PNG")
        pending.replace(output)
        print(f"Rendered {output} in {time.perf_counter()-start:.2f}s", flush=True)
    finally:
        stop.set()
        monitor.join()
        if readings:
            print(f"GPU VRAM in MiB: start used/free {readings[0]}, "
                  f"peak used {max(used for used, _ in readings)}, "
                  f"lowest free {min(free for _, free in readings)} "
                  f"({len(readings)} samples)", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--preview", action="store_true")
    mode.add_argument("--save", action="store_true")
    mode.add_argument("--render", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    scene = bpy.context.scene
    if args.render:
        if Path(bpy.data.filepath).resolve() != SCENE_FILE:
            raise RuntimeError(f"Open {SCENE_FILE} for the full render")
        render(scene, RAW)
        return
    if Path(bpy.data.filepath).resolve() != PROJECT / "mjolnir.blend":
        raise RuntimeError("Open the original mjolnir.blend before reframing")
    configure(scene)
    if args.preview:
        scene.render.resolution_x = 900
        scene.render.resolution_y = 1000
        scene.eevee.taa_render_samples = 24
        render(scene, PREVIEW)
    else:
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(SCENE_FILE))


if __name__ == "__main__":
    main()
