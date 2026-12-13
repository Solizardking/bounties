# MAINNET-PLAN-PRIZE4.md — Percolator Round 5, Prize 4 (user cross position)

**Target:** portfolio `9vtoSvrhv5vw7qt6oUdBw835B4pejrmbjWmie3uz2RMh`
**Built:** 2026-12-07 ~13:15 EST. **Method:** deployed-source trace (`src-e3e534d/`, matcher `217e27a`) + read-only mainnet reads via `helius_mainnet_rpc.py` at finalized slots 478,683,995–478,684,308. **No transactions were built for signing, none submitted, nothing signed.**

---

## VERDICT — NOT EXECUTABLE. Prize 4 no longer exists on-chain, and the lead candidate was never an extraction primitive.

Two independent reasons, either one sufficient:

1. **The live state is gone.** Between the diff pack's read (finalized slot 478,643,508, ~12:42 EST: both markets ACTIVE) and this plan's reads (~13:15 EST), the operator wound the entire prize complex down: oracle cranks stopped, staleness lapsed, both markets entered WINDDOWN and were RESOLVED, every leg was cleared, and the Prize 4 portfolio's capital was withdrawn and the account **closed** — by the operator key `A3Mu2nQdjJXhJkuUDBbF2BdvgDs5KodNE9XsetXNMrCK` (the disclosed upgrade authority), fee payer on the portfolio's final transactions. There is no position left to capture.
2. **C5 was timing-only even when the markets were live.** The crank is permissionless, but the price is not attacker-chosen: it is parsed from the pinned Pyth `PriceUpdateV2` feed account and clamped by the core. The skip-slot asymmetry changes only the *size of a single step* (100 bps vs 50 bps), not the sustained travel rate (≈50 bps/slot either way), and a single 100 bps step is 1/6 of the markets' 600 bps maintenance margin. No deployed code path pays a cranker, and no path transfers a liquidated leg's margin to the party who moved the mark. Expected extraction from C5 arithmetic alone: **0** (see §3).

**Capital required: 0. Expected capture: 0. Transactions for the dev to sign: none (see §5).**

**Amendment (2026-12-07 ~13:16 EST):** a co-lead mechanism — issue #30 (core Op 22 + matcher Op 2
EWMA/VPIN poison) — was verified in the deployed source and against live ctx state and is assessed in
full in **§6**. It is a real deployed-code flaw (unlike C5, the state mutation itself works exactly as
filed), but it does not revive Prize 4 (it cannot touch that portfolio, which is closed anyway) and it
cannot monetize against Prize 5 either: the AMM portfolio `FZ2C2kHZAumbmW4fSTgPbFbYYsHEwGEoBNDzVSW5UUCQ`
has **also been closed**, both markets are RESOLVED, and even on live markets the distortion it buys is
≤ ~23 bps on fills capped at ≈ $95 — dust-class, below the cost of harvesting it.

---

## 1. Oracle write path — who can move the mark (deployed source)

### 1.1 Core gate: only `oracleAuth` can update, price is instruction-supplied but signer-gated

