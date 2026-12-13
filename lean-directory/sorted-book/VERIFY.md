# Verification gate
Independent preparation only. Lean 4.19.0 and matching Mathlib v4.19.0 are selected for the research draft, not claimed as the eventual bounty target. The Mathlib release tag is a version pin, not a commit-hash lock; retain the generated lake-manifest.json for reproducible dependency resolution after the first successful build.

From this directory with elan installed:
```sh
lean --version
lake update
lake exe cache get
lake build
lake env lean ThresholdOptimality.lean
lake env lean GreedySweep.lean
python3 check_model.py
```

Review the printed axiom lists for every theorem. Reject sorryAx and any unapproved assumptions. Require actual successful kernel checks before marking verified. The recursive sweep returns quantity and rational cost, and its shifted-cost invariant implies equal-quantity optimality. It does not refine any third-party executable, prove rounding/overflow behavior, or establish official theorem equivalence.

Local bounded Python comparison was independently reproduced: 3,477 books and 50,064 feasible rival allocations, zero failures. Local Lean/elan/lake are absent and DNS to GitHub failed. No kernel check or independent HADES receipt is claimed. No public bounty submission until eligibility and exact statement are confirmed.
