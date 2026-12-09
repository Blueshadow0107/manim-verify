"""Measure functions: read a number off a snapshot (or a probe value). Pure, no Manim calls."""
from __future__ import annotations

import math
import re

# default tolerance per measure kind; a binding's own "tol" overrides
DEFAULT_TOL = {
    "angle": {"abs": 0.5},      # degrees
    "length": {"rel": 0.01},
    "on_line": {"frac_frame_width": 0.005},
    "text_equals": {"abs": 0.5},
    "data": {"rel": 0.02},
    "count": {"abs": 0},
    "grid_extent": {"abs": 0.05},
    "length_ratio": {"rel": 0.01},
    "radius_ratio": {"rel": 0.01},
    "on_circle": {"rel": 0.01},      # distance from the circle's centre / its radius
    "size": {"abs": 0.02},          # in `unit`s
    "group_size": {"abs": 0.02},
    "overlap_area": {"abs": 1e-6},  # scene units^2
    "coverage_gap": {"abs": 1e-4},  # scene units^2
}


class MeasureError(Exception):
    pass


def pick(snaps: list[dict], names: list[str], at="last") -> dict:
    ok = [s for s in snaps if all(n in s["named"] for n in names)]
    if not ok:
        raise MeasureError(f"no snapshot contains all of {names} (is name= set in the scene?)")
    if at == "last":
        return ok[-1]
    if at == "first":
        return ok[0]
    return min(ok, key=lambda s: abs(s["t"] - float(at)))


def _line(rec: dict, name: str):
    if "start" not in rec:
        raise MeasureError(f"'{name}' is a {rec['cls']}, not a Line")
    (x1, y1), (x2, y2) = rec["start"], rec["end"]
    return x1, y1, x2, y2


def angle(snaps, a, b, at="last", **_) -> float:
    s = pick(snaps, [a, b], at)["named"]
    x1, y1, x2, y2 = _line(s[a], a)
    x3, y3, x4, y4 = _line(s[b], b)
    d1, d2 = (x2 - x1, y2 - y1), (x4 - x3, y4 - y3)
    n = math.hypot(*d1) * math.hypot(*d2)
    if n == 0:
        raise MeasureError("zero-length line")
    c = min(1.0, abs(d1[0] * d2[0] + d1[1] * d2[1]) / n)  # acute angle between undirected lines
    return math.degrees(math.acos(c))


def length(snaps, a, b=None, at="last", **_) -> float:
    names = [a] + ([b] if b else [])
    s = pick(snaps, names, at)["named"]
    if b is None:
        x1, y1, x2, y2 = _line(s[a], a)
        return math.hypot(x2 - x1, y2 - y1)
    (x1, y1), (x2, y2) = s[a]["center"], s[b]["center"]
    return math.hypot(x2 - x1, y2 - y1)


def on_line(snaps, point, line, at="last", **_) -> float:
    """Distance (scene units) from a mobject's centre to the infinite line through `line`."""
    s = pick(snaps, [point, line], at)["named"]
    x1, y1, x2, y2 = _line(s[line], line)
    px, py = s[point]["center"]
    n = math.hypot(x2 - x1, y2 - y1)
    if n == 0:
        raise MeasureError("zero-length line")
    return abs((x2 - x1) * (y1 - py) - (x1 - px) * (y2 - y1)) / n


_NUM = re.compile(r"-?\d+(?:\.\d+)?")


def text_number(snaps, target, at="last", **_) -> float:
    s = pick(snaps, [target], at)["named"][target]
    m = _NUM.search(s.get("text", ""))
    if not m:
        raise MeasureError(f"no number in text of '{target}': {s.get('text')!r}")
    return float(m.group())


def data(probe_values: dict, target, at="last", normalise_to=None, **_) -> float:
    if target not in probe_values:
        raise MeasureError(f"probe '{target}' not registered (self.probe(name, fn))")
    v = probe_values[target]
    if isinstance(v, (int, float)):
        return float(v)

    def idx(k):
        return {"first": 0, "last": -1}.get(k, k)

    out = float(v[idx(at)])
    if normalise_to is not None:
        out /= float(v[idx(normalise_to)])
    return out


def _with_prefix(snap: dict, prefix) -> dict:
    prefixes = (prefix,) if isinstance(prefix, str) else tuple(prefix)
    return {n: r for n, r in snap["named"].items() if n.startswith(prefixes)}