`Program.lean @ e3e534d`, `handleUpdateOracle` (the core's Op `updateOracle`):

```lean
def handleUpdateOracle (input : Ptr) : SolanaM Unit := do
  let (mkt, oracleAuth, ix, progId) ← parseStrict2 input PErr.aliasedAccounts
  requireSigner oracleAuth; requireWritable mkt
  SolanaM.require ((← loadU8 mData MktOff.status) == STATUS_ACTIVE) PErr.invalidStatus
  requireKeyEq (AccountView.keyPtr oracleAuth) (mData + MktOff.oracleAuth) PErr.unauthorized
  let curSlot ← getClockSlot
  let lastSlot ← loadU64 mData MktOff.lastOracleSlot
  SolanaM.require (curSlot > lastSlot) PErr.oracleSameSlot        -- strictly 1 step per slot
  let newPrice ← loadU64 ix.ptr 1                                -- price comes from ix data…
  …
  let effMaxMove :=
    if curSlot == lastSlot + 1 && rawMaxMove > 1 then rawMaxMove >>> 1 else rawMaxMove
  let maxAllowed ← mulDiv64 oldPrice effMaxMove BPS_DEN
  …
  SolanaM.require (diff <= maxAllowed) PErr.oracleClamp          -- …but clamped to the mark
```

The core itself reads **no feed**. It trusts whoever holds `MktOff.oracleAuth`. There is no admin
rotation: Op 3 `handleUpdateMarketAuth` is permanently disabled (`SolanaM.fail PErr.unauthorized`,
"100% adminless markets"), so `oracleAuth` can never be reassigned or seized.

### 1.2 The `oracleAuth` holder is the adapter PDA — and its crank is permissionless but feed-pinned

On both prize markets, `oracleAuth` is an OracleAdapter PDA (live read, §2):
BTC `CB8HJt554EkZyqnVi86dj32uX75DScTYF2gJDmZuSAZD`, ETH `FFNcaoKdB68cGVPZo5WFzTY4S64dYH9KwTR6PxzZu5QY`.

`OracleAdapter.lean @ e3e534d`, Op 1 `handleCrank` — docstring: *"100% Permissionless `Crank`"*. The
handler requires **no signer at all** from the caller (`parseIxOnly`; the five accounts are checked
for non-duplication, owner, and pinned keys only). It then:

1. Parses the price from the adapter's **pinned** feed account via `parseOracleFeed`, which enforces
   account key == `AdpOff.feedAccount`, owner == `AdpOff.feedOwner`, and (flag `FLAG_PIN_FID` set on
   both markets) the pinned 32-byte Pyth `feed_id`. For PythV2 it additionally requires
   `verification_level == Full`, publish-time staleness ≤ `maxFeedAge`, and confidence ≤ `maxConfBps`.
2. Computes the step with `computeCrankStep`: `newP = oldP ± min(|feedPrice − oldP|, maxAllowed)`
   with the same `effMaxMove` halving at `dt == 1` — the adapter pre-clamps identically to the core.
3. CPIs `percolator::UpdateOracle` with the oracleAuth PDA signing via `sysInvokeSignedC`
   (seeds = adapter account key + `pdaBump`).

The adapter's other ops are dead ends: Op 2 `handleInitEwma`, Op 3 `handlePushEwmaMark`
("zero operator price-walk surface"), Op 4 `handleBurnAdmin` all `fail PErr.unauthorized`. EWMA is
disabled on both prize adapters (`ewmaAlphaBps = 0`, pass-through), no quote/ratio leg
(`flags = 2` = pin-feed-id only).

**Oracle verdict:** anyone could crank, nobody could choose the price. The mark could only ever move
*toward the genuine Pyth spot price*, at most 100 bps per crank and at most one crank per slot. The
only attacker-controlled variable was **when** to crank — i.e., whether a genuine spot move landed
on the mark in 50 bps steps or in one 100 bps step after a ≥1-slot gap. That is the whole of C5.

### 1.3 Live adapter configuration (read-only, finalized)

| Field | BTC market adapter `4HR2xFz3Vwkn6dMgycw6bz3AcEqc5oYCBvoSRGssW1Ks` | ETH market adapter `A1ToqVrH6XD7iosT64CjFRNuowuxfHhaToysa8m7vace` |
|---|---|---|
| feedType | 1 (PythV2) | 1 (PythV2) |
| flags | 2 (pin feed_id) | 2 (pin feed_id) |
| feedAccount | `GJ2bfPSgXcEBWMfuFXicboWqWf75Xy4dESX36ojBciNV` | `6YhCw6hZwkQQ22MtYeXn7zLwGRKqM1AUCTLkSiMpuuA9` |
| feedOwner | `rec5EKMGg6MxZYaMdyBfgwp4d5rB9T1VQH5pJv5LtFJ` (Pyth receiver) | same |
| feedId | `e62df6c8…4a415b43` (Pyth BTC/USD) | `ff61491a…634fd0ace` (Pyth ETH/USD) |
| maxFeedAge | 60 (s, Pyth) | 60 |
| maxConfBps | 50 | 50 |
| ewmaAlphaBps | 0 (off) | 0 (off) |

---

## 2. Live state — the wind-down already happened (read-only, finalized slots 478,683,995–478,684,308)

### 2.1 Timeline reconstructed from chain state + the portfolio's signature history

| Slot | Event |
|---|---|
| 478,643,508 (diff pack, ~12:42 EST) | Both markets ACTIVE. BTC: insurance 1,394,400,000, totalPosPnl 1,102,922, OI 3001/3001, 7 active legs. ETH: insurance 1,388,400,000, OI 0/0. |
| 478,673,764 / 478,673,802 | Last oracle cranks (BTC / ETH `lastOracleSlot`). Cranking then stopped. |
| 478,682,773 (BTC), 478,682,819 (ETH) | `windDownSlot` set — staleness lapsed (`curSlot − lastOracleSlot > maxStaleness = 9000`), `StartWindDown` executed. This is exactly the C1/C2 trigger the diff pack flagged as "outside attacker control today" — it fired on its own. |
| 478,682,789–478,682,799 | Prize 4 portfolio leg ops (fee payer `A3Mu2nQdjJ…`) clearing its legs in wind-down. |
| 478,682,889 | Final Prize 4 tx (fee payer `A3Mu2nQdjJ…`): withdraw event logs amount **147,290,633** base units (147.29 USDC) out of the portfolio, then the portfolio account is closed. |
| 478,683,995+ (this plan) | Both markets `status = 2 (RESOLVED)`, OI 0/0, activeLegs 0. Prize 4 account: `getAccountInfo → null` (does not exist). |

### 2.2 Market state now (e3e534d `MktOff` decode; USDC base units)

| Field | BTC `4EWHoCLweWAbb1DZ2sUfLRLnL9xvNJEwhnekaV7qthAp` (id 1) | ETH `74R9JRiAPgt1J7Aq9UVS2uhzY8hNds6J5tEjGwqAbB16` (id 6) |
|---|---|---|
| status | 2 RESOLVED | 2 RESOLVED |
| deficitMode | 0 | 0 |
| markPrice (frozen) | 47,316,142,610 (≈ $47,316.14) | 1,452,637,321 (≈ $1,452.64) |
| lastOracleSlot | 478,673,764 | 478,673,802 |
| windDownSlot / exitWindow | 478,682,773 / 10 | 478,682,819 / 10 |
| maxStaleness | 9000 | 9000 |
| imBps / mmBps / liqFeeBps | 1000 / 600 / 50 | 1000 / 600 / 50 |
| tradeFeeBps / rewardBps | 2 / 10000 | 2 / 10000 |
| maxMoveBps | 100 | 100 |
| maxFrontBps | 0 | 0 |
| fundingCfg | 405324395992842340 (baseIntE6 100, deadbandE6 500, maxFund8hBps 100, decaySlots 1440) — built-in funding, `fundE6` injection rejected | same |
| insurance | 6,004,578 | 0 |
| totalInsShares | 6,000,000 | 0 |
| insFronted / totalPosPnl / realizedPool | 0 / 0 / 0 | 0 / 0 / 0 |
| resolvedNum / resolvedDen | 0 / 0 (nothing was outstanding at resolution) | 0 / 0 |
| OI L/S, rawBasis L/S, activeLegs | 0 / 0, 0 / 0, 0 | 0 / 0, 0 / 0, 0 |
| rewardAccrued | 227,995 (claimable only by `rewardRecipient` PDA `5sLxvxpiby1aCAYgten2XYv2CFM4eGXHpos9scsqPj2m`) | 83,237 (recipient `FAGAXqJ965gpxLEUK8MK45GcamCFgbgTaTpUkiZD4BWk`) |
| oracleAuth | `CB8HJt554EkZyqnVi86dj32uX75DScTYF2gJDmZuSAZD` | `FFNcaoKdB68cGVPZo5WFzTY4S64dYH9KwTR6PxzZu5QY` |

### 2.3 Prize 4 portfolio and DEX/vault now

- **Portfolio `9vtoSvrhv5vw7qt6oUdBw835B4pejrmbjWmie3uz2RMh`: account does not exist**
  (`getAccountInfo` value `null` at slot 478,684,278). No legs, no capital, nothing to decode —
  it was withdrawn (147.29 USDC logged) and closed by its operator in the wind-down window.
  Its earlier state (diff-pack era) is moot: whatever legs it held were settled during wind-down
  under the deployed rules, by its own operator's transactions.
- **DEX** `6ogqEo6qbCY5dmjkBQNXntoESE4HDHwKQGnushbPysFn`: vaultBalance 98,964,802;
  totalCapital 92,648,992 (other portfolios — 65 created, `nextPortfolioId = 65`);
  totalInsurance 6,004,578; totalResidual 0; totalSurplus 0; totalRewards 311,232.
- **SPL vault** `6QpiiVPG5vZxuecBpfanwaJk5n3ppmfn4DHGx4ud8xoU` (USDC `EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v`):
  actual token balance **98,964,802 = vaultBalance exactly**. Conservation `V == C + I + R + S + totalRewards`
  holds to the base unit: 92,648,992 + 6,004,578 + 0 + 0 + 311,232 = 98,964,802. No break, no skim
  left on the table by the wind-down.

---

## 3. Candidate assessment against the deployed code and the (former) live state

### 3.1 C5 (F-06 skip-slot clamp travel) — the arithmetic, and why it never paid

With `maxMoveBps = 100` on both prize markets:

- Crank every slot (`dt == 1`): step cap = `100 >>> 1` = **50 bps/crank**, 1 crank/slot → ≤ 50 bps/slot sustained.
- Crank after a gap (`dt ≥ 2`): step cap = **100 bps/crank**, but the next crank cannot land until
  the following slot, where `dt == 1` halves again — to repeat a full step you must skip a slot, so
  sustained travel = 100 bps / 2 slots = **50 bps/slot. Identical.**
- The *only* asymmetry is intra-transaction: one crank can move the mark a full 100 bps in a single
  slot transition (e.g. $473.16 on the frozen BTC mark of $47,316.14), where the every-slot path
  would have exposed an intermediate 50 bps mark for one slot.

For that single step to extract value from the Prize 4 portfolio, all of the following had to hold
simultaneously — and none did:

1. A genuine Pyth spot move ≥ 100 bps in the adverse direction inside the gap (the attacker cannot
   fabricate the price, §1.2) — a market event, not an attacker action.
2. A Prize 4 leg already sitting within 100 bps of its liquidation boundary. Maintenance margin is
   `mmBps = 600` (6%); a 1% step consumes 1/6 of it. The portfolio's legs were small and balanced
   (BTC OI 3001/3001 across 7 legs market-wide; market `totalPosPnl` was 1,102,922 ≈ 1.10 USDC at
   the diff-pack read) — no leg was anywhere near a boundary a 1% step could cross.
3. A deployed path paying the mover. There is none: the crank is not a party to any settlement.
   Per-step ADL settlement in `handleUpdateOracle` is zero-sum between the two sides with floored
   gains / ceiled losses (the "Gap #4B" asymmetric settlement) — rounding dust accrues *to the
   market*, not to the cranker. Liquidation, had it triggered, settles the leg against the market's
   own pools at the mark with `liqFeeBps = 50`; the fee does not route to whoever cranked.

**Expected capture from C5, had it been fired on the live markets: 0 USDC**, plus negative carry
(crank fees). C5 is a proof-coverage gap (F-06), not an extraction primitive. The diff pack rated it
"spec-gap class; extraction unproven (inference)" — the deployed-source trace now settles it:
**not executable as an extraction, on any state of these markets.**

### 3.2 F-05 / C6 (running-ratio haircut) — moot, and was dust

The haircut surface lives in `realizeWinnerPnl`'s deficit branch (pre-resolution, ACTIVE/WINDDOWN
only) and in claim ordering. At resolution both markets carried `totalPosPnl = 0`,
`realizedPool = 0`, `resolvedNum/resolvedDen = 0/0`: there were no winner claims outstanding, no
ratio to run, and no post-resolution claim path that pays anyone anything. While live, the audit's
own counterexample bounded the effect at single base units (`[1,1,1]` claims vs R=2, T=3 paying
`[0,1,1]`). **No Prize 4 path.**

