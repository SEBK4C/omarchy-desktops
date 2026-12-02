"""Render 4K (3840x2160) in the live EEVEE GPU context safely within GTX 1070 VRAM."""
from pathlib import Path
import subprocess
import threading
import time
import bpy
import gpu

project = Path("/home/seb/Projects/mjolnir")
scene = bpy.context.scene
output = project / "mjolnir_4k.png"
draft = output.with_name(output.stem + ".pending.png")

# Temporarily switch 3D viewports to SOLID to free VRAM for the 4K EEVEE framebuffer
prev_shading = []
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            prev_shading.append((area, area.spaces.active.shading.type))
            area.spaces.active.shading.type = "SOLID"

readings = []
stop = threading.Event()


def sample_memory():
    query = ["/usr/bin/nvidia-smi", "--query-gpu=memory.used,memory.free",
             "--format=csv,noheader,nounits"]
    while not stop.is_set():
        res = subprocess.run(query, capture_output=True, text=True, timeout=5)
        if res.returncode == 0:
            try:
                readings.append(tuple(int(v) for v in res.stdout.splitlines()[0].split(",")))
            except (ValueError, IndexError):
                pass
        stop.wait(0.35)


scene.render.resolution_x = 3840
scene.render.resolution_y = 2160
scene.render.resolution_percentage = 100
scene.render.filepath = str(draft)
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.render.image_settings.color_depth = "8"
scene.render.image_settings.compression = 15
scene.eevee.taa_render_samples = 64
scene.eevee.volumetric_tile_size = "16"
scene.render.use_persistent_data = False

# Embed PNG metadata attribution directly from Blender too
scene.render.use_stamp_note = False
scene.render.metadata_input = "SCENE"

print(f"GPU: {gpu.platform.renderer_get()} | {gpu.platform.backend_type_get()}")
print(f"Engine: {scene.render.engine} | {scene.render.resolution_x}x{scene.render.resolution_y} | {scene.eevee.taa_render_samples} samples | vol tile {scene.eevee.volumetric_tile_size}px")

worker = threading.Thread(target=sample_memory, daemon=True)
worker.start()
started = time.perf_counter()
try:
    result = bpy.ops.render.render(write_still=True)
    elapsed = time.perf_counter() - started
    if "FINISHED" not in result or not draft.is_file() or draft.stat().st_size == 0:
        raise RuntimeError(f"Render failed: {result}")
    with draft.open("rb") as f:
        assert f.read(8) == b"\x89PNG\r\n\x1a\n"
    draft.replace(output)
    print(f"Rendered 4K: {output} ({output.stat().st_size / (1024*1024):.2f} MiB) in {elapsed:.2f}s")
finally:
    stop.set()
    worker.join(timeout=5)
    if readings:
        print(f"GPU VRAM: lowest free {min(f for _, f in readings)} MiB, peak used {max(u for u, _ in readings)} MiB ({len(readings)} samples)")
    for area, stype in prev_shading:
        try:
            area.spaces.active.shading.type = stype
        except Exception:
            pass
    scene.render.filepath = "//mjolnir_4k.png"
    bpy.ops.wm.save_as_mainfile(filepath=str(project / "mjolnir.blend"))
