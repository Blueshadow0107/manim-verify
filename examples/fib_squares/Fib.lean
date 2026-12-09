/-- Fibonacci numbers: 0, 1, 1, 2, 3, 5, 8, 13, 21, 34, ... -/
def fib : Nat → Nat
  | 0 => 0
  | 1 => 1
  | n+2 => fib n + fib (n+1)

/-- The sum of the first n Fibonacci squares: 1² + 1² + 2² + 3² + ... -/
def sumSq : Nat → Nat
  | 0 => 0
  | n+1 => sumSq n + fib (n+1) * fib (n+1)

/-- The squares tile a rectangle: the sum of the first n Fibonacci squares is F(n) × F(n+1). -/
theorem sumSq_eq (n : Nat) : sumSq n = fib n * fib (n + 1) := by
  induction n with
  | zero => rfl
  | succ k ih =>
    simp only [sumSq, ih, fib]
    grind
