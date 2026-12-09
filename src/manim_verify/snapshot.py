"""Per-play() snapshot of what is on screen: named mobjects (for bindings) and text (for lint)."""
from __future__ import annotations

from manim import Arc, MathTex, Tex, Text, Line, VMobject

_TEXT_TYPES = (Text, MathTex, Tex)


def _text_of(m) -> str | None:
    for attr in ("original_text", "text", "tex_string"):   # Text.text drops spaces; original_text keeps them
        s = getattr(m, attr, None)
        if isinstance(s, str):
            return s
    return None


def _bbox(m) -> tuple[float, float, float, float]:
    return (float(m.get_left()[0]), float(m.get_bottom()[1]), float(m.get_right()[0]), float(m.get_top()[1]))


def _record(m) -> dict:
    rec = {"cls": type(m).__name__, "bbox": _bbox(m), "center": tuple(float(v) for v in m.get_center()[:2])}
    if isinstance(m, Line):
        rec["start"] = tuple(float(v) for v in m.get_start()[:2])
        rec["end"] = tuple(float(v) for v in m.get_end()[:2])
    if isinstance(m, Arc):   # Bezier control points stick out past the true circle, so keep the real radius/centre
        c = m.get_arc_center()
        rec["arc_center"] = (float(c[0]), float(c[1]))
        rec["radius"] = float(((m.get_start() - c) ** 2).sum() ** 0.5)
    text = _text_of(m)
    if text is not None:
        rec["text"] = text
        try:
            rec["color"] = m.get_color().to_hex()
        except Exception:
            pass
        fs = getattr(m, "font_size", None)
        if fs is not None:
            rec["font_size"] = float(fs)
    return rec


def _walk(m, named: dict, texts: list, fills: list) -> None:
    if m.name != type(m).__name__:  # user gave it a name=
        named[m.name] = _record(m)
    if isinstance(m, _TEXT_TYPES):
        texts.append({"name": m.name, **_record(m)})
        return  # do not descend into glyphs
    if isinstance(m, VMobject) and m.points.shape[0] and m.get_fill_opacity() > 0.5:
        fills.append({"bbox": _bbox(m), "color": m.get_fill_color().to_hex()})  # what text on top of it is read against
    for sub in m.submobjects:
        _walk(sub, named, texts, fills)


def take_snapshot(scene) -> dict:
    named: dict = {}
    texts: list = []
    fills: list = []
    for m in scene.mobjects:
        _walk(m, named, texts, fills)
    return {"t": float(scene.time), "named": named, "texts": texts, "fills": fills}
