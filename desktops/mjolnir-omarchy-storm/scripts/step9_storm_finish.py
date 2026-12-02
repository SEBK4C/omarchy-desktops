import runpy

import bpy
from math import radians
from mathutils import Vector

project = '/home/seb/Projects/mjolnir'
stage = bpy.data.collections['06 · Studio and camera']
rim = stage.objects['Rim · copper bounce']
rim.location = (-4.05,-1.9,3.40)
rim.rotation_euler = (Vector((-.9,-.2,3.26))-rim.location).to_track_quat('-Z','Y').to_euler()
rim.data.energy = 120
rim.data.color = (1.0,.62,.75)
if hasattr(rim.data,'spread'):
    rim.data.spread = radians(66)

# The coral strike spills over the near lip onto the floor.
light = bpy.data.objects['03 · Coral · spill on ground']
light.location.x = .86
light.location.y = -1.73
light.data.energy = 77
light.data.shadow_soft_size = .41

runpy.run_path(project+'/step6_gpu_render.py',run_name='mjolnir_full_storm_render')
