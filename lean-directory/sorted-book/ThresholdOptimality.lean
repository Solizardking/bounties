import Mathlib.Algebra.Order.Field.Rat
import Mathlib.Algebra.Order.BigOperators.Group.Finset
import Mathlib.Algebra.BigOperators.Ring.Finset
import Mathlib.Tactic.Linarith

/- Independent mathematical preparation, NOT the official bounty theorem.
   A finite buy-side order book, exact rational arithmetic, fixed total quantity.
   Model only: no executable or official-statement correspondence claimed. -/
open scoped BigOperators

namespace Clawd.Bounty.SortedBook

theorem exchange_cost_le (a b p q : ℚ)
    (hab : b ≤ a) (hpq : p ≤ q) :
    a * p + b * q ≤ b * p + a * q := by
  have h := mul_nonneg (sub_nonneg.mpr hab) (sub_nonneg.mpr hpq)
  nlinarith

/-- A threshold fill is optimal among feasible allocations of equal quantity.
    Below the threshold it fills capacity; above it it fills zero.
    At the threshold, any feasible allocation is permitted. -/
theorem threshold_fill_optimal {ι : Type*}
    (s : Finset ι) (p cap g x : ι → ℚ) (t : ℚ)
    (hx0 : ∀ i ∈ s, 0 ≤ x i)
    (hxcap : ∀ i ∈ s, x i ≤ cap i)
    (_hg0 : ∀ i ∈ s, 0 ≤ g i)
    (_hgcap : ∀ i ∈ s, g i ≤ cap i)
    (hcheap : ∀ i ∈ s, p i < t → g i = cap i)
    (hdear : ∀ i ∈ s, t < p i → g i = 0)
    (hqty : (∑ i ∈ s, g i) = (∑ i ∈ s, x i)) :
    (∑ i ∈ s, p i * g i) ≤ (∑ i ∈ s, p i * x i) := by
  have hlocal : ∀ i ∈ s, (p i - t) * g i ≤ (p i - t) * x i := by
    intro i hi
    rcases lt_trichotomy (p i) t with hlt | heq | hgt
    · rw [hcheap i hi hlt]
      exact mul_le_mul_of_nonpos_left (hxcap i hi) (sub_nonpos.mpr (le_of_lt hlt))
    · simp [heq]
    · rw [hdear i hi hgt, mul_zero]
      exact mul_nonneg (sub_nonneg.mpr (le_of_lt hgt)) (hx0 i hi)
  have hsum := Finset.sum_le_sum hlocal
  have hsplit (f : ι → ℚ) :
      (∑ i ∈ s, (p i - t) * f i) =
        (∑ i ∈ s, p i * f i) - t * (∑ i ∈ s, f i) := by
    simp only [sub_mul, Finset.sum_sub_distrib, ← Finset.mul_sum]
  rw [hsplit g, hsplit x, hqty] at hsum
  linarith

#print axioms exchange_cost_le
#print axioms threshold_fill_optimal

end Clawd.Bounty.SortedBook

