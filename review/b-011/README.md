# b-011 independent replay / HADES review preparation

Approved handoff payload SHA-256: `4f6652c9b219fd084e9ed3269caa61438c0bc42f83847ddc4032f34adccf5452`. Candidate commit: `7a432019b45420336911bae09109c586cd9a53f8`. Lean 4.19.0 / Mathlib c44e0c8ee63ca166450922a373c7409c5d26b00b.

This is research-only preparation. No paid compute, signing, payments, public bounty submissions, production deployment, or database writes. No dispatch is performed by this PR. Use a fresh local checkout with the pinned Lean toolchain and dependencies, or the manual-only standard public GitHub Actions runner if confirmed free. No private-repository CI or hosted prover is required.

The manual workflow verifies the six approved artifact digests before dependency setup, then checks every locked dependency checkout, builds in a fresh project, re-elaborates both Lean modules, checks the exact five-theorem axiom inventory and repeats the bounded model test. It emits a replay report with exact log hashes and prints the captured logs for review. The report is runner-reported evidence pending an independent reviewer; it is not a signed certificate, official verdict or proof of implementation correspondence. Retain the logs locally or inspect the run; no artifact upload or persistent HADES ingestion is configured.

Local procedure (with the pinned candidate in a separate fresh checkout and no paid services):

```sh
python3 review/b-011/replay.py preflight /path/to/candidate
# Install pinned Lean 4.19 and restore/build pinned dependencies; do not build candidate modules yet.
# In candidate/lean-directory/sorted-book, use lake exe cache get if appropriate.
python3 review/b-011/replay.py replay /path/to/candidate --output /path/to/new-output
```

HADES review must use a dedicated bounty research request, never the LENS Genesis schema, keys or database configuration. Review the exact approved handoff and replay report separately. Verify the report file hash, candidate and dependency pins, five-theorem inventory and logs. Authentication, independent reviewer approval, persistence and signing remain false until separately established. Official b-011 statement, target revision confirmation and beta eligibility remain unresolved.