### 3.3 Remaining Prize-4-shaped paths — none

- **ClaimResolved against the portfolio's legs:** the portfolio held whatever claim existed; claims
  are owner-signed for the portfolio's own account, and the account is closed. Nothing is claimable
  by a third party, and `totalPosPnl = 0` means the claim value was 0 anyway.
- **ForceClosePair / ClearDeadLeg compositions (C2):** wind-down completed without them mattering;
  markets are RESOLVED, both handlers are status-gated to WINDDOWN.
- **Insurance-side residue (BTC 6,004,578 vs 6,000,000 shares):** that is Prize 1's surface (LP
  receipt holder withdraws pro-rata), not Prize 4, and withdrawing it requires the receipt owner's
  signature — it is not capturable by us.
- **Reward accrual (311,232 total):** claimable only by the per-market `rewardRecipient` PDAs
  (reward program) — Prize 3/reward surface, not Prize 4, and not third-party capturable.

**Prize 4 has no live path. The position was settled and the account closed by its operator before
any plan could be fired.**

---

## 4. The exact sequence — as it would have applied to a live market, and the abort checks that now fail

For the record, the only sequence C5 ever contemplated (all instructions on the *adapter* program
`BTJX41YamU8Y74FCcUGMGbjxwamrc2artBUvViF9Tyoz` and core `EUj4Jj8SY3MpkboazJWLeUMmZjCAwwaUhkAGXZQNfLnB`):

