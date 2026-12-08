"""Quick preview render of selected modules.
Usage: blender -b --python-exit-code 1 -P euvds/model/preview.py -- out.png x0 x1 z0 z1 [module ...]
Renders an orthographic side view (camera on the -Y side) with the front halves hidden.
"""
import importlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(os.path.dirname(HERE))
if PROJECT not in sys.path:
    sys.path.insert(0, PROJECT)

import bpy

from euvds.model import euvlib as L
from euvds.model import mats

argv = sys.argv[sys.argv.index("--") + 1:]
out, x0, x1, z0, z1 = argv[0], float(argv[1]), float(argv[2]), float(argv[3]), float(argv[4])
mods = argv[5:]

bpy.ops.wm.read_factory_settings(use_empty=True)
C = {k: L.collection(n) for k, n in (("source", "01_SourceVessel"), ("subfab", "02_DriveLaser_Subfab"),
                                     ("illum", "03_Illuminator"), ("pob", "04_ProjectionOpticsBox"),
                                     ("reticle", "05_ReticleStage"), ("wafer", "06_WaferStage"),
                                     ("handlers", "07_Handlers"), ("frames", "08_Frames"),
                                     ("support", "09_SupportSystems"), ("enclosure", "00_Enclosure"),
                                     ("beams", "10_OpticalPath"), ("env", "11_Environment"),
                                     ("front", "FRONT_HALVES"))}
M = mats.make()
for name in mods:
    importlib.import_module("euvds.model.part_" + name).build(C, M)

sc = bpy.context.scene
C["front"].hide_render = True
cam = bpy.data.cameras.new("PreviewCam")
cam.type = "ORTHO"
cam.ortho_scale = max(x1 - x0, (z1 - z0) * 16 / 9)
cam.clip_end = 100
ob = bpy.data.objects.new("PreviewCam", cam)
sc.collection.objects.link(ob)
ob.location = ((x0 + x1) / 2, -20, (z0 + z1) / 2)
ob.rotation_euler = (1.5707963, 0, 0)
sc.camera = ob

sun = bpy.data.lights.new("Sun", "SUN")
sun.energy = 3.0
so = bpy.data.objects.new("Sun", sun)
sc.collection.objects.link(so)
so.rotation_euler = (1.1, 0.0, 0.3)
w = bpy.data.worlds.new("World")
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.85, 0.87, 0.9, 1)
w.node_tree.nodes["Background"].inputs[1].default_value = 1.0
sc.world = w

sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = 12
sc.cycles.use_adaptive_sampling = True
sc.cycles.max_bounces = 4
sc.cycles.use_denoising = True
sc.render.resolution_x = 1280
sc.render.resolution_y = 720
sc.render.filepath = out
sc.render.image_settings.file_format = "PNG"
sc.view_settings.view_transform = "Standard"
bpy.ops.render.render(write_still=True)
print("PREVIEW_DONE", out)
