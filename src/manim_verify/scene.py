"""VerifiedScene: drop-in for manim.Scene. Snapshots after every play(), runs probes, checks the sidecar claims."""
from __future__ import annotations

import inspect
import json
import os
import sys
from pathlib import Path

from manim import Scene, config

from . import claims as C
from . import lean as L
from .lint import lint
from .snapshot import take_snapshot


class VerifiedScene(Scene):
    claims_file: str | Path | None = None  # default: <scene file stem>.claims.json next to the scene
    strict: bool = True                    # exit non-zero when a claim is flagged (set MANIM_VERIFY_STRICT=0 to disable)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.snapshots: list[dict] = []
        self._probes: dict = {}
        self.ledger: list[dict] = []
        self.lint_findings: list[dict] = []
        self.claims: list[dict] = []

    def probe(self, name: str, fn) -> None:
        """Register a data probe: fn() -> number or list, called once when the scene ends."""
        self._probes[name] = fn

    def play(self, *args, **kwargs):  # wait() routes through play(), so this covers both
        super().play(*args, **kwargs)
        self.snapshots.append(take_snapshot(self))

    def _claims_path(self) -> Path:
        if self.claims_file:
            return Path(self.claims_file)
        src = Path(inspect.getfile(type(self)))
        return src.with_name(src.stem + ".claims.json")

    def setup(self):
        super().setup()
        path = self._claims_path()
        self.claims = C.load_claims(path) if path.exists() else []
        L.apply_to_claims(self.claims, path.parent)   # Lean runs first, so the scene can show an honest status

    def lean_ok(self, claim_id: str) -> bool:
        """True only if Lean proved this claim's declaration (use it to decide whether to show a check mark)."""
        return any(c["id"] == claim_id and c.get("lean", {}).get("status") == "proved" for c in self.claims)

    def tear_down(self):
        super().tear_down()
        self.snapshots.append(take_snapshot(self))
        probe_values = {}
        for name, fn in self._probes.items():
            try:
                probe_values[name] = fn()
            except Exception as e:  # a broken probe fails its binding, not the render
                print(f"manim-verify: probe '{name}' raised {type(e).__name__}: {e}", file=sys.stderr)
        path = self._claims_path()
        claims = self.claims
        self.ledger = C.build_ledger(claims, self.snapshots, probe_values, config.frame_width, path.parent)
        self.lint_findings = lint(self.snapshots, config.frame_width, config.frame_height, config.background_color.to_hex())
        print(C.format_ledger(self.ledger, self.lint_findings) if (claims or self.lint_findings)
              else f"manim-verify: no claims file at {path} (nothing to check)\n")
        if claims:
            path.with_name(path.name.replace(".claims.json", ".ledger.json")).write_text(
                json.dumps({"ledger": self.ledger, "lint": self.lint_findings}, indent=2))
        if self.strict and os.environ.get("MANIM_VERIFY_STRICT", "1") != "0" and C.failed(self.ledger):
            sys.exit(1)
