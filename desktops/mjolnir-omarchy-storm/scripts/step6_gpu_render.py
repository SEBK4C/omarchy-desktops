import time
from pathlib import Path

import bpy
import gpu

project = Path('/home/seb/Projects/mjolnir')
scene = bpy.context.scene
is_preview = globals().pop('mjolnir_preview', False)
percentage = 50 if is_preview else 100
samples = 28 if is_preview else 80
output = project/('mjolnir_preview.png' if is_preview else 'mjolnir_render.png')
scene.render.engine = 'BLENDER_EEVEE'
scene.render.resolution_x = 1920
scene.render.resolution_y = 1080
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGB'
scene.render.image_settings.color_depth = '8'
if hasattr(scene.eevee,'taa_render_samples'):
    scene.eevee.taa_render_samples = samples

if hasattr(scene,'compositing_node_group'):
    tree = bpy.data.node_groups.get('Mjolnir · subtle electrical bloom')
    if tree is None:
        tree = bpy.data.node_groups.new('Mjolnir · subtle electrical bloom','CompositorNodeTree')
        tree.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
        layers = tree.nodes.new('CompositorNodeRLayers')
        layers.location = (-400,100)
        glare = tree.nodes.new('CompositorNodeGlare')
        glare.location = (-135,100)
        if 'Type' in glare.inputs:
            glare.inputs['Type'].default_value = 'Fog Glow'
            glare.inputs['Threshold'].default_value = 1.65
            glare.inputs['Strength'].default_value = .43
            glare.inputs['Size'].default_value = .30
        elif hasattr(glare,'glare_type'):
            glare.glare_type = 'FOG_GLOW'
        composed = tree.nodes.new('NodeGroupOutput')
        composed.location = (155,100)
        tree.links.new(layers.outputs['Image'],glare.inputs['Image'])
        tree.links.new(glare.outputs['Image'],composed.inputs['Image'])
    scene.compositing_node_group = tree

scene.render.resolution_percentage = percentage
scene.render.filepath = str(output)
print(f'GPU {gpu.platform.backend_type_get()} | {gpu.platform.renderer_get()}')
print(f'{scene.render.engine} | {1920*percentage//100}x{1080*percentage//100} | {samples} samples')
started = time.perf_counter()
try:
    result = bpy.ops.render.render(write_still=True)
    elapsed = time.perf_counter()-started
    if 'FINISHED' not in result or not output.is_file() or output.stat().st_size == 0:
        raise RuntimeError(f'Render returned {result} and did not produce {output}')
    print(f'Rendered {output} in {elapsed:.2f} seconds')
finally:
    scene.render.resolution_percentage = 100
    scene.render.filepath = '//mjolnir_render.png'
    if hasattr(scene.eevee,'taa_render_samples'):
        scene.eevee.taa_render_samples = 80
if not is_preview:
    bpy.ops.wm.save_as_mainfile(filepath=str(project/'mjolnir.blend'))
