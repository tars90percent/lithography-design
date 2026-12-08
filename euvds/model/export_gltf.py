"""Export the model to glTF binary (GLB); the confidence metadata travels as extras.

    blender -b euvds/model/euv_lithography_scanner.blend -P euvds/model/export_gltf.py [-- --out DIR]

The lettering is a font object in the .blend; it is replaced by a mesh copy
here (in memory only, the .blend is not saved again).
"""
import argparse
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
_ap = argparse.ArgumentParser()
_ap.add_argument("--out", default=HERE, help="output directory (default: this directory)")
OUT = os.path.join(_ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []).out,
                   "euv_lithography_scanner.glb")


def font_to_mesh():
    for ob in [o for o in bpy.data.objects if o.type == "FONT"]:
        dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
        new = bpy.data.objects.new(ob.name + "_Mesh", me)
        for c in ob.users_collection:
            c.objects.link(new)
        new.matrix_world = ob.matrix_world.copy()
        for k in ob.keys():
            new[k] = ob[k]
        new.color = ob.color
        name = ob.name
        bpy.data.objects.remove(ob)
        new.name = name


def main():
    font_to_mesh()
    bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB", export_extras=True, export_apply=True,
                              export_cameras=False, export_lights=False, export_yup=True,
                              export_animations=False)
    print("exported", OUT, os.path.getsize(OUT), "bytes")


main()