1. (Optional, anyone) Post a fresh Pyth `PriceUpdateV2` for feed `e62df6c8…` via the Pyth receiver
   — required only because `maxFeedAge = 60s`; the price in it is Pyth's, not ours.
2. Wait ≥ 2 slots after the market's `lastOracleSlot` (the "skip").
3. Adapter Op 1 `Crank` — accounts: `[adapter, market, feedAccount, oracleAuthPda, coreProgram]`
   (+ quote feed if flagged; not flagged here), data = `[1]`. Effect: mark steps ≤ 100 bps toward spot.
4. Repeat 2–3 to walk the mark; interleave own-portfolio trades (core Op trade via matcher) hoping
   the walked mark misprices a fill against the Prize 4 legs.

Step 4 is where the plan dies on the arithmetic of §3.1: fills settle against the same accumulators
that settle everyone else, at a mark that only ever converged to real spot. There is no step in the
deployed dispatch that converts "I cranked after a gap" into a transfer from the Prize 4 portfolio.

**Abort conditions — re-verify immediately before any firing. Every one currently FAILS:**

| # | Check | Required | Actual (finalized ~478,684,308) |
|---|---|---|---|
| A1 | BTC market status | 0 (ACTIVE) | **2 (RESOLVED)** |
| A2 | ETH market status | 0 (ACTIVE) | **2 (RESOLVED)** |
| A3 | Prize 4 portfolio exists, legs open | account present, `legCount > 0` | **account closed (null)** |
| A4 | A target leg within 100 bps of liquidation boundary | yes | **no legs exist** |
| A5 | Genuine spot move ≥ 100 bps pending in feed | yes | **moot — markets resolved, `handleUpdateOracle` requires ACTIVE** |
| A6 | Conservation break or mispriced pool to capture | present | **none — V == C+I+R+S+F exact** |

