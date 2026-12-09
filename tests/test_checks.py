import json
import shutil
import pytest
from manim import config
from tests import scenes


@pytest.fixture(autouse=True)
def _cfg(tmp_path):
    config.dry_run = True
    config.media_dir = str(tmp_path / "media")
    config.verbosity = "ERROR"
    config.disable_caching = True


def _run(cls, tmp_path, monkeypatch):
    claims = tmp_path / "c.claims.json"
    shutil.copy(__file__.replace("test_checks.py", "claims.json"), claims)
    cls.claims_file = claims
    scene = cls()
    try:
        scene.render()
        code = 0
    except SystemExit as e:
        code = e.code
    return scene, code


def test_good_scene_passes(tmp_path, monkeypatch):
    scene, code = _run(scenes.GoodScene, tmp_path, monkeypatch)
    assert code == 0, scene.ledger
    assert scene.ledger[0]["status"] == "drawn-not-proved"  # Lean not run yet
    assert all(b["pass"] for b in scene.ledger[0]["bindings"])


def test_planted_wrong_angle_fails(tmp_path, monkeypatch):
    scene, code = _run(scenes.SquashedScene, tmp_path, monkeypatch)
    assert code == 1
    angle = next(b for b in scene.ledger[0]["bindings"] if b["id"] == "t.angle.draw")
    assert not angle["pass"] and angle["measured"] > 40
    assert scene.ledger[0]["status"] == "flagged"


def test_off_frame_text_is_linted(tmp_path, monkeypatch):
    scene, _ = _run(scenes.OffFrameScene, tmp_path, monkeypatch)
    assert any(f["kind"] == "off_frame" for f in scene.lint_findings)


def test_missing_name_is_an_error_not_a_crash(tmp_path, monkeypatch):
    claims = tmp_path / "c.claims.json"
    data = json.loads(open(__file__.replace("test_checks.py", "claims.json")).read())
    data[0]["bindings"][0]["measure"]["args"]["b"] = "nope"
    claims.write_text(json.dumps(data))
    scenes.GoodScene.claims_file = claims
    scene = scenes.GoodScene()
    with pytest.raises(SystemExit):
        scene.render()
    assert "nope" in scene.ledger[0]["bindings"][0]["error"]


def test_white_text_on_white_background_is_linted(tmp_path, monkeypatch):
    from manim import WHITE, BLACK
    config.background_color = WHITE
    try:
        scene, _ = _run(scenes.GoodScene, tmp_path, monkeypatch)   # its label is default-coloured text
    finally:
        config.background_color = BLACK
    assert any(f["kind"] == "low_contrast" for f in scene.lint_findings), scene.lint_findings


def _snap(t, **named):
    return {"t": t, "named": {n: {"cls": "Dot", "bbox": (0, 0, 0, 0), "center": c} for n, c in named.items()}, "texts": []}


def test_count_and_grid_extent_survive_a_later_fade_out():
    from manim_verify import measure as M
    snaps = [_snap(1, d_a=(0, 0), d_b=(1, 0)), _snap(2, d_a=(0, 0), d_b=(1, 0), d_c=(2, 1)), _snap(3)]  # gone at t=3
    assert M.count(snaps, "d_") == 3
    assert M.grid_extent(snaps, "d_", "x", pitch=1.0) == 3   # x: 0..2
    assert M.grid_extent(snaps, ["d_"], "y", pitch=1.0) == 2  # y: 0..1
    with pytest.raises(M.MeasureError):
        M.count(snaps, "nope_")


def test_lean_runs_core_file_and_evals():
    from manim_verify import lean as L
    from pathlib import Path
    d = Path(__file__).parent.parent / "examples" / "gauss_sum"
    r = L.check_claim({"file": "Gauss.lean", "decl": "two_mul_tri"}, d)
    if r["status"] == "unchecked":
        pytest.skip(r["note"])
    assert r["status"] == "proved" and "2 * tri n = n * (n + 1)" in r["statement"]
    assert L.eval_expr(d / "Gauss.lean", "tri 100") == 5050


def _box(t, **boxes):
    return {"t": t, "texts": [], "named": {n: {"cls": "Square", "bbox": b, "center": ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)} for n, b in boxes.items()}}


def test_tiling_checks_detect_overlap_and_gap():
    from manim_verify import measure as M
    good = [_box(1, sq_a=(0, 0, 1, 1), sq_b=(1, 0, 3, 2), sq_c=(0, 1, 1, 2))]      # 3x2 rect, exact tiling
    assert M.overlap_area(good, "sq_") == 0 and abs(M.coverage_gap(good, "sq_")) < 1e-9
    assert M.group_size(good, "sq_", "x", 1.0) == 3 and M.group_size(good, "sq_", "y", 1.0) == 2
    assert M.size(good, "sq_b", "x", 1.0) == 2
    overlap = [_box(1, sq_a=(0, 0, 2, 2), sq_b=(1, 1, 3, 3))]
    assert M.overlap_area(overlap, "sq_") == 1.0
    gap = [_box(1, sq_a=(0, 0, 1, 1), sq_b=(2, 0, 3, 1))]
    assert M.coverage_gap(gap, "sq_") == 1.0


def test_parse_axiom_output_and_explain_policy():
    from manim_verify import lean as L
    out = "Euclid.equilateral : stmt\n'Euclid.equilateral' depends on axioms: [Euclid.Cong, Euclid.circles_meet, propext]\n"
    status, stmt, axioms = L.parse_output(out, "Euclid.equilateral")
    assert status == "axioms_extra" and axioms == ["Cong", "circles_meet"]
    res = {"status": status, "axioms": axioms}
    assert L._policy(res, {"axioms": "explain"})["status"] == "proved"
    assert L._policy(res, {})["status"] == "axioms_extra"


def test_circle_and_ratio_checks():
    from manim_verify import measure as M
    snaps = [{"t": 1, "texts": [], "named": {
        "ab": {"cls": "Line", "bbox": (0, 0, 2, 0), "center": (1, 0), "start": (0, 0), "end": (2, 0)},
        "ac": {"cls": "Line", "bbox": (0, 0, 1, 1.7321), "center": (.5, .866), "start": (0, 0), "end": (1, 1.7321)},
        "circ": {"cls": "Circle", "bbox": (-2, -2, 2, 2), "center": (0, 0)},
        "pt": {"cls": "Dot", "bbox": (0, 0, 0, 0), "center": (0, 2)}}}]
    assert abs(M.length_ratio(snaps, "ac", "ab") - 1.0) < 1e-3
    assert M.radius_ratio(snaps, "circ", "ab") == 1.0
    assert M.on_circle(snaps, "pt", "circ") == 1.0


def test_text_overflowing_its_card_is_linted():
    from manim_verify.lint import lint
    card = {"bbox": (-3, -1, 3, 1), "color": "#1f1a33"}
    snap = lambda bbox: [{"t": 1, "named": {}, "fills": [card], "texts": [
        {"name": "Text", "text": "hello", "bbox": bbox, "center": ((bbox[0] + bbox[2]) / 2, 0), "font_size": 30, "color": "#ffffff"}]}]
    assert not [f for f in lint(snap((-2, -.2, 2, .2)), 14, 8, "#000000") if f["kind"] == "overflow"]
    assert [f for f in lint(snap((-3.5, -.2, 3.5, .2)), 14, 8, "#000000") if f["kind"] == "overflow"]
