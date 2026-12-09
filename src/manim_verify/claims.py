"""Load a claims.json, evaluate each binding against snapshots/probes, build and print the ledger."""
from __future__ import annotations

import json
from pathlib import Path

from . import lean as L
from . import measure as M


def load_claims(path: Path) -> list[dict]:
    data = json.loads(Path(path).read_text())
    return data["claims"] if isinstance(data, dict) else data


def _within(measured: float, expected: float, tol: dict, frame_w: float) -> tuple[bool, float]:
    if "abs" in tol:
        allowed = tol["abs"]
    elif "rel" in tol:
        allowed = tol["rel"] * abs(expected)
    elif "frac_frame_width" in tol:
        allowed = tol["frac_frame_width"] * frame_w
    else:
        raise M.MeasureError(f"bad tol {tol}")
    return abs(measured - expected) <= allowed, allowed


def _expected(claim: dict, binding: dict, probe_values: dict, base_dir=None) -> float:
    q = next((q for q in claim.get("quantities", []) if q["name"] == binding["quantity"]), None)
    if q is None:
        raise M.MeasureError(f"quantity '{binding['quantity']}' not in claim")
    if q.get("source") == "eval":
        lean = claim.get("lean", {})
        if not lean.get("file") or base_dir is None:
            raise M.MeasureError(f"quantity '{q['name']}' needs lean.file to #eval {q.get('expr')!r}")
        try:
            return L.eval_expr(Path(base_dir) / lean["file"], q["expr"])
        except Exception as e:  # lean missing, bad expr, timeout
            raise M.MeasureError(f"could not #eval {q['expr']!r}: {e}")
    if q.get("source") == "probe":
        return float(M.data(probe_values, q["probe"], at=q.get("at", "last")))
    if q.get("value") is None:
        raise M.MeasureError(f"quantity '{q['name']}' has no value")
    return float(q["value"])


def eval_binding(claim, binding, snaps, probe_values, frame_w, base_dir=None) -> dict:
    res = {"id": binding["id"], "plain_words": binding.get("plain_words", "(MISSING plain_words)")}
    try:
        m = binding["measure"]
        kind, args = m["kind"], dict(m.get("args", {}))
        tgt = m.get("target")
        if kind == "angle":
            measured = M.angle(snaps, **args)
        elif kind == "length":
            measured = M.length(snaps, **args)
        elif kind == "on_line":
            measured = M.on_line(snaps, **args)
        elif kind == "text_equals":
            measured = M.text_number(snaps, tgt, **args)
        elif kind == "data":
            measured = M.data(probe_values, tgt, **args)
        elif kind == "count":
            measured = M.count(snaps, **args)
        elif kind == "grid_extent":
            measured = M.grid_extent(snaps, **args)
        elif kind in ("size", "group_size", "overlap_area", "coverage_gap", "length_ratio", "radius_ratio", "on_circle"):
            measured = getattr(M, kind)(snaps, **args)
        elif kind == "text_is_statement":
            shown = M.pick(snaps, [tgt], args.get("at", "last"))["named"][tgt].get("text", "")
            stmt = claim.get("lean", {}).get("statement", "")
            stmt = stmt.split(" : ", 1)[1] if " : " in stmt else stmt   # drop the "decl_name :" prefix Lean prints
            norm = lambda x: " ".join(x.split())
            res.update(measured=norm(shown), expected=norm(stmt), allowed=0, **{"pass": bool(stmt) and norm(shown) == norm(stmt)})
            return res
        else:
            raise M.MeasureError(f"unknown measure kind '{kind}'")
        expected = float(binding["expected"]) if "expected" in binding else _expected(claim, binding, probe_values, base_dir)
        if binding.get("relation") == "proportional":
            measured, expected = (measured / expected if expected else float("nan")), 1.0
        ok, allowed = _within(measured, expected, binding.get("tol") or M.DEFAULT_TOL[kind], frame_w)
        res.update(measured=measured, expected=expected, allowed=allowed, **{"pass": bool(ok)})
    except (M.MeasureError, KeyError, TypeError, IndexError, ZeroDivisionError) as e:
        res.update(error=f"{type(e).__name__}: {e}", **{"pass": False})
    return res


def claim_status(claim: dict, results: list[dict]) -> str:
    lean = claim.get("lean", {}).get("status", "unchecked")
    if not results:
        return "unchecked"
    drawn = all(r["pass"] for r in results)
    if lean in ("failed", "sorry", "axioms_extra"):
        return "flagged"
    if lean == "proved":
        return "verified" if drawn else "proved-not-drawn"
    return "drawn-not-proved" if drawn else "flagged"


def axiom_bindings(claim: dict) -> list[dict]:
    """For lean.axioms == "explain": every non-standard axiom Lean says the proof uses must be explained on screen,
    i.e. a mobject named axiom_<name> exists. This is generated from Lean's own axiom list, not hand-written."""
    lean = claim.get("lean", {})
    if lean.get("axioms") != "explain":
        return []
    return [{"id": f"{claim['id']}.axiom.{a}", "expected": 1, "relation": "within",
             "plain_words": f"Lean says the proof depends on the axiom '{a}'; it is explained on screen (a mobject named axiom_{a}).",
             "measure": {"kind": "count", "args": {"prefix": f"axiom_{a}"}}} for a in lean.get("axioms_used", [])]


def build_ledger(claims, snaps, probe_values, frame_w, base_dir=None) -> list[dict]:
    out = []
    for c in claims:
        results = [eval_binding(c, b, snaps, probe_values, frame_w, base_dir)
                   for b in [*c.get("bindings", []), *axiom_bindings(c)]]
        out.append({
            "id": c["id"], "title": c.get("title", c["id"]), "informal": c.get("informal", ""),
            "lean_statement": c.get("lean", {}).get("statement", ""), "lean_status": c.get("lean", {}).get("status", "unchecked"),
            "axioms": c.get("lean", {}).get("axioms_used", []),
            "status": claim_status(c, results), "bindings": results,
        })
    return out


def format_ledger(ledger: list[dict], lint_findings: list[dict]) -> str:
    lines = ["", "=== manim-verify ledger ==="]
    for c in ledger:
        lines.append(f"\n[{c['status'].upper()}] {c['id']}: {c['title']}")
        lines.append(f"   says     : {c['informal']}")
        lines.append(f"   lean ({c['lean_status']}): {c['lean_statement']}   <- eyeball: does this match 'says'?")
        if c.get("axioms"):
            lines.append(f"   rests on axioms: {', '.join(c['axioms'])}")
        for r in c["bindings"]:
            if "error" in r:
                lines.append(f"   ERROR {r['id']}: {r['error']}")
            else:
                mark = "PASS" if r["pass"] else "FAIL"
                if isinstance(r["measured"], str):
                    lines.append(f"   {mark} {r['id']}: on screen {r['measured']!r} vs Lean {r['expected']!r}")
                else:
                    lines.append(f"   {mark} {r['id']}: measured {r['measured']:.4g} vs expected {r['expected']:.4g} (allowed +-{r['allowed']:.3g})")
            lines.append(f"        means: {r['plain_words']}")
    if lint_findings:
        lines.append("\n--- layout lint (advisory) ---")
        for f in lint_findings:
            lines.append(f"   {f['kind']}: {f['msg']} (first at t={f['first_t']}s, {f['count']} snapshots)")
    return "\n".join(lines) + "\n"


def failed(ledger: list[dict]) -> bool:
    return any(c["status"] in ("flagged", "proved-not-drawn") for c in ledger)