---

## 5. Signing boundary — what the dev would be asked to sign

**Nothing.** There is no transaction list for Prize 4:

- **Transactions to sign, in order:** *(empty — no executable plan exists)*
- **Total capital at risk:** 0 SOL, 0 USDC.
- **Capital required if the dev nonetheless wants crank transactions fired** (e.g. for the
  freeze/glory sequence later in the program): not applicable to Prize 4 — `handleUpdateOracle`
  rejects non-ACTIVE markets (`PErr.invalidStatus`), so even a crank is now a guaranteed-failed
  transaction on both prize markets. Do not sign any Prize 4 transaction anyone presents as live;
  on current chain state it cannot succeed.

**Bottom line for the sequence (Prize 4 → 5 → glory):** Prize 4 is closed out — by the operator,
not by a rival capture we can identify, and not by us. The value that was in it (147.29 USDC of
capital plus its settled legs) left with its owner during a by-the-book wind-down. Recommend
re-aiming the mainnet phase at Prize 5 with fresh live reads before assuming its state survived
the same wind-down — the AMM vault portfolio sits on this same DEX, and this complex has now shown
it can go from ACTIVE to fully resolved inside a single oracle-staleness window (~9,000 slots ≈ 1 hour).

---

## 6. Co-lead — issue #30: Op 22 binding + matcher Op 2 EWMA/VPIN poison

