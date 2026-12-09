"""Run Lean on a claim's declaration: compile the file, #check the statement, #print axioms -> a status."""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

STANDARD_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}
_CACHE_VERSION = "2"   # bump when parsing changes, so stale cached results are not reused
_AXIOMS = re.compile(r"depends on axioms: \[(.*?)\]", re.S)


def _find_project(file: Path) -> Path | None:
    """Nearest dir with a Lake project, or (core-only Lean, no Mathlib) a pinned `lean-toolchain`."""
    for d in [file.parent, *file.parents]:
        if (d / "lakefile.toml").exists() or (d / "lakefile.lean").exists() or (d / "lean-toolchain").exists():
            return d
    return None


def _lean_cmd(project: Path) -> list[str] | None:
    if (project / "lakefile.toml").exists() or (project / "lakefile.lean").exists():
        lake = _lake()
        return [lake, "env", "lean", "--stdin"] if lake else None
    lean = shutil.which("lean") or (str(p) if (p := Path.home() / ".elan/bin/lean").exists() else None)
    return [lean, "--stdin"] if lean else None   # elan picks the toolchain from lean-toolchain in cwd


def _lake() -> str | None:
    return shutil.which("lake") or (str(p) if (p := Path.home() / ".elan/bin/lake").exists() else None)


def parse_output(out: str, decl: str) -> tuple[str, str, list[str]]:
    """(status, statement, non-standard axioms) from Lean's output for: file + #check @decl + #print axioms decl."""
    if re.search(r"^\S+:\d+:\d+: error", out, re.M) or "error:" in out:
        first = next((l for l in out.splitlines() if "error" in l), "error")
        return "failed", first.strip(), []
    m = _AXIOMS.search(out)
    axioms = {a.strip() for a in m.group(1).split(",")} if m else set()
    names = "|".join(re.escape(n) for n in dict.fromkeys([decl, decl.split(".")[-1]]))   # `open Ns` makes Lean print the short name
    chk = re.search(rf"^(?:{names})\b.*?(?=^\S+:\d+:\d+:|^'|\Z)", out, re.M | re.S)
    statement = " ".join(chk.group().split()) if chk else ""
    extra = sorted(a.split(".")[-1] for a in axioms - STANDARD_AXIOMS - {"sorryAx"})   # drop the namespace prefix
    if "sorryAx" in axioms:
        return "sorry", statement, extra
    if extra:
        return "axioms_extra", statement, extra
    return "proved", statement, []


def check_claim(lean: dict, base_dir: Path, timeout: int = 900) -> dict:
    """Return {"status", "statement", "note"} for claim['lean'] (relative file paths resolve against base_dir)."""
    if not lean.get("file") or not lean.get("decl"):
        return {"status": "unchecked", "note": "no lean.file/decl"}
    file = (base_dir / lean["file"]).resolve()
    if not file.exists():
        return {"status": "unchecked", "note": f"lean file not found: {file}"}
    project = _find_project(file)
    cmd = _lean_cmd(project) if project else None
    if cmd is None:
        return {"status": "unchecked", "note": "no lean-toolchain/Lake project, or no lean on PATH"}
    decl = lean["decl"]
    text = file.read_text() + f"\n#check @{decl}\n#print axioms {decl}\n"
    key = hashlib.sha256((_CACHE_VERSION + text).encode()).hexdigest()
    cache_path = project / ".manim-verify-lean-cache.json"
    try:
        cache = json.loads(cache_path.read_text())
    except (OSError, ValueError):
        cache = {}
    if key in cache:
        return _policy({**cache[key], "note": "cached"}, lean)
    try:
        p = subprocess.run(cmd, input=text, cwd=project, capture_output=True,
                           text=True, timeout=timeout, env={**os.environ, "LEAN_NUM_THREADS": "2"})
    except subprocess.TimeoutExpired:
        return {"status": "unchecked", "note": f"lean timed out after {timeout}s"}
    out = p.stdout + p.stderr
    status, statement, axioms = parse_output(out, decl)
    if p.returncode != 0 and status == "proved":
        status = "failed"
    res = {"status": status, "statement": statement, "axioms": axioms, "note": "lean ran"}
    if status in ("proved", "sorry", "axioms_extra"):
        cache[key] = res
        cache_path.write_text(json.dumps(cache, indent=1))
    return _policy(res, lean)


def _policy(res: dict, lean: dict) -> dict:
    """lean.axioms == "explain": non-standard axioms are allowed, but each must be explained on screen
    (checked in the ledger). Without it, any extra axiom flags the claim."""
    if lean.get("axioms") == "explain" and res["status"] == "axioms_extra":
        return {**res, "status": "proved"}
    return res


def apply_to_claims(claims: list[dict], base_dir: Path) -> None:
    """Fill claim['lean']['status'] (and statement, when Lean printed it) in place."""
    if os.environ.get("MANIM_VERIFY_LEAN", "1") == "0":
        return
    for c in claims:
        lean = c.setdefault("lean", {})
        r = check_claim(lean, base_dir)
        lean["status"] = r["status"]
        lean["axioms_used"] = r.get("axioms", [])
        if r.get("statement"):
            lean["statement"] = r["statement"]
        lean["note"] = r.get("note", "")


def eval_expr(lean_file: Path, expr: str) -> float:
    """Evaluate a Lean expression (`#eval`) in the context of lean_file; returns the number it prints."""
    file = Path(lean_file).resolve()
    project = _find_project(file)
    cmd = _lean_cmd(project) if project else None
    if cmd is None:
        raise RuntimeError("no Lean available to evaluate " + expr)
    text = file.read_text() + f"\n#eval {expr}\n"
    key = hashlib.sha256((_CACHE_VERSION + text).encode()).hexdigest()
    cache_path = project / ".manim-verify-lean-cache.json"
    try:
        cache = json.loads(cache_path.read_text())
    except (OSError, ValueError):
        cache = {}
    if key not in cache:
        p = subprocess.run(cmd, input=text, cwd=project, capture_output=True, text=True, timeout=300)
        out = (p.stdout + p.stderr).strip()
        last = out.splitlines()[-1].strip() if out else ""
        try:
            cache[key] = {"value": float(last)}
        except ValueError:
            raise RuntimeError(f"#eval {expr} did not print a number: {out[:200]!r}")
        cache_path.write_text(json.dumps(cache, indent=1))
    return float(cache[key]["value"])
