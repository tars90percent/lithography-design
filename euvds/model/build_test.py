"""Quick partial build used to test modules as they are written.
Usage: blender -b --python-exit-code 1 -P euvds/model/build_test.py -- <module> [<module> ...]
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

bpy.ops.wm.read_factory_settings(use_empty=True)
C = {k: L.collection(n) for k, n in (("source", "01_SourceVessel"), ("subfab", "02_DriveLaser_Subfab"),
                                     ("illum", "03_Illuminator"), ("pob", "04_ProjectionOpticsBox"),
                                     ("reticle", "05_ReticleStage"), ("wafer", "06_WaferStage"),
                                     ("handlers", "07_Handlers"), ("frames", "08_Frames"),
                                     ("support", "09_SupportSystems"), ("enclosure", "00_Enclosure"),
                                     ("beams", "10_OpticalPath"), ("env", "11_Environment"),
                                     ("front", "FRONT_HALVES"), ("encut", "ENCLOSURE_CUT"))}
M = mats.make()
mods = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
for name in mods:
    mod = importlib.import_module("euvds.model.part_" + name)
    mod.build(C, M)
    print("OK", name)
tris = 0
for ob in bpy.data.objects:
    if ob.type == "MESH":
        ob.data.calc_loop_triangles()
        tris += len(ob.data.loop_triangles)
print("objects", len(bpy.data.objects), "tris", tris, "tagged", len(L.REGISTER))