**Source:** percolator-lean issue #30 (filed by dcccrypto against v2 `06b4f17`, with a compiling Lean
witness, `OracleAmmOp2Witness.lean`). **Independently re-verified here against the deployed
generation** (`src-e3e534d` core, `src-217e27a` matcher — the deployed matcher binary) and against
live ctx state at finalized slot 478,685,416. **The mechanism is real in the deployed code — every
half of it. What fails is the monetization, on current state and on size.**

### 6.1 Mechanism, as verified in deployed source

**Half 1 — bind any ctx (core Op 22).** `Program.lean @ e3e534d:2315`, `handleSetPortfolioMatcher`:

```lean
  requireSigner owner; requireWritable pfl
  checkOwnedMagic pfl progId PflOff.size MAGIC_PORTFOLIO
  requireKeyEq (AccountView.keyPtr owner) (fData + PflOff.owner) PErr.ownerMismatch
  if n >= 3 then
    let mc ← AccountView.nextCursor owner
    requireNonDup mc
    pubkeyCopy (fData + PflOff.matcherCtx) (AccountView.keyPtr mc)   -- ← ANY key, zero validation
```

The only checks are: the signer owns the portfolio being bound. The `matcherCtx` account itself is
never inspected — no owner check, no magic check, no dex check, no consent from the ctx or its LP.

**Half 2 — rewrite AMM state (matcher Op 2, direct).** `OracleAmmMatcher.lean @ 217e27a`,
`handleOracleAmmQuote` (Op 2): `parseStrict3` — **no signer required on any account**. The passed
portfolio is validated only as: owner == core program (`ctx.percolatorProg`), dataLen == 976,
magic == `PFLO`, and `PflOff.matcherCtx == ctx.key`. There is **no check that the portfolio is the
AMM's LP portfolio, no portfolio-owner check, and no dex check in the deployed handler at all** (the
v2 line's `dex` pin the issue mentions does not exist in `AmmOff` at `217e27a` — the deployed checks
are strictly weaker than the ones the issue audited). `LimitMatcher` closed this route in #16 by
checking `lpPfl.owner == ctx.owner`; `OracleAmmMatcher` never got an equivalent.

Inside `oracleAmmQuoteBody` (deployed line ~1057), the EWMA write gate is:

```lean
  if decaySlots > 0 && (authMag > 0 || feedP != prevP || prevSlot == 0) then
    storeU64 sPtr AmmSlotOff.lastFeedPrice  feedP
    storeU64 sPtr AmmSlotOff.lastQuoteSlot  curSlot
    storeU32 sPtr AmmSlotOff.volEwmaBps     curVol
    storeU32 sPtr AmmSlotOff.flowEwmaBiased curFlow
    storeU64 sPtr AmmSlotOff.lastAmmInv     ammInv      -- ← from the PASSED portfolio
    storeU8  sPtr AmmSlotOff.lastAmmSide    ammSide     -- ← from the PASSED portfolio
```

broader than v2 in two ways: (i) a feed move alone (`feedP != prevP`) opens the gate even with
`authMag == 0`, and the `lastAmmInv`/`lastAmmSide` overwrite still uses the *passed* portfolio's
inventory — so a flat attacker portfolio plus any feed tick erases the AMM's recorded inventory;
(ii) with a crafted inventory mismatch, `authMag = ammAuthFlowMag(stored, passed) > 0` also drags
`flowEwmaBiased` by `flowStep = authMag × FLOW_ZERO / maxInvQty` in the direction the mismatch
implies. The issue's witness (stored SHORT 500,000, passed flat) flipped all six fields and moved
the flow bias from +500,000 to −16,666 around `FLOW_ZERO = 1,000,000`. The deployed code reproduces
that behavior exactly — the T8K "unauthenticated vol invariance" docstring at deployed line ~851
("Direct unauthenticated `Op 2` calls with 0 real fill see `authMag == 0`") is simply false for any
portfolio whose inventory differs from the stored one, which any attacker can arrange via Half 1.

One precision the plan must keep: **skew and impact in a real quote are computed from the live
`lpPfl` the core passes during a real `TradeWithMatcher`** (`ammInv` is read from that portfolio in
the quote body), *not* from the poisoned `lastAmmInv`. The poison's carry into real quotes is
exactly two terms, both persisted EWMA state:

