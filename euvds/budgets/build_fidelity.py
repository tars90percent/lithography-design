"""Bounding boxes of every register object, read from the exported GLB (no Blender needed).

Writes fidelity_boxes.csv (default: next to this script): the world-space box (Blender axes,
metres) and the local box of every mesh node, joined to the subsystem and confidence of the
uncertainty register of the model.

    python3 euvds/budgets/build_fidelity.py [--out FILE] [--model DIR]
"""
import argparse
import csv
import json
import os
import struct

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL_DIR = os.path.join(os.path.dirname(HERE), "model")
OUT = os.path.join(HERE, "fidelity_boxes.csv")
EXCLUDE_MACHINE = ("Environment", "Optical path", "Drive laser (sub-fab)")


def quat_to_mat(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def node_matrix(n):
    if "matrix" in n:
        return np.array(n["matrix"], dtype=float).reshape(4, 4).T
    M = np.eye(4)
    R = quat_to_mat(n["rotation"]) if "rotation" in n else np.eye(3)
    M[:3, :3] = R * np.array(n.get("scale", [1.0, 1.0, 1.0]))[None, :]
    if "translation" in n:
        M[:3, 3] = n["translation"]
    return M


def world_matrices(js):
    nodes = js["nodes"]
    out = {}

    def walk(i, parent):
        M = parent @ node_matrix(nodes[i])
        out[i] = M
        for ch in nodes[i].get("children", []):
            walk(ch, M)

    for sc in js["scenes"]:
        for r in sc["nodes"]:
            walk(r, np.eye(4))
    return out


def positions(js, bin_, acc_index):
    acc = js["accessors"][acc_index]
    bv = js["bufferViews"][acc["bufferView"]]
    off = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    stride = bv.get("byteStride", 12)
    if stride == 12:
        return np.frombuffer(bin_, dtype="<f4", count=acc["count"] * 3, offset=off).reshape(-1, 3).astype(float)
    raw = np.frombuffer(bin_, dtype=np.uint8, count=stride * acc["count"], offset=off).reshape(acc["count"], stride)
    return raw[:, :12].copy().view("<f4").reshape(-1, 3).astype(float)


def main(out=None, model=None):
    out = out or OUT
    model = model or MODEL_DIR
    with open(os.path.join(model, "euv_lithography_scanner.glb"), "rb") as f:
        magic, ver, length = struct.unpack("<4sII", f.read(12))
        clen, ctype = struct.unpack("<I4s", f.read(8))
        js = json.loads(f.read(clen))
        blen, btype = struct.unpack("<I4s", f.read(8))
        bin_ = f.read(blen)
    with open(os.path.join(model, "uncertainty_register.csv"), encoding="utf-8") as f:
        reg = {r["object"]: r for r in csv.DictReader(f)}
    Wm = world_matrices(js)
    rows = []
    for i, node in enumerate(js["nodes"]):
        if "mesh" not in node:
            continue
        M = Wm[i]
        lo, hi = np.full(3, np.inf), np.full(3, -np.inf)
        llo, lhi = np.full(3, np.inf), np.full(3, -np.inf)
        for prim in js["meshes"][node["mesh"]]["primitives"]:
            v = positions(js, bin_, prim["attributes"]["POSITION"])
            llo, lhi = np.minimum(llo, v.min(axis=0)), np.maximum(lhi, v.max(axis=0))
            w = v @ M[:3, :3].T + M[:3, 3]
            lo, hi = np.minimum(lo, w.min(axis=0)), np.maximum(hi, w.max(axis=0))
        # glTF (x, y, z) is Blender (x, z, -y): back to Blender (x, -z, y)
        r = reg.get(node["name"], {})
        rows.append([node["name"], r.get("subsystem", ""), r.get("confidence", ""),
                     lo[0], hi[0], -hi[2], -lo[2], lo[1], hi[1],
                     llo[0], lhi[0], -lhi[2], -llo[2], llo[1], lhi[1]])
    if os.path.dirname(out):
        os.makedirs(os.path.dirname(out), exist_ok=True)
    head = ["object", "subsystem", "confidence", "x0", "x1", "y0", "y1", "z0", "z1",
            "lx0", "lx1", "ly0", "ly1", "lz0", "lz1"]
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(head)
        for r in rows:
            w.writerow([r[0], r[1], r[2]] + ["%.6f" % v for v in r[3:]])
    print("wrote", out, "objects", len(rows))
    for r in rows:
        if r[0] in ("RS_Reticle", "WS_Exposure_Wafer", "SV_Collector_Mirror", "POB_M1", "POB_M2", "IL_Condenser_C0",
                    "IL_Relay_R3"):
            print("  %-22s world x %.4f..%.4f y %.4f..%.4f z %.4f..%.4f | local x %.4f..%.4f y %.4f..%.4f z %.4f..%.4f"
                  % tuple([r[0]] + r[3:]))
    lo, hi = np.full(3, np.inf), np.full(3, -np.inf)
    for r in rows:
        if r[1] not in EXCLUDE_MACHINE:
            lo = np.minimum(lo, [r[3], r[5], r[7]])
            hi = np.maximum(hi, [r[4], r[6], r[8]])
    print("machine envelope without environment, drawn beams and sub-fab laser:")
    print("  x %.3f..%.3f (%.3f)  y %.3f..%.3f (%.3f)  z %.3f..%.3f (%.3f)" % (
        lo[0], hi[0], hi[0] - lo[0], lo[1], hi[1], hi[1] - lo[1], lo[2], hi[2], hi[2] - lo[2]))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Bounding boxes of every register object, read from the exported GLB.")
    ap.add_argument("--out", default=OUT, help="output CSV (default: fidelity_boxes.csv next to this script)")
    ap.add_argument("--model", default=MODEL_DIR,
                    help="directory with the .glb and the uncertainty register (default: euvds/model)")
    a = ap.parse_args()
    main(a.out, a.model)
