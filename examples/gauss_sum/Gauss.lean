/-- The triangular number: 1 + 2 + ... + n, by structural recursion. -/
def tri : Nat → Nat
  | 0 => 0
  | n+1 => tri n + (n+1)

/-- Gauss: twice the n-th triangular number is n(n+1). -/
theorem two_mul_tri (n : Nat) : 2 * tri n = n * (n + 1) := by
  induction n with
  | zero => rfl
  | succ k ih =>
    simp only [tri]
    grind

#check @two_mul_tri
#print axioms two_mul_tri
