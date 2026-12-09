import Mathlib.Analysis.SpecialFunctions.Trigonometric.Basic

/-!
Claims behind `examples/y_junction`: two equal sinusoidal sources with phase difference φ
superpose at the Y-junction outlet. Statements here are what the video says; `manim-verify` checks
them with Lean and then checks the drawing/sim data against them.
-/

namespace YJunction
open Real

/-- Two equal-amplitude waves a phase φ apart superpose to one wave with envelope `2·cos(φ/2)`. -/
theorem amp_formula (x φ : ℝ) :
    sin x + sin (x + φ) = 2 * cos (φ / 2) * sin (x + φ / 2) := by
  have e1 : sin x = sin ((x + φ / 2) - φ / 2) := by congr 1; ring
  have e2 : sin (x + φ) = sin ((x + φ / 2) + φ / 2) := by congr 1; ring
  rw [e1, e2, sin_sub, sin_add]
  ring

/-- In phase (φ = 0) the outlet amplitude envelope is 2 (twice one source). -/
theorem envelope_in_phase : 2 * |cos ((0 : ℝ) / 2)| = 2 := by simp

/-- Anti-phase (φ = π) the waves cancel exactly, for every x. -/
theorem antiphase (x : ℝ) : sin x + sin (x + π) = 0 := by
  rw [sin_add_pi]; ring

/-- Anti-phase envelope is 0: the "destructive" logic-0 case. -/
theorem envelope_antiphase : 2 * |cos (π / 2)| = 0 := by simp

end YJunction
