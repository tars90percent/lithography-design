"""Build the complete EUV lithography machine model.

    blender -b --python-exit-code 1 -P euvds/model/build_euv.py [-- --out DIR]

Writes euv_lithography_scanner.blend, uncertainty_register.csv and
register_summary.json into DIR (default: next to this script)."""
import argparse
import csv
import importlib
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(os.path.dirname(HERE))
if PROJECT not in sys.path:
    sys.path.insert(0, PROJECT)

import bpy
from mathutils import Vector

from euvds.model import euvlib as L
from euvds.model import mats
from euvds.model import views as V

_ap = argparse.ArgumentParser()
_ap.add_argument("--out", default=HERE, help="output directory (default: this directory)")
OUT = _ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []).out
BLEND = os.path.join(OUT, "euv_lithography_scanner.blend")

COLLECTIONS = (("enclosure", "00_Enclosure"), ("source", "01_SourceVessel"), ("subfab", "02_DriveLaser_Subfab"),
               ("illum", "03_Illuminator"), ("pob", "04_ProjectionOpticsBox"), ("reticle", "05_ReticleStage"),
               ("wafer", "06_WaferStage"), ("handlers", "07_Handlers"), ("frames", "08_Frames"),
               ("support", "09_SupportSystems"), ("beams", "10_OpticalPath"), ("env", "11_Environment"),
               ("front", "FRONT_HALVES"), ("encut", "ENCLOSURE_CUT"))
MODULES = ("subfab", "source", "illuminator", "pob", "reticle", "wafer", "handlers", "frames", "support",
           "enclosure", "beams")
FLOOR_COLL = "11a_CleanroomFloor"
CUT = ("FRONT_HALVES", "ENCLOSURE_CUT", "07_Handlers")
OPTICS_KEEP = ("01_SourceVessel", "02_DriveLaser_Subfab", "03_Illuminator", "04_ProjectionOpticsBox",
               "05_ReticleStage", "06_WaferStage", "10_OpticalPath", "CAMERAS", "LIGHTS")


def find_lc(lc, name):
    if lc.collection.name == name:
        return lc
    for ch in lc.children:
        r = find_lc(ch, name)
        if r is not None:
            return r
    return None


