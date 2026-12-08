"""Open the saved .blend and print what it contains (run with: blender -b euvds/model/euv_lithography_scanner.blend -P euvds/model/verify_outputs.py)."""
import bpy

objs = [o for o in bpy.data.objects if o.type not in ("CAMERA", "LIGHT")]
tris = 0
for o in objs:
    if o.type == "MESH":
        o.data.calc_loop_triangles()
        tris += len(o.data.loop_triangles)
missing = [o.name for o in objs if "confidence" not in o.keys()]
print("VERIFY objects", len(objs), "tris", tris, "untagged", len(missing), "fonts",
      len([o for o in objs if o.type == "FONT"]))
print("VERIFY view_layers", [v.name for v in bpy.context.scene.view_layers], "cameras",
      sorted(c.name for c in bpy.data.cameras), "texts", [t.name for t in bpy.data.texts])
for vl in bpy.context.scene.view_layers:
    print("VERIFY layer", vl.name, "override", vl.material_override.name if vl.material_override else None,
          "excluded", sorted(c.collection.name for c in vl.layer_collection.children if c.exclude))