def _present(snaps: list[dict], prefix, at) -> dict:
    """Snapshot to measure for group-of-mobjects kinds: among snapshots where something matches `prefix`
    (so a later fade-out doesn't hide the dots), the "last"/"first" one, or the one nearest a time."""
    have = [s for s in snaps if _with_prefix(s, prefix)]
    if not have:
        raise MeasureError(f"no mobjects with prefix {prefix!r} (is name= set in the scene?)")
    if at == "last":
        return have[-1]
    if at == "first":
        return have[0]
    return min(have, key=lambda s: abs(s["t"] - float(at)))


def count(snaps, prefix, at="last", **_) -> float:
    """How many named mobjects start with `prefix` (a string or list of strings), as of the last moment any were on screen."""
    return float(len(_with_prefix(_present(snaps, prefix, at), prefix)))


def grid_extent(snaps, prefix, axis, pitch, at="last", **_) -> float:
    """Lattice sites spanned along x or y by the centres of the matching mobjects: (max-min)/pitch + 1."""
    recs = _with_prefix(_present(snaps, prefix, at), prefix)
    i = {"x": 0, "y": 1}[axis]
    vals = [r["center"][i] for r in recs.values()]
    return (max(vals) - min(vals)) / pitch + 1


def _box_extent(recs: dict, axis: str):
    lo, hi = (0, 2) if axis == "x" else (1, 3)
    return min(r["bbox"][lo] for r in recs.values()), max(r["bbox"][hi] for r in recs.values())


def size(snaps, name, axis, unit, at="last", **_) -> float:
    """Width (axis x) or height (axis y) of one named mobject, in multiples of `unit`."""
    r = pick(snaps, [name], at)["named"][name]
    l, b, rt, t = r["bbox"]
    return ((rt - l) if axis == "x" else (t - b)) / unit


def group_size(snaps, prefix, axis, unit, at="last", **_) -> float:
    """Width/height of the bounding box around all mobjects matching `prefix`, in multiples of `unit`."""
    lo, hi = _box_extent(_with_prefix(_present(snaps, prefix, at), prefix), axis)
    return (hi - lo) / unit


def overlap_area(snaps, prefix, at="last", **_) -> float:
    """Total area where the bounding boxes of the matching mobjects overlap each other (0 = no overlaps)."""
    boxes = [r["bbox"] for r in _with_prefix(_present(snaps, prefix, at), prefix).values()]
    total = 0.0
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            w = min(boxes[i][2], boxes[j][2]) - max(boxes[i][0], boxes[j][0])
            h = min(boxes[i][3], boxes[j][3]) - max(boxes[i][1], boxes[j][1])
            if w > 0 and h > 0:
                total += w * h
    return total


def coverage_gap(snaps, prefix, at="last", **_) -> float:
    """Area of the bounding box around the group minus the sum of their own areas (0 = they tile it exactly,
    given no overlaps)."""
    recs = _with_prefix(_present(snaps, prefix, at), prefix)
    xs, ys = _box_extent(recs, "x"), _box_extent(recs, "y")
    own = sum((r["bbox"][2] - r["bbox"][0]) * (r["bbox"][3] - r["bbox"][1]) for r in recs.values())
    return (xs[1] - xs[0]) * (ys[1] - ys[0]) - own


def _seg_len(rec: dict, name: str) -> float:
    x1, y1, x2, y2 = _line(rec, name)
    return math.hypot(x2 - x1, y2 - y1)


def length_ratio(snaps, a, b, at="last", **_) -> float:
    """|line a| / |line b| (1 = the same length on screen)."""
    s = pick(snaps, [a, b], at)["named"]
    return _seg_len(s[a], a) / _seg_len(s[b], b)


def _circle(rec: dict):
    if "radius" in rec:                       # exact, recorded from the Arc itself
        return rec["arc_center"], rec["radius"]
    l, b, r, t = rec["bbox"]
    return ((l + r) / 2, (b + t) / 2), (r - l) / 2


def radius_ratio(snaps, circle, line, at="last", **_) -> float:
    """radius of a drawn circle / length of a line (1 = the circle's radius is that line)."""
    s = pick(snaps, [circle, line], at)["named"]
    return _circle(s[circle])[1] / _seg_len(s[line], line)


def on_circle(snaps, point, circle, at="last", **_) -> float:
    """distance from a point to a circle's centre, as a multiple of its radius (1 = exactly on the circle)."""
    s = pick(snaps, [point, circle], at)["named"]
    (cx, cy), r = _circle(s[circle])
    px, py = s[point]["center"]
    return math.hypot(px - cx, py - cy) / r
