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

## Example output

From `examples/gauss_sum/`:

```text
=== manim-verify ledger ===

[VERIFIED] g.shape: Two staircases of 1..6 dots fit into a 6 x 7 rectangle
   says     : Stack 1+2+...+6 dots into a staircase, flip a copy, and the two fit together into a rectangle of 6 rows and 7 columns.
   lean (proved): two_mul_tri : ∀ (n : Nat), 2 * tri n = n * (n + 1)   <- eyeball: does this match 'says'?
   PASS g.shape.stair-count: measured 21 vs expected 21 (allowed +-0)
        means: The blue staircase has as many dots as Lean says 1+2+3+4+5+6 is.
   PASS g.shape.flip-count: measured 21 vs expected 21 (allowed +-0)
        means: The orange flipped copy has the same number of dots as the staircase.
   PASS g.shape.rect-count: measured 42 vs expected 42 (allowed +-0)
        means: Both staircases together have twice that many dots (what Lean says 2 x (1+...+6) is).
   PASS g.shape.cols: measured 7 vs expected 7 (allowed +-0.05)
        means: Together the two staircases are 7 dots wide on screen (6 + 1).
   PASS g.shape.rows: measured 6 vs expected 6 (allowed +-0.05)
        means: Together the two staircases are 6 dots tall on screen.
   PASS g.shape.label-sum: measured 21 vs expected 21 (allowed +-0.5)
        means: The number shown for the staircase total is the one Lean computes.
   PASS g.shape.label-total: measured 42 vs expected 42 (allowed +-0.5)
        means: The number shown for the whole rectangle is the one Lean computes.
   PASS g.shape.label-w: measured 7 vs expected 7 (allowed +-0.5)
        means: The width label on the rectangle matches Lean's 6 + 1.
   PASS g.shape.label-h: measured 6 vs expected 6 (allowed +-0.5)
        means: The height label on the rectangle matches 6.

[VERIFIED] g.formula: Twice the sum is n(n+1), for every n
   says     : For any n, twice (1 + 2 + ... + n) equals n x (n + 1). So the sum is half of that; for n = 100 it is 5050.
   lean (proved): two_mul_tri : ∀ (n : Nat), 2 * tri n = n * (n + 1)   <- eyeball: does this match 'says'?
   PASS g.formula.card: on screen '∀ (n : Nat), 2 * tri n = n * (n + 1)' vs Lean '∀ (n : Nat), 2 * tri n = n * (n + 1)'
        means: The formula on the 'Lean checks it' card is exactly the statement Lean printed (not retyped).
   PASS g.formula.payoff: measured 5050 vs expected 5050 (allowed +-0.5)
        means: The payoff number for n = 100 is what Lean computes for 1 + 2 + ... + 100.
```
