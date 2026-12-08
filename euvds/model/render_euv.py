"""Render the named views of the saved model with Cycles (CPU).

    blender -b euvds/model/euv_lithography_scanner.blend -P euvds/model/render_euv.py -- cutaway_side optics_side
    options: --scale 0.5  --samples 8  --outdir euvds/model/renders

For every view a JSON file with the projected label anchors is written next to
the image; annotate.py draws the labels on the image.
"""
import argparse
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(os.path.dirname(HERE))
if PROJECT not in sys.path:
    sys.path.insert(0, PROJECT)

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

from euvds.model import views as V


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("views", nargs="*", default=list(V.VIEWS))
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--samples", type=int, default=0)
    ap.add_argument("--outdir", default=os.path.join(HERE, "renders"))
    ap.add_argument("--anchors-only", action="store_true", help="rewrite the label anchors without rendering")
    a = ap.parse_args(argv)
    scene = bpy.context.scene
    os.makedirs(a.outdir, exist_ok=True)
    for name in a.views:
        cfg = V.VIEWS[name]
        scene.camera = bpy.data.objects[cfg["camera"]]
        scene.render.resolution_x = int(cfg["res"][0] * a.scale)
        scene.render.resolution_y = int(cfg["res"][1] * a.scale)
        scene.render.resolution_percentage = 100
        scene.cycles.samples = a.samples or cfg["samples"]
        scene.view_settings.view_transform = "Standard"
        scene.view_settings.exposure = -1.0 if name == "confidence" else 0.0
        for vl in scene.view_layers:
            vl.use = (vl.name == cfg["layer"])
        scene.render.filepath = os.path.join(a.outdir, name + ".png")
        t0 = time.time()
        if not a.anchors_only:
            bpy.ops.render.render(layer=cfg["layer"], write_still=True)
        anchors = []
        for lab in cfg["labels"]:
            text, p, conf = lab[:3]
            co = world_to_camera_view(scene, scene.camera, Vector(p))
            rec = {"text": text, "confidence": conf, "x": co.x, "y": 1.0 - co.y}
            if len(lab) > 3:
                rec["pos"] = list(lab[3])
            anchors.append(rec)
        with open(os.path.join(a.outdir, name + "_anchors.json"), "w", encoding="utf-8") as f:
            json.dump({"width": scene.render.resolution_x, "height": scene.render.resolution_y,
                       "legend": bool(cfg.get("legend")), "suffix": bool(cfg.get("suffix")),
                       "anchors": anchors}, f, indent=1)
        print("RENDERED", name, "%.1f s" % (time.time() - t0))


main()
