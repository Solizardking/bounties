# Verification gate
Independent preparation only. Lean 4.19.0 and matching Mathlib v4.19.0 are selected for the research draft, not claimed as the eventual bounty target. Mathlib is pinned to immutable commit c44e0c8ee63ca166450922a373c7409c5d26b00b (v4.19.0). The committed lake-manifest.json is assembled from the pinned upstream Mathlib manifest (eight inherited dependencies plus Mathlib). The first successful CI must confirm Lake accepts it without rewriting it. The isolated PR workflow runs the Lean build and checks the printed axiom allowlist for all five theorem declarations. CI success is required; this document is not a verification receipt.

From this directory with elan installed:
```sh
lean --version
lake env lean --version
lake exe cache get
lake build
lake env lean ThresholdOptimality.lean
lake env lean GreedySweep.lean
python3 check_model.py
```

Review the printed axiom lists for every theorem. Reject sorryAx and any unapproved assumptions. Require actual successful kernel checks before marking verified. The recursive sweep returns quantity and rational cost, and its shifted-cost invariant implies equal-quantity optimality. It does not refine any third-party executable, prove rounding/overflow behavior, or establish official theorem equivalence.

Local bounded Python comparison was independently reproduced: 3,477 books and 50,064 feasible rival allocations, zero failures. Local Lean/elan/lake are absent and DNS to GitHub failed. No kernel check or independent HADES receipt is claimed. No public bounty submission until eligibility and exact statement are confirmed.

## First CI failure and repair
Run 49159929628 installed Lean 4.19.0 successfully, then stopped before build because lean-action requires a preexisting lake-manifest.json. The follow-up commits supply the lock and check that it is unchanged after build. No kernel verification receipt is claimed until the repaired run passes. See https://github.com/Solizardking/bounties/actions/runs/49159929628.
