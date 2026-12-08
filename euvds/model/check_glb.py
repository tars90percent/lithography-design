"""Sanity check of the exported GLB: header, node count and confidence extras."""
import json
import os
import struct

P = os.path.join(os.path.dirname(os.path.abspath(__file__)), "euv_lithography_scanner.glb")
with open(P, "rb") as f:
    magic, ver, length = struct.unpack("<4sII", f.read(12))
    clen, ctype = struct.unpack("<I4s", f.read(8))
    js = json.loads(f.read(clen))
nodes = js.get("nodes", [])
conf = {}
for n in nodes:
    c = n.get("extras", {}).get("confidence")
    if c:
        conf[c] = conf.get(c, 0) + 1
names = [n.get("name") for n in nodes]
print("GLB", magic, ver, length, "nodes", len(nodes), "meshes", len(js.get("meshes", [])),
      "materials", len(js.get("materials", [])), "with_confidence", sum(conf.values()), conf)
print("GLB has lettering mesh:", "ENC_Label_Main" in names, "| has reticle:", "RS_Reticle" in names)
