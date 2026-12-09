"""Thin layout lint over snapshots: off-frame, overlapping text, too-small text. Advisory only."""
from __future__ import annotations

MIN_CONTRAST = 3.0   # WCAG large-text minimum
MIN_FONT_SIZE = 12.0
OVERLAP_FRAC = 0.15  # intersection / smaller area


def _area(b):
    return max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])


def _inter(a, b):
    return _area((max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])))


def _lum(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def contrast(fg: str, bg: str) -> float:
    a, b = sorted((_lum(fg), _lum(bg)), reverse=True)
    return (a + 0.05) / (b + 0.05)


def lint(snaps: list[dict], frame_w: float, frame_h: float, bg: str | None = None) -> list[dict]:
    found: dict = {}

    def add(kind, key, t, msg):
        found.setdefault((kind, key), {"kind": kind, "first_t": round(t, 2), "msg": msg, "count": 0})["count"] += 1

    hw, hh = frame_w / 2, frame_h / 2
    for s in snaps:
        t = s["t"]
        texts = [x for x in s["texts"] if x["text"].strip()]
        for x in texts:
            l, b, r, tp = x["bbox"]
            if l < -hw or r > hw or b < -hh or tp > hh:
                add("off_frame", x["text"], t, f"text {x['text']!r} extends outside the frame")
            cx0, cy0 = x["center"]
            for f in s.get("fills", []):          # text whose centre is on a filled shape must fit inside it
                fb = f["bbox"]
                inside = fb[0] <= cx0 <= fb[2] and fb[1] <= cy0 <= fb[3]
                if inside and (l < fb[0] - 0.02 or r > fb[2] + 0.02 or b < fb[1] - 0.02 or tp > fb[3] + 0.02):
                    add("overflow", x["text"], t, f"text {x['text']!r} spills outside the shape it sits on")
            if bg and x.get("color"):
                cx, cy = x["center"]
                behind = bg                      # page background, unless a filled shape is under the text's centre
                for f in s.get("fills", []):     # later = on top
                    if f["bbox"][0] <= cx <= f["bbox"][2] and f["bbox"][1] <= cy <= f["bbox"][3]:
                        behind = f["color"]
                if contrast(x["color"], behind) < MIN_CONTRAST:
                    add("low_contrast", x["text"], t, f"text {x['text']!r} is {x['color']} on {behind} (contrast {contrast(x['color'], behind):.1f}:1, needs >= {MIN_CONTRAST})")
            if x.get("font_size", 99) < MIN_FONT_SIZE:
                add("small_text", x["text"], t, f"text {x['text']!r} is small (font_size~{x['font_size']:.1f})")
        for i in range(len(texts)):
            for j in range(i + 1, len(texts)):
                a, b = texts[i], texts[j]
                small = min(_area(a["bbox"]), _area(b["bbox"]))
                if small > 0 and _inter(a["bbox"], b["bbox"]) / small > OVERLAP_FRAC:
                    key = tuple(sorted((a["text"], b["text"])))
                    add("overlap", key, t, f"text {a['text']!r} overlaps {b['text']!r}")
        for name, rec in s["named"].items():
            if rec["cls"] == "ImageMobject":
                continue
            l, b, r, tp = rec["bbox"]
            if r < -hw or l > hw or tp < -hh or b > hh:
                add("off_frame", name, t, f"'{name}' is entirely outside the frame")
    return list(found.values())
