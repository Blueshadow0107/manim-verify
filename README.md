# manim-verify

Add-on for Manim Community that checks a scene's **claims**: that the drawing and sim data match the math the video states.
Spec and schema: `CLAIM-SCHEMA.md`. Status: v0.3 — Lean-checked claims (core Lean; Mathlib install paused) + geometry/data/text drawing checks (4 demo examples in `examples/`).

```python
from manim_verify import VerifiedScene

class MyScene(VerifiedScene):            # instead of Scene
    def construct(self):
        wall = Line(a, b, name="wall")   # name= is how claims point at a mobject
        self.probe("my_number", lambda: compute())   # data a claim can check
        ...
```

Put `<scene file>.claims.json` next to the scene, run it as usual (`--dry_run` is enough to check):

```
uv run manim render --dry_run -ql my_scene.py MyScene
```

The ledger prints per claim: what the video says, the Lean statement beside it (for you to compare), and each binding's PASS/FAIL.
Exit code 1 if a claim is flagged. Examples: `examples/gauss_sum/` (start here: a 60 s explainer, Lean-checked), `examples/euclid_i1/` (axioms: Lean lists what a proof depends on, the video must explain each), `examples/fib_squares/` (a harder one: Fibonacci squares tile a rectangle; checks no overlaps/gaps) and `examples/y_junction/` (a copy of the Y-junction scene). Tests: `uv run pytest -q`.
