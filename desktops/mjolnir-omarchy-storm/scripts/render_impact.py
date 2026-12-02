"""Render in the live EEVEE GPU context and report resource use."""
from pathlib import Path
import subprocess
import threading
import time

import bpy
import gpu

project = Path('/home/seb/Projects/mjolnir')
scene = bpy.context.scene
is_preview = globals().pop('impact_preview', False)
percentage = 56 if is_preview else 100
samples = 26 if is_preview else 64
output = project/('mjolnir_impact_preview.png' if is_preview else 'mjolnir_render.png')
draft = output.with_name(output.stem+'.pending.png')
readings = []
stop = threading.Event()


def sample_memory():
    query = ['/usr/bin/nvidia-smi', '--query-gpu=memory.used,memory.free',
             '--format=csv,noheader,nounits']
    while not stop.is_set():
        result = subprocess.run(query, capture_output=True, text=True, timeout=5)
        if result.returncode == 0:
            try:
                readings.append(tuple(int(v) for v in result.stdout.splitlines()[0].split(',')))
            except (ValueError, IndexError):
                pass
        stop.wait(.32)


scene.render.resolution_percentage = percentage
scene.render.filepath = str(draft)
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGB'
scene.render.image_settings.color_depth = '8'
scene.eevee.taa_render_samples = samples
scene.render.use_persistent_data = False
print(f'GPU {gpu.platform.renderer_get()} | {gpu.platform.backend_type_get()}')
print(f'{scene.render.engine} | {1920*percentage//100}x{1080*percentage//100} | {samples} render samples')
print(f'Volume tile {scene.eevee.volumetric_tile_size}px | {scene.eevee.volumetric_samples} depth samples | '
      f'{scene.eevee.volumetric_shadow_samples} shadow samples')
worker = threading.Thread(target=sample_memory, daemon=True)
worker.start()
started = time.perf_counter()
try:
    result = bpy.ops.render.render(write_still=True)
    elapsed = time.perf_counter()-started
    if 'FINISHED' not in result or not draft.is_file() or draft.stat().st_size == 0:
        raise RuntimeError(f'Render returned {result} and did not produce {draft}')
    with draft.open('rb') as png:
        assert png.read(8) == b'\x89PNG\r\n\x1a\n'
    draft.replace(output)
    print(f'Rendered {output} in {elapsed:.2f} seconds')
finally:
    stop.set()
    worker.join(timeout=5)
    if readings:
        print(f'GPU memory: lowest free {min(free for _,free in readings)} MiB, '
              f'peak used {max(used for used,_ in readings)} MiB across {len(readings)} samples')
    scene.render.resolution_percentage = 100
    scene.render.filepath = '//mjolnir_render.png'
    scene.eevee.taa_render_samples = 64
if not is_preview:
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == 'VIEW_3D' and area.spaces.active.region_3d.view_perspective == 'CAMERA':
                area.spaces.active.shading.type = 'RENDERED'
    bpy.ops.wm.save_as_mainfile(filepath=str(project/'mjolnir.blend'))
