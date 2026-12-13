# Sorted-book model kernel check

Scope: the independent rational allocation model only, not the official b-011
statement, a proof about Aura's implementation, or HADES certification.

- Lean 4.36.0: `611c117bfaf7b7ae1cfcf246ce6fba31e8f509e9`
- Mathlib v4.36.0: `fc4f59e577feb1a4956671bc04ac18aaaf8cd842`
- Checked source SHA-256: `51d1e475151308206c9496074a8b6f357b49e73a22471aff5eecf3ae6b6126c2`
- Both theorem bodies checked with `lake env lean -DwarningAsError=true /absolute/path/to/ThresholdOptimality.lean` from the pinned Mathlib checkout.
- Both reported only `propext`, `Classical.choice`, and `Quot.sound`.
- Independent Python rerun: 3,477 books and 50,064 feasible competing allocations passed.

The code uses targeted imports and names two unused hypotheses with leading
underscores. Neither change alters the proposition or the proof bodies.
The official statement, executable correspondence and submission remain open.
