import Mathlib

/- Exact rational model; independent preparation, not the pinned bounty target.
   Each level carries a rival allocation as a proof witness. The sweep reads
   only price and capacity; it never reads the rival allocation. -/
namespace Clawd.Bounty.SortedBook

structure Level where
  price : ℚ
  capacity : ℚ
  rival : ℚ

def rivalQty : List Level → ℚ
  | [] => 0
  | a :: rest => a.rival + rivalQty rest

def rivalCost : List Level → ℚ
  | [] => 0
  | a :: rest => a.price * a.rival + rivalCost rest

/-- Executable greedy sweep: returns total filled quantity and exact cost. -/
def sweep : List Level → ℚ → ℚ × ℚ
  | [], _ => (0, 0)
  | a :: rest, q =>
    let z := min q a.capacity
    let r := sweep rest (q - z)
    (z + r.1, a.price * z + r.2)

theorem rivalQty_nonneg (book : List Level)
    (hv : ∀ a ∈ book, 0 ≤ a.rival ∧ a.rival ≤ a.capacity) :
    0 ≤ rivalQty book := by
  induction book with
  | nil => simp [rivalQty]
  | cons a rest ih =>
    have ha := hv a (by simp)
    have hr := ih (fun b hb => hv b (by simp [hb]))
    exact add_nonneg ha.1 hr

/-- Strong induction invariant: for a price floor t and demand at most
    the feasible rival quantity, the sweep fills demand exactly and
    its price-floor-adjusted cost is no greater than the rival's. -/
theorem sweep_optimal_shifted (book : List Level) (q t : ℚ)
    (hs : book.Pairwise (fun a b => a.price ≤ b.price))
    (hv : ∀ a ∈ book, 0 ≤ a.rival ∧ a.rival ≤ a.capacity)
    (hf : ∀ a ∈ book, t ≤ a.price)
    (hq0 : 0 ≤ q) (hq : q ≤ rivalQty book) :
    (sweep book q).1 = q ∧
    (sweep book q).2 - t * q ≤ rivalCost book - t * rivalQty book := by
  induction book generalizing q t with
  | nil =>
    have hzero : q = 0 := le_antisymm (by simpa [rivalQty] using hq) hq0
    subst q
    simp [sweep, rivalQty, rivalCost]
  | cons a rest ih =>
    have ha := hv a (by simp)
    have hvr : ∀ b ∈ rest, 0 ≤ b.rival ∧ b.rival ≤ b.capacity :=
      fun b hb => hv b (by simp [hb])
    have hp := List.pairwise_cons.mp hs
    have hpa := hf a (by simp)
    have hr0 := rivalQty_nonneg rest hvr
    have hrem0 : 0 ≤ q - min q a.capacity :=
      sub_nonneg.mpr (min_le_left _ _)
    have hrem : q - min q a.capacity ≤ rivalQty rest := by
      by_cases h : q ≤ a.capacity
      · rw [min_eq_left h, sub_self]
        exact hr0
      · rw [min_eq_right (le_of_lt (lt_of_not_ge h))]
        change q ≤ a.rival + rivalQty rest at hq
        linarith [ha.2]
    obtain ⟨hfilled, hcost⟩ :=
      ih (q - min q a.capacity) a.price hp.2 hvr hp.1 hrem0 hrem
    have hmul := mul_le_mul_of_nonneg_left hq (sub_nonneg.mpr hpa)
    change (a.price - t) * q ≤ (a.price - t) * (a.rival + rivalQty rest) at hmul
    constructor
    · change min q a.capacity + (sweep rest (q - min q a.capacity)).1 = q
      rw [hfilled]
      ring
    · change a.price * min q a.capacity + (sweep rest (q - min q a.capacity)).2 - t * q ≤
        a.price * a.rival + rivalCost rest - t * (a.rival + rivalQty rest)
      nlinarith only [hcost, hmul]

/-- Equal-quantity optimality follows without assuming nonnegative prices:
    choose a lower bound for every listed price. -/
theorem sweep_optimal (book : List Level) (floor : ℚ)
    (hs : book.Pairwise (fun a b => a.price ≤ b.price))
    (hv : ∀ a ∈ book, 0 ≤ a.rival ∧ a.rival ≤ a.capacity)
    (hf : ∀ a ∈ book, floor ≤ a.price) :
    (sweep book (rivalQty book)).1 = rivalQty book ∧
    (sweep book (rivalQty book)).2 ≤ rivalCost book := by
  obtain ⟨hfill, hcost⟩ := sweep_optimal_shifted book (rivalQty book) floor
    hs hv hf (rivalQty_nonneg book hv) (le_refl _)
  exact ⟨hfill, by linarith⟩

#print axioms rivalQty_nonneg
#print axioms sweep_optimal_shifted
#print axioms sweep_optimal

end Clawd.Bounty.SortedBook