def confidence_material():
    m = bpy.data.materials.new("Confidence_Heatmap")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    oi = nt.nodes.new("ShaderNodeObjectInfo")
    nt.links.new(oi.outputs["Color"], b.inputs["Base Color"])
    nt.links.new(oi.outputs["Color"], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 0.2
    b.inputs["Roughness"].default_value = 0.7
    m.diffuse_color = (0.8, 0.8, 0.8, 1.0)
    return m


def set_layers(scene):
    scene.view_layers[0].name = "Full"
    for nm in ("Cutaway", "Optics", "Confidence", "Subfab"):
        scene.view_layers.new(nm)
    for vl in scene.view_layers:
        root = vl.layer_collection
        if vl.name in ("Cutaway", "Confidence"):
            for n in CUT:
                find_lc(root, n).exclude = True
        elif vl.name == "Optics":
            for ch in root.children:
                ch.exclude = ch.collection.name not in OPTICS_KEEP
        elif vl.name == "Subfab":
            for n in CUT + (FLOOR_COLL,):
                find_lc(root, n).exclude = True
    scene.view_layers["Confidence"].material_override = confidence_material()


def add_camera(coll, name, kind, val, loc, target):
    cd = bpy.data.cameras.new(name)
    cd.type = kind
    if kind == "PERSP":
        cd.lens = val
    else:
        cd.ortho_scale = val
    cd.clip_start = 0.1
    cd.clip_end = 200.0
    ob = bpy.data.objects.new(name, cd)
    coll.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return ob


def add_light(coll, name, kind, loc, target, energy, **kw):
    ld = bpy.data.lights.new(name, kind)
    ld.energy = energy
    for k, v in kw.items():
        setattr(ld, k, v)
    ob = bpy.data.objects.new(name, ld)
    coll.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return ob


def write_register():
    rows = []
    for name in L.REGISTER:
        ob = bpy.data.objects.get(name)
        if ob is None:
            continue
        rows.append([ob.name, ", ".join(c.name for c in ob.users_collection), ob.get("subsystem", ""),
                     ob.get("confidence", ""), ob.get("description", ""), ob.get("uncertainty_note", ""),
                     ob.get("basis", "")])
    with open(os.path.join(OUT, "uncertainty_register.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["object", "collection", "subsystem", "confidence", "description", "uncertainty_note", "basis"])
        w.writerows(rows)
    conf = {}
    subs = {}
    for r in rows:
        conf[r[3]] = conf.get(r[3], 0) + 1
        subs.setdefault(r[2], {})
        subs[r[2]][r[3]] = subs[r[2]].get(r[3], 0) + 1
    summary = {"objects": len(rows), "by_confidence": conf, "by_subsystem": subs}
    with open(os.path.join(OUT, "register_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=1, sort_keys=True)
    return summary


README = """EUV LITHOGRAPHY SCANNER - SCHEMATIC MODEL
=========================================
A procedural model of an EUV lithography machine of the ASML TWINSCAN NXE class
(0.33 NA, NXE:3800E used as the reference).  It is NOT a product model and it is
not based on manufacturer drawings.  Units: metres.  Z up.  The front (wafer
load ports) faces -Y.  The optical path lies in the XZ plane at y = 0.

Confidence (custom property "confidence" on every object, also the object colour)
  high        published / documented fact, or a direct consequence of one
  medium      the part or function is documented, its size and place are estimated
  low         plausible, but the geometry is largely my own construction
  speculative invented filler: pipes, cables, mounts, cabinets, enclosure styling
Custom properties: subsystem, confidence, uncertainty_note, basis, description.
uncertainty_register.csv lists the same data for every object.

View layers
  Full        everything (exterior)
  Cutaway     front halves of the vacuum vessels, front/left/roof enclosure
              panels and the wafer handlers are hidden
  Optics      only the vacuum modules and the optical path
  Confidence  Cutaway with the "Confidence_Heatmap" material override
              (green high, yellow medium, orange low, magenta speculative)
  Subfab      Cutaway without the clean-room floor slab

Cameras: CAM_Exterior_34, CAM_Cutaway_Side, CAM_Optics_Side, CAM_Cutaway_34, CAM_Subfab.
Beams: 13.5 nm EUV light is drawn violet, the 10.6 um CO2 drive laser red.  Both
are invisible in reality and the rays are drawn far thicker than the real beams.

Rebuild:  blender -b -P build_euv.py     (scripts in the same folder)
"""


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = "EUV_Scanner"
    scene["model"] = "EUV lithography scanner - schematic model of an NXE-class 0.33 NA tool"

    C = {k: L.collection(n) for k, n in COLLECTIONS}
    M = mats.make()
    for name in MODULES:
        importlib.import_module("euvds.model.part_" + name).build(C, M)
        print("built", name)

    # the clean-room floor slab gets its own collection so the sub-fab view can hide it
    floor = bpy.data.collections.new(FLOOR_COLL)
    C["env"].children.link(floor)
    ob = bpy.data.objects["ENV_Cleanroom_FloorSlab"]
    for c in list(ob.users_collection):
        c.objects.unlink(ob)
    floor.objects.link(ob)

    cams = L.collection("CAMERAS")
    lights = L.collection("LIGHTS")
    for name, (kind, val, loc, target) in V.CAMERAS.items():
        add_camera(cams, name, kind, val, loc, target)
    scene.camera = bpy.data.objects["CAM_Exterior_34"]
    add_light(lights, "LIGHT_Sun", "SUN", (-8.0, -9.0, 10.0), (-1.2, -0.4, 2.0), 2.2, angle=math.radians(8.0))
    add_light(lights, "LIGHT_Subfab", "AREA", (-5.5, -2.6, -0.45), (-5.3, 0.3, -1.6), 60.0, size=2.5)

    world = bpy.data.worlds.new("World")
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.80, 0.84, 0.90, 1.0)
    bg.inputs[1].default_value = 0.55
    scene.world = world

    scene.render.engine = "CYCLES"
    cy = scene.cycles
    cy.device = "CPU"
    cy.samples = 32
    cy.use_adaptive_sampling = True
    cy.adaptive_threshold = 0.03
    cy.use_denoising = True
    cy.denoiser = "OPENIMAGEDENOISE"
    cy.max_bounces = 6
    cy.transparent_max_bounces = 24
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 2
    scene.render.resolution_x, scene.render.resolution_y = 1600, 900
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"

    set_layers(scene)
    t = bpy.data.texts.new("README_MODEL")
    t.write(README)

    untagged = [o.name for o in bpy.data.objects
                if o.type not in ("CAMERA", "LIGHT") and "confidence" not in o.keys()]
    assert not untagged, untagged
    os.makedirs(OUT, exist_ok=True)
    summary = write_register()
    print("register", json.dumps(summary["by_confidence"]), "objects", summary["objects"])
    bpy.ops.wm.save_as_mainfile(filepath=BLEND, compress=True)
    print("saved", BLEND)


main()
