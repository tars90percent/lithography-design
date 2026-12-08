"""Draw the labels of views.py on the rendered images.

    python3 euvds/model/annotate.py [view ...] [--dir euvds/model/renders]

Reads <view>.png and <view>_anchors.json (written by render_euv.py) and writes
<view>_annotated.png.  Dot and stripe colours show the confidence of the
labelled part: green high, yellow medium, orange low, magenta speculative.
"""
import argparse
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(os.path.dirname(HERE))
if PROJECT not in sys.path:
    sys.path.insert(0, PROJECT)

from euvds.model import views as V  # noqa: E402

CONF_RGB = {"high": (26, 178, 64), "medium": (242, 204, 26), "low": (242, 107, 13), "speculative": (217, 26, 153)}
CONF_LONG = {"high": "high - documented fact or direct consequence",
             "medium": "medium - function documented, size and place estimated",
             "low": "low - largely my own construction",
             "speculative": "speculative - invented filler"}
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
INK = (20, 24, 30, 255)


def spread(ys, top, bottom, gap):
    """Keep the order of ys, clamp to [top, bottom] and enforce a minimum gap."""
    out = [min(max(y, top), bottom) for y in ys]
    for k in range(1, len(out)):
        if out[k] < out[k - 1] + gap:
            out[k] = out[k - 1] + gap
    if out and out[-1] > bottom:
        out[-1] = bottom
        for k in range(len(out) - 2, -1, -1):
            if out[k] > out[k + 1] - gap:
                out[k] = out[k + 1] - gap
    return out


def draw_view(name, d):
    cfg = V.VIEWS[name]
    with open(os.path.join(d, name + "_anchors.json"), encoding="utf-8") as f:
        meta = json.load(f)
    W, H = meta["width"], meta["height"]
    base = Image.open(os.path.join(d, name + ".png")).convert("RGBA")
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(ov)
    fs = max(11, round(W / 125))
    font = ImageFont.truetype(FONT, fs)
    bold = ImageFont.truetype(FONT_B, fs + 1)
    pad = max(3, fs // 4)
    gap = fs + 2 * pad + 5
    title_h = fs + 14

    # ------------------------------------------------------------ collect and place the labels
    items = []
    for a in meta["anchors"]:
        text = a["text"] + ("  [" + a["confidence"] + "]" if meta.get("suffix") else "")
        it = dict(text=text, conf=a["confidence"], ax=a["x"] * W, ay=a["y"] * H)
        if len(a.get("pos", ())) == 2:
            it["pos"] = (a["pos"][0] * W, a["pos"][1] * H)
        items.append(it)
    xl, xr = cfg.get("cols", (0.13, 0.87))
    top = title_h + 10 + gap / 2
    bottom = H - 50 - (8 * fs + 30 if meta.get("legend") else 0)
    left = sorted([it for it in items if "pos" not in it and it["ax"] < W / 2], key=lambda i: i["ay"])
    right = sorted([it for it in items if "pos" not in it and it["ax"] >= W / 2], key=lambda i: i["ay"])
    for group, xe, align in ((left, xl * W, "right"), (right, xr * W, "left")):
        for it, y in zip(group, spread([it["ay"] for it in group], top, bottom, gap)):
            it.update(xe=xe, y=y, align=align)
    for it in items:
        bw, bh = font.getlength(it["text"]) + 2 * pad + 5, fs + 2 * pad + 2
        if "pos" in it:
            x0, y0 = it["pos"]
        elif it["align"] == "right":
            x0, y0 = it["xe"] - bw, it["y"] - bh / 2
        else:
            x0, y0 = it["xe"], it["y"] - bh / 2
        if x0 < 4:
            x0 = 4
        if x0 + bw > W - 4:
            x0 = W - 4 - bw
        it["box"] = (x0, y0, x0 + bw, y0 + bh)

    # ------------------------------------------------------------ leaders, boxes, dots
    r = max(3, fs // 4)
    for it in items:
        x0, y0, x1, y1 = it["box"]
        cx = min(max(it["ax"], x0), x1)
        cy = min(max(it["ay"], y0), y1)
        dr.line([(it["ax"], it["ay"]), (cx, cy)], fill=(30, 34, 40, 255), width=max(1, fs // 10))
    for it in items:
        x0, y0, x1, y1 = it["box"]
        dr.rectangle(it["box"], fill=(255, 255, 255, 228), outline=(30, 34, 40, 255))
        dr.rectangle((x0, y0, x0 + 4, y1), fill=CONF_RGB[it["conf"]] + (255,))
        dr.text((x0 + 4 + pad, y0 + pad - 1), it["text"], font=font, fill=INK)
    for it in items:
        ax, ay = it["ax"], it["ay"]
        dr.ellipse((ax - r - 1, ay - r - 1, ax + r + 1, ay + r + 1), fill=(255, 255, 255, 255))
        dr.ellipse((ax - r, ay - r, ax + r, ay + r), fill=CONF_RGB[it["conf"]] + (255,))

    # ------------------------------------------------------------ title bar
    dr.rectangle((0, 0, W, title_h), fill=(255, 255, 255, 220))
    dr.text((10, 5), cfg.get("title", name), font=bold, fill=INK)

    # ------------------------------------------------------------ legends
    if meta.get("legend"):
        x0, y0 = 12, H - (8 * fs + 30)
        bw = max(font.getlength(s) for s in CONF_LONG.values()) + 6 * fs
        dr.rectangle((x0, y0, x0 + bw, H - 10), fill=(255, 255, 255, 235), outline=(30, 34, 40, 255))
        dr.text((x0 + 10, y0 + 6), "CONFIDENCE OF THE LABELLED PART", font=bold, fill=INK)
        for k, (key, text) in enumerate(CONF_LONG.items()):
            yy = y0 + 12 + (k + 1) * (fs + 9)
            dr.rectangle((x0 + 10, yy + 2, x0 + 10 + fs, yy + 2 + fs), fill=CONF_RGB[key] + (255,))
            dr.text((x0 + 14 + fs, yy), text, font=font, fill=INK)
    keys = ("high", "medium", "low", "speculative")
    head = "confidence of the label:"
    total = font.getlength(head) + 10 + sum(font.getlength(k) + fs + 19 for k in keys)
    y = H - fs - 16
    x = W - 12 - total
    dr.rectangle((x - 8, y - 6, W - 6, y + fs + 8), fill=(255, 255, 255, 228), outline=(30, 34, 40, 255))
    dr.text((x, y), head, font=font, fill=INK)
    x += font.getlength(head) + 10
    for key in keys:
        dr.ellipse((x, y + 2, x + fs, y + 2 + fs), fill=CONF_RGB[key] + (255,), outline=(30, 34, 40, 255))
        x += fs + 5
        dr.text((x, y), key, font=font, fill=INK)
        x += font.getlength(key) + 14

    out = Image.alpha_composite(base, ov).convert("RGB")
    path = os.path.join(d, name + "_annotated.png")
    out.save(path)
    print("wrote", path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("views", nargs="*", default=list(V.VIEWS))
    ap.add_argument("--dir", default=os.path.join(HERE, "renders"))
    a = ap.parse_args()
    for name in a.views:
        draw_view(name, a.dir)


if __name__ == "__main__":
    main()
