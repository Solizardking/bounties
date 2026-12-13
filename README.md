# bounties

Private working repo for bounty hunts.

## percolator-round5/
Percolator Round 5 (percolator-cli README terms: live capture-the-flag, 5 x $1,388.40).
- `DIFF-PACK.md` — deployed generation (percolator-lean e3e534d, on-chain hash-verified
  2026-12-07) vs every post-deployment fix; per-fix verdicts; ranked rehearsal candidates C1-C6.
- `elfs/` — deployed program ELFs extracted from ProgramData accounts (read-only).
- `verify_deployed.py`, `read_markets.py`, `onchain-verify.json` — verification scripts + raw reads.
- `REHEARSAL.md` — LiteSVM rehearsal verdicts (lands when the rehearsal run completes).

## CLAWD AXIOM — Lean Directory proof bounties

The [unified bounty workspace](https://github.com/Solizardking/lean-directory/tree/main/docs/axiom-bounties) is the coordination catalog for pinned upstream statements, evidence and submission tracking (initial integration: [Lean Directory PR #5](https://github.com/Solizardking/lean-directory/pull/5)). This repository remains the proof-development workspace. See [campaign issue #1](https://github.com/Solizardking/bounties/issues/1) and [sorted-book research](lean-directory/sorted-book/VERIFY.md). Independent model checks do not constitute an official bounty verdict or eligibility. Keep candidate source revisions pinned and recheck upstream rules before submission.
