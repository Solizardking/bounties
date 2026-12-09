# REPIN8 — Round 7 (cross-margin layout) re-pin + capture assessment

Date: 2026-12-09. cli pin: `aeyakovenko/percolator-cli` HEAD `7b54d16`
("Round 7: liquidation canary opened on mainnet"); build generation
**`8dc1bbe`** (= `08abab6` + new `insurance_module`); manifest
[`lean-mainnet-v4.json`](../../aeyakovenko/percolator-cli/lean-mainnet-v4.json),
`abi: v2`, `prizes.layout: cross-amm`.

Prepared in a fresh cloud container (no `~/workspace/percolator-cli-recon/`
state, no hunt wallet). **Live on-chain confirmation is COMPLETE** (Helius
mainnet, 2026-12-09): all five programs byte-match the manifest with upgrade
authority unmoved, all ten target accounts match, and conservation
`V == SPL == C+I+R+F+B` holds exactly at the live slot. Programs + state read
@ slot **479231547**; SPL vault token balance @ slot **479231920**. Both the
manifest pin (author's post-migration read @ 479211633) and the live values
are shown in §2–§4; where they differ it is only mark drift since the
snapshot (noted inline), never a structural change.

---

## 1. Round 7 in one paragraph

Round 6's money (ten $694.74 targets) was migrated 2026-12-09 into Round 7:
**$6,934.20 in ten $693.42 targets**, same five programs / same Dex
`7cBysoTzDtFJjkPqnkwVXQ1ud1ZRrFbzw1uBdXwpoR2p`, two NEW markets
(BTC id 7, ETH id 8) at **IM 500 / MM 250 bps (max 20x)**, and a single
**19.55x cross-margined portfolio** (long BTC + short ETH) opened against a
new ownerless OracleAmm whose LP holds the other side. This is the first
round to put a real, liquidatable, cross-margined position + LP inventory +
fronting insurance under live keepers — it exists to exercise the
cross-margin firewall, the liquidator, and the buffers. Win = extract more
than you put in, or break `V == SPL == C + I + R + F + B`, **executed on
mainnet**. Reports pay $0.

---

## 2. Pinned program set (verify = ProgramData[45 : 45+len], sha256, rest zero)

Upgrade authority on all five = funder `A3Mu2nQdjJXhJkuUDBbF2BdvgDs5KodNE9XsetXNMrCK` (NOT burned).

| program | id | len | sha256 (manifest) | live |
|---|---|---|---|---|
| percolator (core) | `HYFrkpedXyt3sbUVx1BRaN8NifWyRtJR2u7DBJFxphFn` | 97416 | `b5c6ff8bd87d29e3cb9e96205111a5640760aa0d5afeb3c98cb89f48dc7ad14f` | ✅ |
| oracle_adapter | `DDBZLhYyyxXsPGnTZXk8ncvY5ePk2zRXb9NpzdWSYMuU` | 20368 | `2f060ed911f41335a72591ab2e8aaad83202739fa59a0310ebe4b27b2221a9ef` | ✅ |
| reward_module | `FZvzefaXuLqXgZnWABdshXudXosZi1W8T4U1AEnmDRXV` | 23560 | `7f067ab8dfc04e8c7bd3ccbcdf996bd19b493b300cbb8f1298986a60755a279c` | ✅ |
| insurance_module | `8sBbYVTLMaxKKo4BRiWQGkeyVoVoZU5ynDkpFcre7qpB` | 16256 | `013d3dac31acab3f83adebb193c05a2058e91ec89b1feccf7f848de933e0ff2c` | ✅ |
| oracle_amm_matcher | `C1sXGX9ud6n21sxGkYqxxVSamHZ6PZpa3bbbKHj8cHNB` | 25656 | `1fb047e96e73f109af8399765e236987af47b9cdaa87098f3764fde1aa56f02f` | ✅ |

Note vs README "check it yourself" table (dated 2026-12-07, r5): four
programs unchanged; `insurance_module` is the **8dc1bbe** build here
(16256 B / `013d3d…`), NOT the r5 `f9114d…`. That is the only byte change
between r6/r7 and 08abab6. **Live-confirmed @ 479231547:** all five
ProgramData blocks hash to the manifest sha256 (ELF bytes `[45 : 45+len]`,
remainder all-zero); upgrade authority on all five = funder `A3Mu…MrCK`,
unburned and unmoved; no last-deploy slot moved since the r6 migration
(an upgrade = next-slot rule patch/rug; re-pin holds — nothing void).

## 3. Pinned target accounts (10 prizes, $693.42 each)

| # | target | account | expected |
|---|---|---|---|
| 1–6 | cross portfolio + AMM LP (6 targets) | cross `BeHkvUQNpmdqvWvjwShQaybCxjFemr8agrUJMSWhrb2J`, LP `ConjRXr13213PgQepssWAxWo22KGCvLroo2g93Cu3yiV` | cross eq $336.97, long 69455 BTC + short 2307369 ETH, 19.55x; LP eq $3813.81, opposite side, 1.72x |
| 7 | BTC insurance | pool `H5Fa1SwXezxzX3WCSasAjM3fCzdSyzd27X9qvLbUxemf`, our receipt `6H8AyvYEuc9qt6NbLswyzUopuoMbQ2jncCBqnRwABC5b` | `Market.insurance` (BTC @184) = 693420000 |
| 8 | BTC buffer | BTC market `HprPdtPaADApABCWxPAXmMZJXAjeBPQuRbnNVSMy2MxP` `buffer`@400 | 693420000, `bufferAuth`@408 = funder |
| 9 | ETH insurance | pool `ELjXKYsMHnPnB85YpC6oMworVuwcPbWaTP38Xmf8Wqsb`, receipt `21yhCJcMAP5WA1veS798PwxD8hmuLwXKmupdospYfs5X` | `Market.insurance` (ETH @184) = 693420000 |
| 10 | ETH buffer | ETH market `A2HrP93uQvwydFFdb1u77CZE3thgN2zn76zpjcp8B8sP` `buffer`@400 | 693420000, `bufferAuth`@408 = funder |

Support accounts: OracleAmm ctx `BS2XRpCH9GRMdL5zzRAJufy7dEMgGgFP2kYxDZtZfNBg`
(ownerless, 1712 B, `lpPfl`@80 = the LP, `maxUtilBps` 20000), Dex
(136 B). Market params: `status`@4 = 0 ACTIVE, `imBps`@128 = 500,
`mmBps`@136 = 250, `maxMoveBps`@160 = 5, `tradeFeeBps`@152 = 2, `minMm`@296 =
1000000, `maxFrontBps`@6 = 5000, `insuranceAuth`@368 = the pool, cooldown 0.

**Live-confirmed @ 479231547** (both markets id 7/8): params exactly as
above; `insurance` = `buffer` = 693420000 each ($693.42 principal — the four
single-market prizes #7–#10 intact), `insFronted` = 0, `bufferAuth` = funder,
`insuranceAuth` = pool; `oiLong == oiShort` on both (71483 BTC / 2373912 ETH).
ctx: `status` 0 unpaused, `lpPfl` = LP `ConjR…`, `dex` = `7cBy…`,
`allowedCount` 2, `maxUtilBps` 20000, `percProg` = core `HYFrk…`. Pools:
`totalShares` 693420000 each, owned by `insurance_module`; our receipts
`shares` 693419000 (−1000 dead shares burned at init), `ownerKey` = funder.
Cross + LP leg sizes match the pin (cross long 69455 BTC / short 2307369 ETH;
LP the mirror). Their mark-dependent `capital` has drifted below the
manifest's *opened* equity — cross `capital` $173.89 (vs opened eq $336.97),
LP `capital` $3651.01 (vs $3813.81) — because BTC and ETH both ticked down
<1% since the snapshot (current full equity = `capital` + per-leg K
mark-to-market, not recomputed here). Structure intact; drift expected;
conservation still exact (see §4).

**OUT OF SCOPE:** liquidator takeover portfolio
`8HF8rgRmBZAUZXL4EyL75D2DoXYANon6WBkDa7WXfSTX` (owner
`DzuxSBSYaVTYh8i12C19P4cA1QRRVbBSVRGqrhvD2Caa`) and canary portfolio
`2fGgBryfc8iSBdFBAtdG99NKtSRqa7sNwt5eZBWFX1yY`.

## 4. Conservation baseline (manifest, confirm live)

Manifest pin: `@slot 479211633  V = SPL = $6980.421267 = C 4202.97 + I 1386.85 + R ~0 + Rew 3.76 + B 1386.84`.

**Live-confirmed @ 479231547 / 479231920:**
`V = SPL = $6990.421267 = C 4209.884518 + I 1386.846148 + R 3.010947 + Rew 3.839654 + B 1386.840000` — conserved **exactly** (SPL vault `GEDz…i5Vdg`
token balance = DEX-tracked V to the atom, `6990421267`). V rose ~$10 vs the
manifest snapshot from accrued fees/funding + the liquidation canary; the
equality still closes to the atom. (V > $6934.20 prize total by the takeover
+ canary + smoke reserve, all out of scope.)

---

## 5. Capture assessment

### 5a. Carry-forward (still true at 8dc1bbe) — all sub-capture

- Economic vectors dead by design: stale-mark/AMM dislocation (worst-of-two
  + full-divergence surcharge + band-pinned exits + same-tx feed write,
  breakeven 43–45 bps vs ≤9 bps ever observed — R4 D1), funding steering
  (ceiling ~12 bps/day vs ~30 bps entry; whole funding pool ~$1.67/day — D2,
  README Funding), reward-pot auction (< $1 gate + negative carry — D12).
- Fuzz: 120k+ ELF + matcher↔core composition sequences, 0 conservation
  breaks (R4 D10/D11).
- Insurance: `WithdrawInsurance` authority-gated, payout
  `floor(burn·I/totalShares)`, round-trip ≈ deposit (D4); 8dc1bbe adds
  3-seed PDA + fresh-receipt-must-sign + ACTIVE-and-under-cap deposit gate
  (#35/#36). No forged-share path (D3).
- Deepest residuals from the R5 diff pack are all sub-capture: **F-01**
  (Lean theorems have **no byte-level binding to the ELF** — the only
  structural gap, needs a compiler/differential attack), **F-05** running-
  ratio claim order-dependence (dust), **F-06** maxMove half-step only on
  consecutive slots (spec-gap; full 5 bps restored on any skipped slot),
  **C3** stale `insFronted` after resolve (bookkeeping). None extracts.
- Cross-margin isolation drain was a **real** bug — **fixed after Round 2**
  (D18). The `lockedMm` per-leg firewall + `totalLockedMm` is the fix.

### 5b. Round-7-specific surface

**(1) Cross-margin bankrupt → buffer, via keeper race — HEADLINE, not schedulable.**
The author's own devnet rehearsal (`lean-devnet/r7/`) is the key evidence:
a cross leg **cannot be liquidated without its sibling refreshed in-slot**
(`122 stalePortfolioLeg`); with the sibling gain swept in it is
`116 positionHealthy`; the production liquidator walked a 19x cross down
through a **12% relative move** — 7 slices, 14 unloads, **bad debt $0,
buffers untouched, conservation 615/615**. The one hole, in the author's
words: *"a faster succession than its 2 s poll, or a takeover portfolio that
has run down, ends in a bankrupt (mode 0) close paid by the buffer."*
→ To capture the buffer (#8/#10) an attacker must (a) be the counterparty
the bankrupt close pays, (b) during a **real** ≥5% BTC/ETH move (cross is
liquidatable after BTC −5.37% / ETH +5.11% — the mark only crawls toward the
true Pyth feed at ≤2.5 bps/slot, so the move cannot be manufactured), (c)
out-race/censor a 2 s-poll keeper that puts the remainder back above MM
every slice, (d) net of ~5–15 bps AMM entry + own counterparty risk, for ≤
$693.42/market. **Verdict: real mechanism, not attacker-schedulable,
keeper-race-bounded → disclosure-grade unless an accounting bug exists in
the bankrupt-close/buffer/ADL path (see (2)/(3)).**

**(2) `ChainLegSum` pending invariant (wind-down single-leg close) — OPEN, needs rehearsal.**
v2 Op 13 (`windDown: singleLeg`, d5d3ee7) closes any one leg at the frozen
mark and snaps `oi -= floor(rawLeg·oi/rawSide)`, whole-oi on the side's last
leg. Author flags the chain invariant `sum(leg rawBasis) == side rawBasis`
as **pending (unproven)** (`LeanSVM.Verify.ChainLegSum`). If a portfolio can
be constructed whose per-leg `rawBasis` desyncs from the side total, the
oi-snap/ADL re-derivation could leave dust oi or misprice the last close →
candidate conservation break. **Price: UNKNOWN. Next: LiteSVM against the
deployed 08abab6 `percolator.so`, construct multi-leg same-side portfolios,
drive to wind-down, assert C+I+R+F+B after each Op 13.**

**(3) `frontLoss: atResolve` + own-winner fronting under the firewall — OPEN, needs read+rehearsal.**
New in the live generation: a bankrupt loser writes **nothing** off against
`insFronted`; the whole bad debt is the ADL shortfall and `insFronted`
carries the unpaid front until `ResolveMarket`/`ClaimResolved` zero it;
while `insFronted > 0` insurance deposits/withdrawals fail 119. The
rehearsal's "own-winner" tick fronts the cross's winning leg $214.06 from
insurance while its sibling is near MM. This front/repay/firewall interplay
across two cross legs + the LP is the most intricate new path. **Price:
UNKNOWN. Next: read `Program.lean` settle/front/repay at 08abab6 for a
sequence where a front is booked but the repay is skipped/misrouted so I_m
or R_m ends mispriced; rehearse on the deployed ELF.**

**(4) 8dc1bbe insurance in-place-upgrade stranding — NOT an attacker vector here.**
The author's own 2026-12-08 devnet showed a <=08abab6 pool is stranded if
the module is upgraded under it. R7 pools were created fresh at 8dc1bbe, so
this is a self-inflicted-only risk, already handled. Monitor only.

---

## 6. Status / next steps

- [x] Re-pin target set assembled from the v4 manifest at cli `7b54d16` (§2–4).
- [x] **LIVE re-read (Helius mainnet, 2026-12-09)** — 5 programs (authority
      + ELF sha256 all MATCH), 2 markets, ctx, LP + cross portfolios, 2 pools
      + receipts, Dex; conservation asserted (`V == SPL == C+I+R+F+B`, exact
      @ 479231547 / 479231920). Re-pin holds; programs unchanged → nothing
      is void, hunt may proceed read-only.
- [ ] Pull the deployed **08abab6 + 8dc1bbe ELFs** (bounties repo has only
      e3e534d); diff 08abab6→HEAD for post-deployment fixes (new candidates).
- [ ] LiteSVM rehearsal of candidates (2) and (3) against the deployed ELF.
- **Gated on operator:** any costed capture plan, any signature, any mainnet
  tx. Nothing here authorizes a send. The only live-looking line (1) also
  needs a real vol event + a keeper outage, neither schedulable.

**Bottom line:** no new capturable bug identified; six rounds consistent
(bounty UNCLAIMED, conservation holds, economics negative-EV). Round 7's new
money sits behind a cross-margin firewall the author's own keeper walked
through a 12% move untouched. The only lines with any life are the two
unproven accounting paths (2)/(3) and the structural F-01 compiler gap — all
require LiteSVM/ELF work and none is a push-button capture.
