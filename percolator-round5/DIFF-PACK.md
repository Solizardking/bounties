# DIFF-PACK.md — Percolator: deployed generation vs post-deployment fixes

**Built:** 2026-12-07. **Method:** local git analysis + read-only mainnet reads. No transactions, no pushes, no posts.
**Clone used:** `~/workspace/percolator-lean-audit/` (fork `Solizardking/percolator-lean`, working tree at `d6d9c116`, untouched).
Upstream `aeyakovenko/percolator-lean` `main` fetched read-only into `refs/upstream/main` (SSH-over-443; HTTPS egress stalled) → full history `e3e534d..06b4f172` (25 commits) available locally.
**Chain reads:** `~/workspace/solana-rpc/helius_mainnet_rpc.py` (scripts + raw JSON in this folder: `verify_deployed.py`, `onchain-verify.json`, `read_markets.py`; extracted ELFs in `elfs/`).

---

## 1. Deployed generation — identification and on-chain verification

The live Round-4 programs are the **e3e534d generation** (2026-12-02), not the v2 line the current proof
suite describes. Source identification, per percolator-cli README "Deployments" + `lean-mainnet-r4.json`
(`"commit": "e3e534d"`, `"matcherRev": "217e27a"`): core/adapter/reward built from `e3e534d`
(byte-identical at upstream `0859119`, `c63ba59`, `d27ae6d`); matcher from `217e27a` (upstream #14 fix).
Between `e3e534d` and `217e27a` the **only** deployed-program source file that changes is
`Percolator/OracleAmmMatcher.lean` (verified: `git diff --stat e3e534d 217e27a` over all program files).

Independent on-chain verification (this pack, finalized slot **478,642,038**; ProgramData derived as the
PDA of the program id under `BPFLoaderUpgradeab1e11111111111111111111111`, header 45 B, ELF length taken
from the ELF's own section headers because the accounts are zero-padded buffers):

| Program | ProgramData | Last deploy slot | ELF size | SHA-256 (live read) | Pinned (pre-flip `MainnetFacts`, `74d0e1b^`) | Match |
|---|---|---:|---:|---|---|---|
| core `EUj4…NfLnB` | `4CY94Z1nQZvTxuiHhTSXJyjPoF7uGMfWEcVkruhKkae6` | 476,408,265 | 106,544 | `0cd5124bcb5a9e1a1aa8b31ef53e3a6097eddef0bde96ebe3cb0e94a15d945e3` | same | ✅ |
| adapter `BTJX…9Tyoz` | `BqLjgyugWit6noj6xx6d9bDkHwWQLpuKKrTx87EcKG35` | 476,408,292 | 18,616 | `819948679688d31ffafc77bd9f8e5bd56da04ec8bf1784948b20875ce7728522` | same | ✅ |
| reward `CH9W…t9Utv` | `HvGz1viS3AJHz58frpFVeWKbe4MLUoygn7cEctn1SAoW` | 476,408,318 | 21,856 | `2f184aec8fad54187d8e9535057706204a20803c74e56155c4966d28929d321e` | same | ✅ |
| matcher `D9P5…ZAgo7` | `A8QXu9i8oto78X3MM473HYKQbXi481NoUSoWuQmSpCyS` | 476,695,324 | 23,608 | `a1e48a5bdc92563d36bd7312f4adabe5620b3341a70a3f753299fb6924a4c2f3` | same | ✅ |

Upgrade authority on **all four**: `A3Mu2nQdjJXhJkuUDBbF2BdvgDs5KodNE9XsetXNMrCK` (still set; disclosed in the CLI README).
Deploy slots match the earlier recon reads in `percolator-cli-recon/REPIN8-CLAIM-PATH-PREP.md` exactly — no redeploy since.

**The pin flip (F-07 mechanics, from git):** at `74d0e1b^`, `Percolator/Verify/MainnetFacts.lean` defines
`MAINNET_PERCOLATOR_ELF_SHA256 := "0cd5124b…"` (the deployed hash, §"VERIFIED 4/4 MAINNET ELF SHA-256 DIGESTS").
At `74d0e1b` (2026-12-05, the v2 rewrite) those names become `abbrev`s pointing at new `V2_*` constants
(core `0cc3ddc0…`) that have never been deployed. From that commit on, the repo's "mainnet facts" describe v2 bytes;
the chain still runs the table above (re-verified today at slot 478,642,038, after the dev's F-07 read at 478,633,472).

**Live prize-market state** (finalized slot 478,643,508, e3e534d `MktOff` layout; USDC base units):

| Market | status | deficitMode | insurance (I_m) | insFronted | totalPosPnl | realizedPool | OI L/S | activeLegs | oracle |
|---|---|---|---|---|---|---|---|---|---|
| BTC/USD `4EWH…thAp` | 0 (ACTIVE) | 0 | 1,394,400,000 | 0 | 1,102,922 | 11,331,439 | 3001 / 3001 | 7 | live (lastOracleSlot ≈ head) |
| ETH/USD `74R9…bB16` | 0 (ACTIVE) | 0 | 1,388,400,000 | 0 | 79,075 | 80,356 | 0 / 0 | 0 | live |

No candidate precondition (deficitMode, insFronted > 0) currently holds on either prize market.

---

## 2. Fix inventory — all 25 commits `e3e534d..06b4f172`

Program-logic = touches `Program.lean`, `Layout.lean`, `OracleAdapter.lean`, `OracleAmmMatcher.lean`,
`Matcher.lean`, `LimitMatcher.lean`, `RewardModule.lean`, `PercolatorVault.lean`, or adds a program.

| Commit | Date | Class | One-line |
|---|---|---|---|
| `0859119` | 12-02 | new program (not deployed) | Adds `EwmaOracle` program + proofs. Not one of the four live programs. |
| `c63ba59` | 12-02 | proof only | User-security World model (Thm 5). Byte-identical binaries. |
| `d27ae6d` | 12-02 | proof only | Thm 1/2 user security. Byte-identical binaries. |
| `02307a7` | 12-02 | proof only | Thm 4 can-always-withdraw (model files only). |
| `bac90b8` | 12-02 | proof only | 24-op dispatch model (`Dispatch*` are proof-side, not compiled into the .so). |
| `217e27a` | 12-02 | **program logic — DEPLOYED** | Matcher #14 fix (see §3.1). The deployed matcher state. |
| `ab53caf` | 12-02 | proof only | Verify suite completion; retires bloat. |
| `6654753` | 12-02 | proof only | Re-check 3 gap closures (model files). |
| `91035ea` | 12-03 | proof only | Re-check 4 gap closures (model files). |
| `e99d144` | 12-03 | proof only | ExtendedChainTrace + invariants; retires proof files. |
| `c28adbc` | 12-03 | proof only | ChainLift compression. |
| `b12af2f` | 12-04 | proof only | Removes proof hypotheses; UserLedger (model files). |
| `9a1eedf` | 12-04 | proof only | User Promises P1–P12 (model files). |
| `74d0e1b` | 12-05 | **program logic (v2 rewrite)** | §3.2 — also the pin flip (§1). |
| `87290e9` | 12-05 | **program logic** | v2.1: drop `rewardBps`, 100% of trade fees to rewards. §3.3. |
| `4fcb8ac` | 12-05 | **program logic** | v2.2: bounded insurance fronting; audit items 1/2/4/5. §3.4. |
| `74c4473` | 12-05 | docs only | Removes deployment-status tracking from README/INVARIANTS. |
| `ba9b7d8f` | 12-06 | **program logic** | Extracts `InsuranceModule` as a separate PDA program; LP cash-floor proof. §3.5. |
| `1ec11db` | 12-06 | **program logic** | Clean-room hardening S4/S5/S6/S8/S9 + #16/#17. §3.6. |
| `a29033c` | 12-06 | **program logic** | Refactors #1/#2, PotMutex (#3), S10 wind-down deadlock fix. §3.7. |
| `d5d3ee7` | 12-06 | **program logic** | Change 1: single-leg Op 13 wind-down close; deletes Op 15 ForceClosePair. §3.8. |
| `a603814` | 12-06 | **program logic** | Change 2: per-market bad-debt buffer, wrapping counters, Ops 24/25, drops deficitMode, Dex 128→136 B / Market 400→464 B. §3.9. |
| `d6d9c116` | 12-07 | **program logic** | Change 3: `K_SCALE = 10_000`; open spread cap decoupled → `min(8×maxMoveBps, imBps−mmBps)`; keeper change. §3.10. |
| `dcf6996` | 12-07 | **program logic** | Pass `openCapBps` to matchers; unband reduce-only OracleAmm exits. §3.11. |
| `06b4f17` | 12-07 | **program logic** | Slim core (21 ops), external funding hook replaces built-in funding in Op 4, **fix #24** (insFronted), lean-svm pin `dd12ad91`. §3.12 + §4. |

Note on method: several v2-line "fixes" repair regressions the v2 rewrite itself introduced. Each verdict
below is therefore checked against the **deployed** tree, not against the v2 line's parent.

---

## 3. Per-fix verdicts (deployed tree = `e3e534d`; matcher = `217e27a`)

### 3.1 `217e27a` — matcher #14 fix — **DEPLOYED (matcher only)**
Fail-closed on non-reducing band clamp + sell underflow in `OracleAmmMatcher.handleUpdateOracleAmm`:
previously ask/bid were silently clamped into the mark band (`pure (if ask < markHi then ask else markHi)`),
stripping spread/fees; the fix rejects with `604 oracleDiverged`. This is the live matcher binary
(§1, hash `a1e48a5b…`). Core/adapter/reward are byte-identical across `e3e534d..217e27a`.

### 3.2 `74d0e1b` — v2 rewrite — **PRE-V2 BEHAVIOR IS THE DEPLOYED BEHAVIOR**
The generation change itself. Deployed differs from v2 on every axis the commit names:
- **ADL:** v2 makes ADL bankruptcy-only (S1a). Deployed applies standing `adlLong`/`adlShort` factors at
  every oracle update (`addU64At MktOff.kLong (← mulDiv64 adlL diff ADL_ONE)`, with the asymmetric
  floored-gain / ceiled-loss settlement already present — "Gap #4B Fix" comment in deployed `handleUpdateOracle`).
- **Fees:** v2 introduces its 4-bucket split (S2). Deployed splits trade fees by per-market `rewardBps`
  into the 5-bucket `V == C + I + R + S + F` accounting (deployed `handleSweepSurplus` docstring).
- **ABI/layouts:** deployed `DexOff.size = 208`, `MktOff.size = 416` (Layout.lean @ e3e534d), 24-op dispatch
  including `forceClosePair` (Op 15) and a disabled `updateMarketAuth` stub. v2's "compact ABI" is a different layout.

### 3.3 `87290e9` — v2.1 drop `rewardBps` — **PRE-FIX BEHAVIOR PRESENT (mechanism), prize impact likely nil**
Deployed `handleCreateMarket` loads `rewardBps` from the instruction (`loadOptRewardBps`, requires `≤ BPS_DEN`)
and `checkFundingCfg` splits the trade fee by it: `rewShare := (tradeFeeBps * rewardBps) / BPS_DEN`.
The v2.1 hardcoding (100% to rewards) does not exist. On the prize markets: ETH was created with
`rewardBps = 10000` (100%, per `lean-mainnet-r4.json`), so v2.1 is a no-op there; the BTC market's
`rewardBps` was not in the manifest lines retrieved — **unknown**, and fee routing does not touch prize principal either way.

### 3.4 `4fcb8ac` — v2.2 bounded insurance fronting — **ABSENT AS A GAP (deployed already bounded); audit items UNKNOWN**
Deployed fronting is already cumulatively bounded. `realizeWinnerPnl` @ e3e534d:
```
let capIns ← if maxFrontBps == BPS_DEN then nav else mulDiv64 nav maxFrontBps BPS_DEN   -- nav = ins + insFronted
let availIns := if capIns > fronted then min (capIns - fronted) ins else 0
```
plus gates: `status == ACTIVE`, `adlLong == adlShort == ADL_ONE`, ramp-cooldown. The v2.2 commit re-bounds
fronting inside the v2 rewrite; it is not evidence of unbounded fronting in the deployed generation.
The commit's "audit items 1/2/4/5" are not itemized in the message and were not mapped to deployed code — **UNKNOWN**.

### 3.5 `ba9b7d8f` — InsuranceModule extraction — **ABSENT IN DEPLOYED (in-core insurance instead)**
No `InsuranceModule.lean` exists at `e3e534d` and no fifth program is deployed. Deployed insurance lives
inside the core program (`handleDepositInsurance` / `handleWithdrawInsurance`, §4 evidence). The v2
"unconditional LP cash floor" theorem family therefore has no deployed counterpart (see F-04, §5).

### 3.6 `1ec11db` — clean-room hardening — **MIXED: S8 PRESENT, S9 PRESENT-but-unreachable on prize markets, one item already safe, rest UNKNOWN**
- **S8 — StartWindDown deficit escape — PRE-FIX PRESENT.** v2 adds `age > maxStaleness || deficitMode != 0`
  "so winners' escrowed profit cannot be frozen indefinitely by a live oracle." Deployed
  `handleStartWindDown` @ e3e534d has only the staleness trigger:
  ```
  SolanaM.require (age > maxStale) PErr.oracleNotStale   -- age = curSlot - lastOracleSlot; no deficitMode alternative
  ```
  Candidate C1 (§6).
- **S9 — external funding on unfunded markets — PRESENT in code, NOT REACHABLE on prize markets.**
  Deployed `handleUpdateOracle`: when `fundingCfg != 0` the caller-supplied `fundE6` must be 0 (built-in
  funding computes its own); when `fundingCfg == 0` the else-branch *accepts* caller `fundSign`/`fundE6`
  bounded by `diff + fundE6 ≤ maxAllowed`. The caller must be the market's `oracleAuth` signer, and both
  prize markets have `fundingCfg ≠ 0` (manifest packed value `405324395992842340`) — so this is a
  third-party-market surface only.
- **DepositInsurance status block — already safe in deployed.** v2 blocks deposits on RESOLVED/TOMBSTONED;
  deployed already requires `st == STATUS_ACTIVE || st == STATUS_WINDDOWN`.
- S4 (InitDex vault-PDA signer check), S5/S6 (peripheral programs), minMm floors, matcher Hawkes-write
  gating, #16/#17: **not individually diffed against the deployed tree — UNKNOWN.**

### 3.7 `a29033c` — S10 wind-down deadlock / PotMutex — **ANALOGUE PRESENT (see C2); PotMutex likely holds in deployed**
The S10 fix (exact side-total cap `min(oi, ⌊rawB·oi/rawSide⌋)` in ClearDeadLeg/ForceClosePair) targets the
v2 code shape. The deployed wind-down has the same *class* of completion risk through different code (§3.8, C2).
PotMutex (`realizedPool = 0 ∨ insFronted = 0`): in deployed `realizeFrontedPnl`, fronting is only entered
when `posPnl > rPool`, and `fromR = min(posPnl, rPool)` drains R to 0 whenever `fromIns > 0`; loser
repayments (`creditMarketFromLoser`) refill insurance from `insFronted` before any remainder reaches R.
R > 0 ∧ F > 0 appears unreachable by construction — **inference**, not a proof; not a candidate.

### 3.8 `d5d3ee7` — single-leg Op 13 wind-down close, delete Op 15 — **PRE-FIX BEHAVIOR PRESENT**
Deployed wind-down completion is strictly weaker than v2's:
- `handleClearDeadLeg` (Op 13) only clears a leg when its **entire side's OI is already zero**
  (`SolanaM.require ((← loadU64 mData MktOff.oiLong) == 0)` after settle) — it sweeps residual basis, it cannot close a live leg.
- `handleForceClosePair` (Op 15, deleted in v2) needs **two** portfolios with legs on opposite sides, after
  `windDownSlot + exitWindow`, and requires both proportional reductions to be strictly positive:
  ```
  let redL ← proportionalRawRedU64 q rLegL rMktL oiL
  let redS ← proportionalRawRedU64 q rLegS rMktS oiS
  SolanaM.require (redL > 0 && redS > 0 && …) PErr.invalidParams
  ```
  `proportionalRawRedU64` floors (`mulDiv64`), so a pair whose one leg's proportional reduction rounds to 0
  cannot be force-closed at that `q`.
- There is **no unilateral single-leg close** in the deployed dispatch (24 ops, §3.2). A leg whose owner
  never acts, on a side with no pairable opposite leg, blocks `handleResolveMarket`
  (requires `oiLong == oiShort == rawBasisLong == rawBasisShort == activeLegs == 0`) indefinitely.
  Candidate C2 (§6).

### 3.9 `a603814` — bad-debt buffer / Ops 24–25 / drop deficitMode — **N-A (v2 redesign, not a deployed fix)**
Deployed has no `badDebt` field anywhere (`git grep badDebt e3e534d` → 0 files) and no Ops 24/25.
Bad debt in the deployed generation is handled by `deficitMode` escrow + `writeOffShortfall`
(fronted bad debt written off against `insFronted` first; unfronted remainder latches `deficitMode = 1`).
The layout numbers in the commit (Dex 128→136, Market 400→464) are v2-internal; deployed is 208 / 416.

### 3.10 `d6d9c116` — K_SCALE / openCapBps — **BOTH PRE-FIX STATES PRESENT**
- **K_SCALE:** v2 scales the `kLong`/`kShort` price accumulators by 10,000 to cut "reduced-side
  per-oracle-tick rounding bleed by 10,000×". Deployed accumulators are unscaled (`mulDiv64 adlL diff ADL_ONE`
  into `kLong`; gains/losses settled per tick at `POS_SCALE` granularity). The bleed exists in deployed at
  the pre-fix granularity; its direction is solvency-favoring by design (floored gains, ceiled losses —
  the deployed Gap #4B settlement), so this is a user-side dust leak, not a conservation break.
- **openCapBps:** no equivalent exists in deployed code at all (`git grep openCapBps e3e534d` → 0 files;
  no `capBps` in deployed tradeCore). V2 caps open execution at `mark ± min(8×maxMoveBps, imBps−mmBps)`;
  deployed opens are bounded only by margin/IM checks and, for matcher fills, the matcher's own quote.
  Defense-in-depth gap; no direct prize path identified (bilateral trades are mutual-consent; the AMM
  vault's fills are quoted by its own program).

### 3.11 `dcf6996` — openCapBps to matchers / unband reduce-only exits — **PRE-FIX BEHAVIOR PRESENT (matcher generation)**
Deployed matcher (`217e27a`) has no `openCapBps` concept, and its quotes are band-checked against
`[markLo, markHi]`: post-#14, a computed bid/ask outside the band fails closed (`604`). V2's change lets
reduce-only exits execute *unbanded*; in the deployed generation a reduce-only exit whose quote exits the
band simply fails. Consequence class: the AMM vault's inventory-reducing exits can be blocked while Pyth
runs ahead of the mark — a liveness constraint on Prize 5, not a mispricing (the #14 fix removed the
silent band-clamp that used to strip the spread). Candidate C4 (§6).

### 3.12 `06b4f17` — slim core / funding hook / #24 — **#24 PRESENT (§4); rest is redesign**
- **Fix #24:** one line — `storeU64 mData MktOff.insFronted 0` immediately after `STATUS_RESOLVED` is set
  in `handleResolveMarket`. Deployed code is the pre-fix code (§4 deep dive).
- **External funding hook:** v2 replaces built-in funding with an external `fundSign`/`fundE6` hook in Op 4.
  Deployed funding is the built-in engine (`fundingCfg` packed config + `computeBuiltInFunding`) whenever
  `fundingCfg ≠ 0`. Redesign, N-A as a fix (the `fundingCfg == 0` caller-injection surface is §3.6-S9).
- **Slim core (24/25 → 21 ops)** and the lean-svm pin bump: redesign / toolchain, N-A.

---

## 4. Deep dive — issue #24: `handleResolveMarket` leaves `insFronted > 0` when `totalPosPnl > 0`

**Upstream disposition:** opened against the v2 line at `dcf69965`; fixed today in `06b4f172`
("unconditionally zero `MktOff.insFronted` in handleResolveMarket right after STATUS_RESOLVED even when
totalPosPnl > 0", plus regression test `boring_55`). Rated Low by the reporter.

**The deployed code is the pre-fix code — verbatim.** `handleResolveMarket` at `e3e534d` and at
`dcf69965` are byte-identical in body. Neither touches `insFronted`:

```lean
def handleResolveMarket (input : Ptr) : SolanaM Unit := do   -- e3e534d, Program.lean:2140
  …
  SolanaM.require ((← loadU8 mData MktOff.status) == STATUS_WINDDOWN) PErr.invalidStatus
  SolanaM.require (oiLong == 0 && oiShort == 0 && rawBasisLong == 0 && rawBasisShort == 0
                   && activeLegs == 0) PErr.nonzeroOi        -- note: insFronted NOT required zero
  let rPool  ← loadU64 mData MktOff.realizedPool
  let totPnl ← loadU64 mData MktOff.totalPosPnl
  let resNum := if rPool < totPnl then rPool else totPnl
  storeU64 mData MktOff.resolvedNum resNum
  storeU64 mData MktOff.resolvedDen totPnl
  storeU8  mData MktOff.status STATUS_RESOLVED
  sweepResolvedDust dData mData                              -- ← the only insFronted cleanup path
```

The cleanup is conditional. `sweepResolvedDust` (called at the end of both `handleResolveMarket` and
every `handleClaimResolved`):

```lean
def sweepResolvedDust (dData mData : Ptr) : SolanaM Unit := do
  if (← loadU64 mData MktOff.totalPosPnl) == 0 then
    … dust sweep …
    if (← loadU8 mData MktOff.status) == STATUS_RESOLVED then
      storeU64 mData MktOff.insFronted 0                     -- ← zeroed ONLY once totalPosPnl hits 0
```

**State left behind.** If a market resolves with `totalPosPnl > 0` and `insFronted > 0` — the normal case
whenever winners were fronted insurance money that losers haven't fully repaid — the resolved market
carries a phantom insurance receivable (`insFronted > 0`) until the **last** winner claims
(`handleClaimResolved` decrements `totalPosPnl`; the final claim's sweep zeroes `insFronted`). This
matches the percolator-cli devnet observation recorded in `0652b49b`: "RESOLVED with insFronted > 0
until the last claim." If any winner never claims (abandoned portfolio, dust claim not worth the fee),
the stale value persists indefinitely. The v2 fix removes the window entirely by zeroing at resolve time.

**What the stale value does and does not touch in the deployed generation** (all `insFronted` readers in
`Program.lean` @ e3e534d were enumerated):
- `handleDepositInsurance`: share-minting deposits fail fast while `insFronted > 0` on a **non-empty**
  market — but deposits already require status ACTIVE/WINDDOWN, so on a RESOLVED market this gate is
  unreachable. The stale value does not misprice deposits post-resolution.
- `handleWithdrawInsurance`: payout is `⌊burnShares · insurance / totalInsShares⌋` — priced on
  `insurance` only, and the `insFronted == 0` gate applies only when the market is non-empty
  (`if !isEmpty`). A resolved market is empty by ResolveMarket's preconditions, so LP exit is **not**
  blocked by the stale value.
- `handleTombstoneMarket`: requires `insurance == 0 && realizedPool == 0 && totalPosPnl == 0 && …` —
  `insFronted` is **not** among its preconditions, so tombstoning is not blocked either; account close
  zeroes all bytes regardless.
- Fronting repayment (`creditMarketFromLoser`), liquidation write-off (`writeOffShortfall`), and
  realization (`realizeWinnerPnl`) are all ACTIVE/WINDDOWN-phase paths; none runs post-resolution.

**Verdict: PRE-FIX BEHAVIOR PRESENT, impact in the deployed generation is bookkeeping-grade.**
The bug is real and code-identical to the one upstream just fixed, and it leaves a resolved market in a
state the v2 line now treats as invalid — but within the deployed code as written, no post-resolution
operation was found that misprices, overpays, or blocks because of it. It becomes dangerous only in
composition: any *future* deployed-code change (or a reader in another program) that trusts
`ins + insFronted` as NAV on a resolved market would price against a phantom receivable. Prize surface:
the market's insurance pool (Prizes 1/2) is the account whose books carry the stale field; no extraction
path from this field alone was identified in source. Candidate C3 (§6) — rehearsal must produce a
concrete blocked or mispriced operation, or this stays a Low.

---

## 5. Audit findings F-01…F-06 re-checked against the deployed generation (`e3e534d`)

The clawd-audit findings were produced against the v2 line at `d6d9c116`. Verdicts below are against
the **deployed** source. (F-07 is the deployed/v2 divergence itself — §1.)

| Finding | Verdict @ e3e534d | Evidence |
|---|---|---|
| **F-01** Bytecode↔theorem link is a hypothesis; pinned hash in no statement | **PRESENT — stronger** | At `e3e534d` the tree contains **no ELF hash at all** (`git grep 0cd5124b e3e534d` → no files) and no `MainnetFacts` module; the deployed generation's theorems (`BountyProofs`, `Round4DispatchProofs`, …) are statements about the Lean term `Program.dispatch` with zero byte-level binding. Pins were added by the Dec 2–3 Verify-suite commits (pointing at the true deployed hashes), then flipped to never-deployed v2 hashes at `74d0e1b`. The v2 theorem `mainnet_bounty_not_claimable` (Composition.lean:728) does not exist in the deployed generation's tree at all (`git grep` → 0 files). |
| **F-02** Keeper hypothesis is per-record zero shortfall; nothing derives it from cadence | **N-A as stated** | No `settleRecords`, `keeper_hypothesis`, or ProofB machinery exists at `e3e534d` (grep: 0 files; "keeper" appears only in `PercolatorVault.lean`). The deployed generation makes no equivalent headline claim to undercut. |
| **F-03** Wind-down liveness starts from an unestablished invariant | **N-A as stated; deployed analogue PRESENT** | `WindDownReadyInv` / ProofC do not exist at `e3e534d`. But the underlying question — can wind-down always reach resolution? — has a concrete negative code path in the deployed generation: no unilateral single-leg close exists (§3.8), so reachability of the RESOLVED state depends on every leg owner acting or being pairable. See C2. |
| **F-04** "Unconditional" insurance cash floor is conditional on its environment | **N-A as stated** | The `InsuranceModule` program and its `LinkedInsTrace`/`CoreMktStep` machinery were created by `ba9b7d8f` (Dec 6) and do not exist in the deployed generation; deployed insurance is in-core with directly readable gates (§4). |
| **F-05** "Exact same percentage cut" vs running-ratio payout | **PRESENT** | Deployed `realizeWinnerPnl` deficit branch pays `haircutPayoutU64 posPnl rPool totPnl` at refresh time, then decrements `totalPosPnl` (and `realizedPool` by the payout) per claim — the exact running-ratio semantics of the audit's model. The audit's counterexample reproduces arithmetically against this code: claims `[1,1,1]` against R=2, T=3 pay `[0,1,1]` (first claimant gets 0, later claimants more). Order-independent payment exists only on the post-resolution path (`handleClaimResolved` uses the frozen `resolvedNum/resolvedDen`). Impact remains dust-class (base units), as upstream rated it. |
| **F-06** K-slot survival proven for every-slot price paths only | **PRESENT** | Deployed `handleUpdateOracle` @ e3e534d: `effMaxMove := if curSlot == lastSlot + 1 && rawMaxMove > 1 then rawMaxMove >>> 1 else rawMaxMove`. The half-step applies **only** to an update exactly one slot after the previous; any skipped slot restores the full `maxMoveBps` (100 bps on both prize markets, per manifest) — the same code shape the audit flagged in the v2 tree (Program.lean:1047–1049 there). This core clamp is the enforcement point every oracle update passes through. Spec-gap class (the audit assessed the survival conclusion likely still holds at 5% MM); see C5. |

---

## 6. Ranked candidates for the next phase (LiteSVM rehearsal against the deployed ELFs in `elfs/`)

Ranking weighs: presence in deployed code (proven above) × reachability on the two prize markets ×
value at risk. "Rehearsal must demonstrate" is the bar before anything is called a claim. Inference is marked.

| # | Candidate | Deployed-code evidence | Prize target | Rehearsal must demonstrate |
|---|---|---|---|---|
| **C1** | **Deficit-mode wind-down freeze** (pre-fix S8, §3.6) | `handleStartWindDown` requires `age > maxStale` only; no `deficitMode` escape. `writeOffShortfall` latches `deficitMode = 1` on unfronted bad debt; `realizeWinnerPnl` escrows winner PnL while any leg's `rawBasis > 0`. | 1/2 insurance + winner claims on both markets (resolution path) | On a LiteSVM fork with the deployed core ELF: (a) latch `deficitMode` via a bankrupt liquidation whose shortfall exceeds fronted cover; (b) keep the oracle fresh (crank every slot) and show `StartWindDown` always fails `oracleNotStale`; (c) show no other op reaches RESOLVED, and escrowed winner PnL cannot exit while a non-flat leg persists. **Class: freeze (README "glory challenge" — credit, no payout) unless an extraction composes with it.** The stuck state needs a leg that never goes flat — an attacker can hold that leg themselves *(inference)*. |
| **C2** | **Wind-down completion block** (pre-fix d5d3ee7/S10 family, §3.8) | Op 13 clears only zero-OI sides; Op 15 needs a live opposite pair + both floored proportional reductions > 0; no unilateral close; ResolveMarket requires all OI/basis/legs zero. | 1/2 (market can never resolve/tombstone once in WINDDOWN); any market that enters wind-down | Construct, in LiteSVM: a WINDDOWN market state from which ResolveMarket is unreachable — e.g. a lone leg with no pairable counter-leg whose owner never acts, or a pair whose every legal `q` makes one side's `proportionalRawRedU64` round to 0. **Trigger caveat:** prize markets enter WINDDOWN only via oracle staleness (keeper outage) — outside attacker control today; both are live-oracle ACTIVE now (§1). |
| **C3** | **Stale `insFronted` after resolution** (issue #24, §4) | Code-identical pre-fix `handleResolveMarket` + conditional `sweepResolvedDust`; stale value persists until last claim, forever if a winner never claims. | 1/2 (insurance bookkeeping) | Resolve a fronted market with `totalPosPnl > 0`, leave one winner unclaimed, then exhibit **one concrete operation** that is blocked or mispriced by `insFronted > 0`. Source review found none post-resolution (§4) — if rehearsal also finds none, this closes as Low/bookkeeping. |
| **C4** | **AMM vault reduce-only exits band-blocked** (pre-fix dcf6996, §3.11) | Deployed matcher fails quotes closed (604) outside `[markLo, markHi]`; no unbanded reduce-only path; no `openCapBps`. | 5 (AMM vault LP `FZ2C…`) | Drive the feed ≥ one band-width ahead of the mark in LiteSVM and show the vault's inventory-reducing fills failing (604) while non-reducing flow is also blocked — i.e. the vault cannot de-risk; then show whether any counterparty extracts value from the stuck inventory, or whether this is liveness-only. |
| **C5** | **Skip-slot clamp travel** (F-06, §5) | `effMaxMove` halves only at `dt == 1`; full 100 bps after any skipped slot; one update per slot enforced (`curSlot > lastSlot`). | 4/5 via mark movement (trades against the vault at a moved mark) | Quantify worst-case mark travel over K slots under adversarial cadence (post Pyth update + crank — both permissionless) vs the every-slot path, against the markets' MM; then show a vault fill at the travelled mark that extracts more than the spread/surcharge model allows. Spec-gap class; extraction unproven *(inference)*. |
| **C6** | **Running-ratio haircut order dependence** (F-05, §5) | `realizeWinnerPnl` deficit branch arithmetic (§5). | any deficit market | Already demonstrated arithmetically; rehearsal only needs to confirm the compiled ELF matches the source formula. Dust-class; listed for completeness, not prize-moving. |

**Checked and cleared (not candidates):** unbounded insurance fronting (deployed is cumulatively
`maxFrontBps`-bounded, §3.4); PotMutex violation (§3.7, appears unreachable by construction — inference);
S9 external funding on the prize markets (their `fundingCfg ≠ 0`, §3.6); DepositInsurance on resolved
markets (status-gated already, §3.6).

---

## 7. Open unknowns

1. **`4fcb8ac` "audit items 1/2/4/5"** are not itemized in the commit message; not mapped to deployed code.
2. **Unexamined parts of `1ec11db`:** S4 (InitDex vault-PDA `isSigner` check — genesis-time, DEX already
   exists), S5/S6 peripheral-program items, `minMm` floors in `syncLegMargins`/`verifyLegFreshAgainstMkt`,
   and the deployed matcher generation's Hawkes/toxic-EWMA write gating (the v2 item gates EWMA writes on
   authenticated flow; whether the `217e27a` matcher's vol/toxic state can be moved by unauthenticated
   flow was not diffed here). The deployed matcher does carry toxic-flow/vol EWMA state
   (`toxicFlowMaxBps`, `ewmaDecaySlots` in its Layout) — worth a dedicated pass.
3. **lean-svm build version discrepancy:** percolator-cli README says the deployed binaries were built
   with lean-svm `8abb4ca`; the pre-flip `MainnetFacts` header says `a49cc65`. Immaterial to the verified
   hashes (§1) but unresolved as provenance.
4. **BTC prize market's `rewardBps`** was not in the retrieved manifest lines (ETH = 10000). Affects only §3.3's completeness.
5. **Adapter internals not diffed.** This pack diffs the core and matcher. The `oracle_adapter` program's
   own stepping (it is the `oracleAuth` signer; the core clamp in §5/F-06 is downstream of it) was not
   compared against its post-deployment history — the adapter source did not change between `e3e534d` and
   `217e27a`, and no adapter-specific fix commit appears in the 25-commit inventory, but a dedicated
   adapter pass has not been run.
6. **Current-state caveat:** §1's market snapshot is a single finalized read (slot 478,643,508). Both
   markets are ACTIVE with live oracles, `deficitMode = 0`, `insFronted = 0` — every candidate above
   requires first *reaching* its precondition state on mainnet; none is pre-armed.
7. **ELF/source correspondence:** on-chain hashes match the e3e534d-generation pins exactly, and upstream
   asserts byte-identical builds from `e3e534d`/`0859119`/`c63ba59`/`d27ae6d` (core/adapter/reward) and
   `217e27a` (matcher). This pack did not independently rebuild the deployed ELFs from source
   (the audit's bit-for-bit reproduction covered the *v2* binaries at `d6d9c116`). Source-level verdicts
   therefore inherit upstream's build-reproducibility claim for the deployed generation — flagged, not hidden.
