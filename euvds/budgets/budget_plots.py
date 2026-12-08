"""Figures for the error budgets (matplotlib with the Agg backend, no display needed)."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from euvds.budgets.error_budget import UNITS, fmt

BLUE = "#3b6ea5"
RED = "#c0392b"
GREEN = "#2e7d32"


def _pareto(ax, budget, res, metric, top=10):
    rows = res["ranking"].get(metric, [])[:top]
    meta = budget.metrics[metric]
    disp = meta.get("display", meta.get("units", ""))
    if not rows:
        ax.axis("off")
        return
    rows = rows[::-1]
    vals = [100.0 * r["share"] for r in rows]
    if rows[0]["s_sigma"] is not None:
        labels = ["%s %s" % (fmt(r["s_sigma"], disp), disp) for r in rows]
        xlabel = "share of variance (%), first-order"
    else:
        labels = ["r = %+.2f" % (r["corr"] or 0.0) for r in rows]
        xlabel = "squared Monte Carlo correlation (%)"
    ax.barh(range(len(rows)), vals, color=BLUE)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([r["id"] for r in rows], fontsize=8)
    xmax = max(vals) * 1.45 + 1.0
    ax.set_xlim(0, xmax)
    for i, (v, lab) in enumerate(zip(vals, labels)):
        ax.text(v + 0.012 * xmax, i, lab, va="center", fontsize=7)
    ax.set_xlabel(xlabel, fontsize=8)
    ax.set_title("contributors to " + meta.get("label", metric), fontsize=9)
    ax.grid(axis="x", alpha=0.3)
    ax.tick_params(axis="x", labelsize=8)


def _vlabel(ax, x, top, text):
    """Vertical label left of a limit line, starting just below the top of the axes.

    The bounding box of the rotated text is aligned in screen space, so ha="right"
    puts the box left of the line and va="top" puts it below the anchor."""
    ax.text(x, top * 0.985, text, color=RED, fontsize=7, rotation=90, ha="right", va="top")


def _hist(ax, budget, res, metric, samples, vline=None, vlabel=""):
    meta = budget.metrics[metric]
    disp = meta.get("display", meta.get("units", ""))
    st = res["metrics"].get(metric)
    if samples is None or st is None:
        ax.axis("off")
        return
    k = UNITS.get(disp, 1.0)
    x = np.asarray(samples, dtype=float) * k
    if not meta.get("abs_interval"):
        x = x - st["nominal"] * k
    ax.hist(x, bins=60, color=BLUE, alpha=0.85)
    top = ax.get_ylim()[1]
    if vline is not None:
        ax.axvline(vline, color=RED, ls="--", lw=1.2)
        _vlabel(ax, vline, top, vlabel)
    for r in res["requirements"]:
        if r["metric"] != metric or r["stat"] not in ("rms", "p95", "prob"):
            continue
        lim = r["limit"] * k
        for s in (-1.0, 1.0):
            ax.axvline(s * lim, color=RED, ls="--", lw=1.2)
        _vlabel(ax, lim, top, "%s = %s %s" % (r["id"], fmt(r["limit"], disp), disp))
    ax.set_xlabel("%s (%s)" % (meta.get("label", metric), disp), fontsize=8)
    ax.set_ylabel("samples", fontsize=8)
    ax.set_title("Monte Carlo distribution", fontsize=9)
    ax.tick_params(labelsize=8)


def _req_label(r, disp):
    f = r["level"] or 1
    lim = fmt(r["limit"] * f, disp)
    if r["stat"] == "rms":
        s = ("%dsigma <= %s %s" % (f, lim, disp)) if f != 1 else ("rms <= %s %s" % (lim, disp))
    elif r["stat"] == "p95":
        s = "p95 <= %s %s" % (lim, disp)
    elif r["stat"] == "prob":
        s = "P(|error| <= %s %s) >= %s" % (lim, disp, r["level"])
    elif r["stat"] == "value_p975":
        s = "p97.5 <= %s %s" % (lim, disp)
    else:
        s = "p2.5 >= %s %s" % (lim, disp)
    return "%s\n%s" % (r["id"], s)


def _requirements(ax, budget, res):
    """One bar per requirement: Monte Carlo value divided by the limit (1.0 = at the limit)."""
    rows = res["requirements"]
    if not rows:
        ax.axis("off")
        return
    items = []
    for r in rows:
        meta = budget.metrics[r["metric"]]
        disp = meta.get("display", meta.get("units", ""))
        f = r["level"] or 1
        if r["stat"] == "prob":
            items.append((r, None, "P = %.1f %%" % (100.0 * r["mc_value"]), disp))
            continue
        ratio = r["mc_value"] / r["limit"] if r["limit"] else 0.0
        txt = "%s%s %s" % (("%dsigma " % f) if f != 1 else "", fmt(r["mc_value"] * f, disp), disp)
        items.append((r, ratio, txt, disp))
    items = items[::-1]
    ratios = [it[1] for it in items if it[1] is not None]
    xmax = max([1.3] + ratios) * 1.5
    ax.axvline(1.0, color="k", ls="--", lw=1.0)
    for i, (r, ratio, txt, disp) in enumerate(items):
        ok = bool(r["pass_mc"])
        col = GREEN if ok else RED
        if ratio is None:
            ax.text(0.02 * xmax, i, txt, va="center", fontsize=7, color=col)
            continue
        ax.barh(i, ratio, color=col, alpha=0.85, height=0.5)
        ax.text(ratio + 0.02 * xmax, i, "%s  %s" % (txt, "PASS" if ok else "FAIL"),
                va="center", fontsize=7, color=col, zorder=5,
                bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.8, "alpha": 0.9})
    ax.set_yticks(range(len(items)))
    ax.set_yticklabels([_req_label(it[0], it[3]) for it in items], fontsize=7)
    ax.set_xlim(0, xmax)
    ax.set_ylim(-0.6, len(items) - 0.4)
    ax.set_xlabel("Monte Carlo value / limit (1.0 = at the limit)", fontsize=8)
    ax.set_title("requirements", fontsize=9)
    ax.grid(axis="x", alpha=0.3)
    ax.tick_params(axis="x", labelsize=8)


def _extents(ax, res):
    items = []
    for a in "xyz":
        st = res["metrics"].get("machine_extent_" + a)
        if st:
            items.append(("machine " + a, st))
    subs = {}
    for m, st in res["metrics"].items():
        if m.startswith("ext:"):
            _, s, _ = m.split(":")
            rel = (st["p975"] - st["p025"]) / st["nominal"] if st["nominal"] else 0.0
            if s not in subs or rel > subs[s][0]:
                subs[s] = (rel, st)
    items += [(s + " (widest axis)", st) for s, (_, st) in subs.items()]
    items.sort(key=lambda t: (t[1]["p975"] - t[1]["p025"]) / max(t[1]["nominal"], 1e-9))
    for i, (name, st) in enumerate(items):
        lo = 100.0 * (st["p025"] - st["nominal"]) / st["nominal"]
        hi = 100.0 * (st["p975"] - st["nominal"]) / st["nominal"]
        ax.plot([lo, hi], [i, i], color=BLUE, lw=5, solid_capstyle="butt", alpha=0.85)
        ax.plot([0.0], [i], marker="|", color="k", ms=9, mew=1.2)
    ax.set_yticks(range(len(items)))
    ax.set_yticklabels([t[0] for t in items], fontsize=8)
    ax.axvline(0.0, color="k", lw=0.6)
    ax.set_xlabel("extent relative to the drawn value (%), 5-95 % interval", fontsize=8)
    ax.set_title("how far the sizes could differ from the drawing", fontsize=9)
    ax.grid(axis="x", alpha=0.3)
    ax.tick_params(axis="x", labelsize=8)


def plot_budget(budget, res, path):
    samples = res.get("_samples", {})
    if budget.plot.get("kind") == "fidelity":
        fig, axes = plt.subplots(1, 3, figsize=(15.5, 5.4), gridspec_kw={"width_ratios": [1.45, 1.0, 1.0]})
        _extents(axes[0], res)
        _hist(axes[1], budget, res, "max_incidence", samples.get("max_incidence"), 25.0, "25 deg design limit")
        _hist(axes[2], budget, res, "collector_sr", samples.get("collector_sr"), 5.5, "5.5 sr (secondary source)")
    else:
        m = res.get("_plot_metric") or (budget.pareto_metrics() or [None])[0]
        if m is None:
            return
        fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.8), gridspec_kw={"width_ratios": [1.3, 1.0, 0.85]})
        _pareto(axes[0], budget, res, m)
        _hist(axes[1], budget, res, m, samples.get(m))
        _requirements(axes[2], budget, res)
    fig.suptitle("%s  -  %s" % (budget.name, budget.title), fontsize=10)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)
