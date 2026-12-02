-- Read as text only: enough wrote this file for its tests, and Lean never built it.

/-!
# A balance between a saving and a cost

A number of rounds is fixed between the square root of x and twice that root. The saving falls as the rounds
grow, and the cost grows with them. Together they stay under three times the root.
-/

namespace Balance

/-- The rounds: a number n, at least the square root of x and at most twice it. -/
structure Rounds (x : Real) where
  n : Real
  n_ge : Real.sqrt x ≤ n
  n_le : n ≤ 2 * Real.sqrt x

/-- The saving: with more rounds, the part x / n is smaller. -/
theorem saving_le {x : Real} (hx : 0 < x) (R : Rounds x) : x / R.n ≤ Real.sqrt x := by
  have hs : 0 < Real.sqrt x := Real.sqrt_pos.mpr hx
  rw [div_le_iff (lt_of_lt_of_le hs R.n_ge)]
  nlinarith [R.n_ge, Real.mul_self_sqrt hx.le]

/-- The cost: the part n is at most the square root of x. -/
theorem cost_le {x : Real} (R : Rounds x) : R.n ≤ 2 * Real.sqrt x :=
  R.n_le

/-- The error is the saving and the cost together. -/
theorem err_le {x : Real} (hx : 0 < x) (R : Rounds x) : x / R.n + R.n ≤ 3 * Real.sqrt x := by
  have h1 := saving_le hx R
  have h2 := cost_le R
  linarith

end Balance
