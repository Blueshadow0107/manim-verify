# Claim schema (draft v0.1, spec only, no code yet)

Status: **v0.1 implemented** (2026-11-24); spec was updated to match the code (see "Built so far"). Sibling of `lean-proof-viz/SPEC.md`.

## Why

Two separate questions about a maths video:

1. Is the **math true**? (Lean can answer.)
2. Does the **drawing show that math**? (Lean cannot; the scene's geometry and data can be measured.)

A **claim** is the one record both questions hang off. Lean proves it, the scene is measured against it,
and the ledger shows both results side by side.

## Trust boundary (read this)

- Lean proves the *statement*. It says nothing about the picture.
- A **binding** (below) links a Lean quantity to something measurable in the scene. Bindings are written by a human
  and are **trusted**. Everything else is checked.
- So every binding must carry a `plain_words` sentence, printed in the ledger, so the human can eyeball it.
  A wrong binding passes silently; the sentence is what makes it reviewable.
- The vision-model pass (later) only flags. It never passes or fails a claim.

## Shape

One claim = one JSON object. A scene has a list of them (sidecar `<scene>.claims.json`, or emitted by
`lean-proof-viz` from `proof.json` theorem nodes: `lean.decl` is the shared key).

```
claim
  id            stable slug, e.g. "yj.amp-vs-phase"
  title         short name for the ledger
  informal      the claim in plain English (what the viewer is told)
  lean
    file        path to the .lean file (or null)
    decl        declaration name, the shared key with lean-proof-viz
    statement   the Lean statement text (copied from the extractor, never hand-edited)
    status      unchecked | proved | failed | sorry | axioms_extra   (set by the Lean step)
  quantities[]  named values the claim exposes
    name, unit, value, source        source: "lean" | "eval" | "scene"
  bindings[]    quantity <-> measurable thing in the scene
    id
    quantity    name from quantities[]
    plain_words REQUIRED. one sentence a human can check against the video
    measure     how to read it off the scene
      kind      angle | length | on_line | text_equals | data
      target    selector: mobject tag, or a registered data-probe name
      args      kind-specific (point refs, frame range, region)
    relation    eq | proportional | within
    tol         { abs: n } or { rel: n }
    result      (filled by the check) { measured, expected, pass, scene_time }
```

## Ledger status per claim

Derived, not stored: `proved` (Lean) x `drawn` (all bindings pass) -> one of
`verified`, `proved-not-drawn`, `drawn-not-proved`, `flagged`, `unchecked`.
Lean unavailable or Mathlib not built means `unchecked`, not `failed`.

## Measure kinds (v0)

| kind | reads | needs |
|---|---|---|
| `angle` | angle between two lines/segments from mobject points | mobject tags |
| `length` | distance between two points / segment length | mobject tags |
| `on_line` | point lies on a line within tol | mobject tags |
| `text_equals` | displayed `Text`/`MathTex` string vs a quantity | mobject tag + format |
| `data` | a number computed from scene *data*, not mobjects (sim frames, probes) | a registered probe function |

`data` exists because some scenes draw sim output as an image; there are no mobjects to measure, only arrays.

## Example 1: outlet amplitude vs the interference formula (y_junction_logic.py)

```json
{
  "id": "yj.amp-vs-phase",
  "title": "Outlet amplitude follows 2|cos(phi/2)|",
  "informal": "Two equal waves with phase difference phi combine to amplitude 2A|cos(phi/2)|: 2A in phase, 0 at 180 degrees.",
  "lean": {
    "file": "lean/YJunction.lean",
    "decl": "YJunction.amp_formula",
    "statement": "amp phi A = 2 * |Real.cos (phi / 2)| * A",
    "status": "unchecked"
  },
  "quantities": [
    {"name": "curve_dev", "unit": "1", "value": 0.0, "source": "scene"}
  ],
  "bindings": [{
    "id": "yj.amp-vs-phase.curve",
    "quantity": "curve_dev",
    "plain_words": "Across 11 phase offsets from 0 to where the sweep ends, the sim's peak outlet pressure (relative to in-phase) stays within 0.05 of |cos(phi/2)|, with phi the phase the sweep really applies.",
    "measure": {"kind": "data", "target": "amp_curve_dev"},
    "relation": "within",
    "tol": {"abs": 0.05}
  }]
}
```

Lesson from the build: the first version of this binding compared one frame's spatial RMS to another's and was *wrong*:
the outlet has no absorbing end, so a single frame's RMS swings 0.02 to 0.31 with the standing wave. A bad probe fails
a good scene. Measure amplitude as a **peak over time**, and compare against the phase the scene really applies.

Needs Mathlib for the trig proof; the binding is the new part.

## Example 2: the phase label matches the phase actually applied

```json
{
  "id": "yj.phi-label",
  "title": "Displayed phi equals applied phase shift",
  "informal": "The label reads phi = 180 degrees at the end of the sweep.",
  "lean": {
    "file": "lean/YJunction.lean",
    "decl": "YJunction.phase_of_shift",
    "statement": "phase_deg shift_steps steps_per_period = shift_steps / steps_per_period * 360",
    "status": "unchecked"
  },
  "quantities": [
    {"name": "phi_label_end", "unit": "deg", "value": 180, "source": "scene"},
    {"name": "phi_applied_end", "unit": "deg", "source": "probe", "probe": "applied_phase_end"}
  ],
  "bindings": [{
    "id": "yj.phi-label.end",
    "quantity": "phi_applied_end",
    "plain_words": "The shift the sweep applies at its last frame, in degrees of the drive period, equals the number shown in the label.",
    "measure": {"kind": "text_equals", "target": "phase_text", "args": {"frame": "last", "parse": "number"}},
    "relation": "within",
    "tol": {"abs": 1.0}
  }]
}
```

Result when run (dry-run, 14 s): label 180, applied 169.7
(`STEPS_PER_PERIOD` rounds to 85, snapshot interval 8, shift = 5 frames = 40 steps). The binding **fails**, as intended.

## Decisions (2026-11-24)

1. **Where claims live:** sidecar `<scene>.claims.json` next to the scene. Data-driven; `lean-proof-viz` can write it later.
2. **Quantity values:** declared by hand in the JSON for v0; switch to Lean `#eval` export once the extractor exists.
3. **Mobject selection (recommended, awaiting confirm):** a *Mobject* is anything Manim draws (`Line`, `Text`, `ImageMobject`, ...).
   Bindings point at one by its built-in `name`, set in the scene as `Line(..., name="wall_top")`.
   Checked on Manim CE 0.22.1: the kwarg works and names survive inside `VGroup`s. Cost: one `name=` per mobject a claim touches.
4. **Tolerances:** per measure kind, with a per-binding override. Starting defaults: `angle` 0.5 deg, `length` 1%, `on_line` 0.5% of frame width.
5. **`data` bindings:** probe functions are registered **in the scene** (e.g. `self.probe("outlet_rms", fn)`; `fn` is a closure over the
   scene's own data and returns a number or a list). `VerifiedScene` calls the registered probes when the scene finishes and fills
   the binding results, so data checks run in the same pass as geometry checks. No dump files, no separate step.
6. **Statement vs informal claim is a manual human check, never automated.** The ledger prints `lean.statement` next to `informal`
   for each claim so you can eyeball whether they match. No tool decides that; the optional model pass may only annotate.

## Non-goals (v0)

- Judging whether the *formal statement* matches the informal claim (model-annotation phase, advisory only).
- Level-4 formalised figures (figure as a Lean object); a later per-episode upgrade.
- Pixel/frame-diff regression (Manim's `frames_comparison` already does that).
- Any change to Manim itself; this is an add-on package.

## Built so far (v0.1)

- `VerifiedScene` (drop-in for `Scene`): snapshots named mobjects + text after every `play()` (`wait()` routes through it), runs probes at scene end,
  loads `<scene>.claims.json`, prints the ledger, writes `<scene>.ledger.json`, exits 1 if a claim is flagged (`MANIM_VERIFY_STRICT=0` to disable).
- Measure kinds: `angle`, `length`, `on_line`, `text_equals`, `data`. Quantity sources: `scene` (hand value) and `probe`. Lean status stays `unchecked` (no Lean step yet).
- Layout lint (advisory, never fails): off-frame, overlapping text, small text.
- Lean step (built, v0.2): `lean.py` compiles the claim's file (core-only via a pinned `lean-toolchain`, or a Lake project), reads `#print axioms`,
  and sets `proved`/`failed`/`sorry`/`axioms_extra`. Quantities can come from Lean: `{"source": "eval", "expr": "tri 6"}` runs `#eval`.
  `VerifiedScene.lean_ok(claim_id)` lets a scene show a check mark only when Lean actually proved the claim. Results are cached by file hash.
- More measure kinds: `count` and `grid_extent` (groups of mobjects by name prefix), `text_is_statement` (on-screen formula must equal Lean's printed statement).
  Group measures look at the last moment the group was on screen, so a later fade-out doesn't hide it.
- Lint also checks text contrast against the background.
- Tiling/geometry kinds: `size`, `group_size`, `overlap_area`, `coverage_gap`. A tiling needs both overlap and gap checks: sliding one square leaves a gap *and* an overlap of equal area, so the gap check alone passes.
- Lint contrast is measured against the filled shape under the text (not just the page background), after a false positive on labels on coloured squares.
- Axioms (v0.3): a claim can set `lean.axioms: "explain"`. Lean's `#print axioms` list is then recorded (`axioms_used`), non-standard axioms no longer flag the claim,
  and **a binding is generated for each one: a mobject named `axiom_<name>` must be on screen**. An axiom the proof uses but the video never explains
  flags the claim. `lean.axiom_notes` holds the plain-English explanations the scene displays. Names come from Lean, not from hand.
- More geometry kinds: `length_ratio`, `radius_ratio`, `on_circle` (circles use their true radius, not the Bezier bounding box).
- Lint: text overflowing the filled shape it sits on (found on the Lean card at 28 pt, which the frame-edge check could not see).
- Demos: `examples/euclid_i1` (Euclid I.1 with explicit axioms, Lean lists six, one is the hidden `circles_meet`), `examples/fib_squares` (Fibonacci squares tile a 21x34 rectangle; 34 bindings from `gen_claims.py`), `examples/gauss_sum` (Gauss's sum, core Lean, both claims VERIFIED) and `examples/y_junction` (Lean not wired yet; needs Mathlib).
- Not built: `lean-proof-viz` emission, vision-model pass.
- Dry runs (`manim render --dry_run`) execute the whole scene including hooks, so checks run in seconds without writing video.