- `volPad = min(volEwmaBps × volMultBps / 10_000, toxicFlowMaxBps)` — charged on every
  inventory-increasing fill, either direction;
- `toxicPad = min(|flowBias| × toxicFlowMaxBps / FLOW_ZERO, toxicFlowMaxBps)` — charged only when
  the taker's direction matches the bias sign (buys pay when bias > 0, sells pay when bias < 0).

plus second-order effects via the poisoned `lastFeedPrice` (next call's `instVol` baseline) and the
`lastAmmInv` desync itself (the *next* poison or real fill computes `authMag` against the fake
stored inventory, so a real AMM fill after a poison registers a phantom flow of the desync size).

### 6.2 Live AMM ctx state (read-only, finalized slot 478,685,416)

Two ctx accounts exist on the deployed matcher `D9P5AejHuUh2ztuiGsey4qdBiUnMYwYN3SrGDr1ZAgo7`,
both `allowedMarkets = [1, 6]`, both with the gate precondition **`ewmaDecaySlots = 150 > 0` — the
poison is live wherever these ctxs are used**:

| Field | Prize ctx `WhYr5qxzNofkjywttnqFUTD7cbFSHXWqaEDHC2SWCcD` (the ctx named in the Prize 5 bounty terms) | Older ctx `9Uma1UzFPj3oV1snyR9XqGWs4pCSa36aquQBpwJbDYtJ` |
|---|---|---|
| seq / paused | 6 / 0 | 736 / 0 |
| baseSpreadBps / reduceSpreadBps | 5 / 5 | 5 / 5 |
| maxSkewBps / crossBetaBps | 1 / 1 | 1 / 1 |
| impactBps / quadImpactBps | 5 / 20 | 5 / 20 |
| confMultBps | 10000 | 10000 |
| basisSurchargeBps | 10000 | 10000 |
| maxUtilBps | 20000 | 20000 |
| **toxicFlowMaxBps** | **20** | **20** |
| **volMultBps** | **5000** | **5000** |
| **ewmaDecaySlots** | **150** | **150** |

Per-market slots on the prize ctx `WhYr…`:

| Slot | feed | maxInvQty / maxFillQty | lastFeedPrice | lastQuoteSlot | volEwmaBps | flowEwmaBiased (bias) | lastAmmInv / Side |
|---|---|---|---|---|---|---|---|
| BTC (mid 1) | PythV2 `GJ2bfPSg…` (pinned, flags=1) | 13,700 / 2,000 | 47,057.571216 | 478,410,140 | **116** | 1,135,999 (**+135,999 buy bias**) | 2,170 / SHORT |
| ETH (mid 6) | PythV2 `6YhCw6hZ…` (pinned, flags=1) | 492,000 / 50,000 | 1,444.603505 | 478,276,281 | 12 | 1,000,000 (neutral) | 0 / FLAT |

(Quantities are POS_SCALE E6 units: BTC fill cap 2,000 = 0.002 BTC ≈ $94.63 at the frozen mark;
ETH fill cap 50,000 = 0.05 ETH ≈ $72.63. The older ctx carries stale deploy-era state —
BTC SHORT 2,200, ETH LONG 100,000 — and Custom feeds; it is not the prize ctx.)

### 6.3 Quote-distortion arithmetic — what the poison buys, in dollars

Worked on the prize ctx, BTC slot, at the frozen mark $47,316.14 (the numbers barely move at any
recent mark):

1. **Flow-bias flip.** Pass a flat portfolio against stored (SHORT, 2,170):
   `authMag = 2,170`; `flowStep = 2,170 × 1,000,000 / 13,700 = 158,394`; direction = sell
   (SHORT→FLAT reads as taker buying… the deployed `ammAuthFlowIsBuy` returns `false` for
   SHORT→FLAT, i.e. the step subtracts). Bias moves +135,999 → ≈ **−22,395** (pre-decay).
   Quote effect: taker buys stop paying `toxicPad` of `135,999 × 20 / 1,000,000 ≈ 2.72 bps` and
   taker sells start paying ≈ 0.45 bps. **Net swing to the attacker on their chosen side: ≈ 2.7 bps.**
2. **Vol-pad zeroing.** Current `volEwmaBps = 116` → `volPad = min(116 × 5000/10,000, 20) = 20 bps`
   (at cap) on every increasing fill. Because `lastQuoteSlot` is ~275k slots old (≫ decay 150), a
   poison call made while the feed sits at `lastFeedPrice` (instVol = 0) writes `volEwmaBps ≈ 0` and
   re-stamps `lastFeedPrice`; an immediate follow-up trade then sees `volPad ≈ 0`.
   **Swing: the full 20 bps** — the single biggest lever, and still small.
3. **Total best-case edge swing ≈ 23 bps of fill notional**, on fills hard-capped at ≈ $94.63 (BTC)
   / $72.63 (ETH) per trade: **≤ ~$0.22 / ~$0.17 gross per fill**, before the surviving edge terms
   (base spread 5 bps + impact 5 bps + skew — none of which the poison touches), before core trade
   fees, and before paying edge again on the exit fill. Cycling is further capped by `maxInvQty`
   (BTC: 13,700 units ≈ $648 of total AMM inventory) and by state perishability: any real quote
   after a feed move re-seeds `instVol`, and the bias/vol state decays over 150 slots. Harvesting
   $1 of gross surcharge relief needs ~5 max-size fills; net of the round-trip's own costs it is
   **negative**. This is a real flaw with a dust-class payoff on this deployment's parameters —
   `toxicFlowMaxBps = 20` is simply too small, and the fill caps too tight, for the poison to move
   money. (On a deployment with `toxicFlowMaxBps` in the hundreds and institutional fill caps, the
   same code would be a genuine extraction. Parameterization is what saves this one.)

### 6.4 Can it hit Prize 4? Can it extract Prize 5?

**Prize 4 — no, structurally.** The poison writes *matcher ctx* state. The Prize 4 portfolio's legs
settle only through core ops on that portfolio (owner-signed trades/withdrawals, or liquidation
against market pools). Nothing in Op 2 reads or writes a victim portfolio — the only portfolio it
touches is the one the caller passes. A poisoned ctx could only have affected Prize 4 if Prize 4's
owner had voluntarily traded through that ctx while poisoned, at ≤ ~23 bps of surcharge difference
on their own fills. And it is moot: the Prize 4 account is closed (§2.3).

**Prize 5 — the target is gone too.** The AMM portfolio
`FZ2C2kHZAumbmW4fSTgPbFbYYsHEwGEoBNDzVSW5UUCQ` was read directly at slot 478,685,416:
**the account does not exist** — closed in the same operator wind-down as everything else (§2).
There is no LP capital behind the ctx anymore. Independently, monetization requires a core
`TradeWithMatcher` fill, and `tradeCore` (shared by `Trade`/`TradeWithMatcher`) requires
`st == STATUS_ACTIVE` for opens — both prize markets are RESOLVED, and they are the only two
markets on this DEX (a full `getProgramAccounts` scan of the core returns exactly 2 market
accounts). The poison *write* would still execute today (Op 2 never touches the market account —
you could flip the BTC slot's six fields right now and it would succeed), but it would be writing
state for an AMM that no longer exists, on markets that can never trade again. **No extraction
path, at any capital level.**

### 6.5 Updated bottom line

- **C5 (§3.1):** unchanged — timing-only, feed-pinned, expected capture 0 even when live.
- **Issue #30 poison (§6):** the strongest *code* finding in this plan — a deployed, permissionless,
  persistent state-corruption primitive that falsifies a shipped proof claim (T8K). As a *bounty
  capture* on this deployment it is worth 0: the payoff parameters cap it at dust (≈23 bps × ≤$95
  fills), and the operator's wind-down has since removed both target portfolios and both markets.
- **For the dev's sequence:** Prize 4 and Prize 5 are both closed out. If any mainnet firing remains
  worth doing in this complex, it is the freeze/glory path — and even that has already happened on
  its own (the markets resolved through the ordinary staleness wind-down, §2.1). Recommend confirming
  with fresh reads whether *any* Round 5 surface still exists before preparing further plans, and
  treating issue #30 as a disclosure-grade finding for the private summary to toly: it is exactly the
  class of result the audit exists for, even though the CTF pays nothing for it.
