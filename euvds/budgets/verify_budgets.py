"""Self-checks of the error budgets (no Blender).  Run: python3 euvds/budgets/verify_budgets.py"""
import csv
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(os.path.dirname(HERE))
if PROJECT not in sys.path:
    sys.path.insert(0, PROJECT)
MODEL_DIR = os.path.join(os.path.dirname(HERE), "model")

from euvds.budgets import error_budget as EB  # noqa: E402
fails = []


def check(name, ok, detail=""):
    print("  %-4s %-62s %s" % ("ok" if ok else "FAIL", name, detail))
    if not ok:
        fails.append(name)


def main():
    print("optical_path: sensitivities of the trace")
    b = EB.load_budget("optical_path")
    S = b.sensitivities(b.needed_metrics())
    for k in ("IL1", "IL2", "IL3", "IL4", "IL5", "IL6"):
        s = S["beam_angle_to_pob"]["tilt_" + k]
        check("tilt of %s rotates the beam by 2.000" % k, abs(abs(s) - 2.0) < 1e-6, "%.6f" % s)
    for k in ("IL2", "IL3", "IL4", "IL5", "IL6"):
        s = max(abs(S["beam_angle_to_pob"]["dx_" + k]), abs(S["beam_angle_to_pob"]["dz_" + k]))
        check("translation of %s leaves the beam angle unchanged" % k, s < 1e-9, "%.2e" % s)
    s = S["beam_angle_to_pob"]["dz_IL1"]
    check("condenser translation changes the beam angle (diverging cone)", abs(s) > 0.5, "%.3f rad/m" % s)
    s = S["beam_angle_to_pob"]["dx_IL1"]
    check("condenser shift along the beam axis leaves the angle unchanged", abs(s) < 1e-9, "%.2e" % s)
    s = S["spot_rel"]["tilt_IL1"]
    check("condenser tilt moves the spot by about 2 x the path length", abs(s - 9.686) < 0.01, "%.3f mm/mrad" % s)

    print("optical_path: first-order model against Monte Carlo")
    res = EB.run(b, 20000, 7, None, plots=False)
    for m in ("beam_angle_to_pob", "spot_rel", "accepted_sr"):
        lin = res["metrics"][m]["linear"]["sigma"]
        mc = res["metrics"][m]["dev_sigma"]
        check("linear vs MC: %s" % m, abs(lin - mc) / mc < 0.03, "%.4g vs %.4g" % (lin, mc))
    for m, rows in res["ranking"].items():
        check("variance shares sum to 1: %s" % m, abs(sum(r["share"] for r in rows) - 1.0) < 1e-6)
    again = EB.run(b, 20000, 7, None, plots=False)
    check("same seed gives the same result", again["metrics"]["spot_rel"]["dev_sigma"] == res["metrics"]["spot_rel"]["dev_sigma"])
    other = EB.run(b, 20000, 8, None, plots=False)
    check("another seed gives a different sample", other["metrics"]["spot_rel"]["dev_sigma"] != res["metrics"]["spot_rel"]["dev_sigma"])

    print("overlay and focus")
    ov = EB.load_budget("overlay")
    link = next(c for c in ov.contributors if c.id == "ILL_TELECENTRICITY")
    check("cross-budget link uses the optical_path result",
          abs(link.effective().sigma() - res["metrics"]["beam_angle_to_pob"]["dev_sigma"]) < 1e-15,
          "%.4g rad" % link.effective().sigma())
    r2 = EB.run(ov, 20000, 7, None, plots=False)
    lin, mc = r2["metrics"]["overlay"]["linear"]["sigma"], r2["metrics"]["overlay"]["dev_sigma"]
    check("overlay: RSS equals Monte Carlo", abs(lin - mc) / mc < 0.02, "%.4g vs %.4g" % (lin, mc))
    check("overlay limit is 0.9 nm / 3", abs(ov.requirements[0].limit - 0.3e-9) < 1e-18)
    fo = EB.load_budget("focus")
    r3 = EB.run(fo, 20000, 7, None, plots=False)
    lin, mc = r3["metrics"]["focus"]["linear"]["sigma"], r3["metrics"]["focus"]["dev_sigma"]
    check("focus: RSS equals Monte Carlo", abs(lin - mc) / mc < 0.02, "%.4g vs %.4g" % (lin, mc))
    tilt = math.sin(math.radians(6.0)) / 4.0
    for c in ov.contributors:
        if c.id in ("RET_Z_POS", "RETICLE_FLATNESS"):
            check("%s: overlay sensitivity is sin(6 deg)/4" % c.id, abs(c.sensitivity["overlay"] - tilt) < 1e-4,
                  "%.4f" % c.sensitivity["overlay"])
    for c in fo.contributors:
        if c.id in ("RET_Z_POS", "RETICLE_FLATNESS"):
            check("%s: focus sensitivity is 1/16" % c.id, abs(c.sensitivity["focus"] - 0.0625) < 1e-9)

    print("register join")
    with open(os.path.join(MODEL_DIR, "uncertainty_register.csv"), encoding="utf-8") as f:
        reg = {r["object"] for r in csv.DictReader(f)}
    bad = [(name, c.id, o) for name in EB.ALL_BUDGETS for c in EB.load_budget(name).contributors
           for o in c.objects if o not in reg]
    check("every object named by a budget exists in the register", not bad, str(bad[:6]))

    print("model_fidelity")
    fid = EB.load_budget("model_fidelity")
    check("six contributors per register object plus six for the enclosure group",
          len(fid.contributors) == 6 * len(reg) + 6, "%d" % len(fid.contributors))
    r4 = EB.run(fid, 4000, 7, None, plots=False)
    for a, v in (("x", 7.640), ("y", 5.230), ("z", 5.770)):
        st = r4["metrics"]["machine_extent_" + a]
        check("nominal machine extent %s" % a, abs(st["nominal"] - v) < 1e-3, "%.3f m" % st["nominal"])
        check("interval brackets the drawn value: %s" % a, st["p025"] <= st["nominal"] <= st["p975"],
              "[%.3f, %.3f]" % (st["p025"], st["p975"]))
    check("all eight references checked", len(r4["references"]) == 8, "%d" % len(r4["references"]))
    m2 = next(r for r in r4["references"] if r["id"] == "REF-M2-DIST")
    check("M1-M2 distance matches the patent (vertex to vertex)", m2["verdict"] == "consistent" and abs(m2["z"]) < 1.0,
          "z = %.1f" % m2["z"])
    m1 = next(r for r in r4["references"] if r["id"] == "REF-M1-DIST")
    check("reticle-to-M1 distance consistent", m1["verdict"] == "consistent", "z = %.2f" % m1["z"])

    print("distributions")
    d = EB.Dist("uniform", lo=-1.0, hi=1.0)
    check("uniform sigma = width / sqrt(12)", abs(d.sigma() - 2.0 / math.sqrt(12.0)) < 1e-12)
    d = EB.Dist("triangular", lo=-1.0, mode=0.0, hi=1.0)
    check("symmetric triangular sigma = width / sqrt(24)", abs(d.sigma() - 2.0 / math.sqrt(24.0)) < 1e-12)
    d = EB.Dist("normal", sigma=1.0)
    x = d.sample(__import__("numpy").random.default_rng(1), 200000)
    check("normal sampler mean and sigma", abs(x.mean()) < 0.01 and abs(x.std() - 1.0) < 0.01)

    print("%d check(s) failed" % len(fails))
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
