/-!
Euclid, Elements Book I, Proposition 1: on a given segment AB an equilateral triangle can be built.
The axioms are written out as Lean `axiom`s, so `#print axioms` lists exactly what the proof leans on.
-/
namespace Euclid

/-- A point in the plane. (An undefined idea: we only say how points behave.) -/
axiom Point : Type
/-- `Cong a b c d`: segment ab has the same length as segment cd. -/
axiom Cong : Point → Point → Point → Point → Prop

/-- Common Notion 1: things equal to the same thing are equal to each other. -/
axiom cn1 : ∀ a b c d e f, Cong a b c d → Cong c d e f → Cong a b e f
/-- Equality of segments can be read either way round. -/
axiom cong_symm : ∀ a b c d, Cong a b c d → Cong c d a b
/-- Segment ab is the same segment as ba. -/
axiom cong_swap : ∀ a b, Cong a b b a
/-- Postulate 3 (draw a circle with any centre and radius), plus the fact Euclid uses without ever stating:
    the circle centred at a through b meets the circle centred at b through a. -/
axiom circles_meet : ∀ a b : Point, a ≠ b → ∃ c, Cong a c a b ∧ Cong b c b a

/-- Proposition I.1: given a ≠ b there is a point c with ab = ac = bc. -/
theorem equilateral (a b : Point) (h : a ≠ b) : ∃ c, Cong a b a c ∧ Cong a b b c := by
  obtain ⟨c, hac, hbc⟩ := circles_meet a b h
  exact ⟨c, cong_symm _ _ _ _ hac, cn1 _ _ _ _ _ _ (cong_swap a b) (cong_symm _ _ _ _ hbc)⟩

end Euclid

open Euclid
