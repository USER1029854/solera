# Solera — Defensive Security Review

**Target (as given):** `https://defillama.com/protocol/solera`
**Chains reviewed:** Plume Mainnet (chainId 98866), Hemi (43111)
**Date of on-chain state:** 2026-08-22 (Plume block ≈ 88,702,490)
**Engagement size:** Full protocol pass on the money-holding system (the Morpho/MetaMorpho deployment, ~$4.95M). Scoped/limited pass on the near-empty Aave-V3-fork and its looping helpers (~$25.5k) and on `SoleraStaking` (deployment not located on-chain). Reasons are in the verdict.

> All dollar figures are the sum of specific on-chain balances re-read at the block above; the addresses they come from are named at each use. Prices for RWA collateral are the Stork on-chain oracle values (nALPHA ≈ $1.1117, nOPAL ≈ $1.0889), which are themselves an off-chain attestation — see Off-chain trust.

---

## 0. TL;DR

- **DefiLlama mischaracterises the target, and that is the single most valuable finding of this review.** The record's `forkedFrom` says *Aave V3*; its TVL adapter (`module: solera/index.js`) measures *Morpho/MetaMorpho vaults*. Both are "Solera," but they are **different systems**, and the money DefiLlama reports (~$4.95M) is entirely in the Morpho vaults, **not** in the Aave fork the category implies. The Aave-V3 fork that the `forkedFrom`/`category=Lending` fields point at holds only **~$25,510** today.
- The money-holding system is **canonical, unmodified Morpho** (Morpho Blue + MetaMorpho v1.1 + MorphoChainlinkOracleV2 + AdaptiveCurveIRM + PublicAllocator), byte-for-byte identical to the audited upstream, plus the **canonical Stork `StorkChainlinkAdapter`** and the Stork oracle. The only bespoke value-path contract is a small **`BlacklistHook`** that belongs to the *collateral* (Nest), not to Solera.
- **No finding clears the reachability gate** (unprivileged + live + cheap). Prices cannot be forged on-chain (Stork signature-gated); the code has no bespoke logic to break; governance is multisig + an inert owner. The real risk is entirely **off-chain / external / governance** trust, documented below and in the dormant-path register.
- The $4.95M is **currently solvent** at the oracle price: the nALPHA market is ~127% collateralised and the nOPAL market ~130% (both above the 86% LLTV liquidation threshold). This is conditional on the Stork price ≈ the true NAV of the Nest RWA vaults.

---

## 1. Open questions (ranked by what they cost if they go the wrong way)

These lead the report deliberately. None became a confirmed unprivileged finding, but each is a place where the safety of real money rests on something I could not fully close from chain state.

### OQ-1 — Is the Stork-attested price of nALPHA/nOPAL equal to the true redeemable NAV of the Nest vaults? *(cost: up to the full ~$4.95M)*
The entire Re7 RWA vault ($4.95M) is lent against two Nest RWA BoringVault tokens — **nALPHA** (`0x593ccca4…`, ~$3.95M exposure) and **nOPAL** (`0x119dd7da…`, ~$1.0M exposure) — priced by Stork feeds `0x9a137fdb…` and `0x9ff8bfa5…`. The prices are **signed off-chain by Stork's publisher key** (`storkPublicKey = 0x0a803f9b1cce32e2773e0d2e98b37e0775ca5d44`) and consumed with **no on-chain staleness or deviation check** (the adapter uses Stork's `…UnsafeV1` getter and Morpho's `ChainlinkDataFeedLib` deliberately does not check staleness). If Stork's published price diverges above the true NAV of these illiquid RWA vaults — whether from a stale feed during a NAV drop, a bad Nest accountant rate feeding Stork, or a publisher compromise — the markets become under-collateralised while still reading "healthy," and the vault's suppliers eat the loss. **What settles it:** confirm, off-chain, that the Stork feed for each `priceId` is sourced from and tracks the Nest accountant's redeemable rate, and confirm Stork's update cadence/heartbeat and publisher-key custody. On-chain I confirmed only that the price is signature-gated and currently ~$1.11/$1.09 (plausible for a yield vault near $1 NAV).

### OQ-2 — Will the Nest `BlacklistHook` ever block collateral transfers, breaking liquidation? *(cost: bad debt up to the borrowed amount, ~$4.4M)*
nALPHA and nOPAL are Veda-style `BoringVault` tokens whose every transfer calls `BlacklistHook.beforeTransfer(from)` (`0xb9b833b3…`), which reverts if `isPaused` or `isBlacklisted[from]`. A Morpho liquidation must transfer seized collateral **from Morpho** to the liquidator; if Nest pauses the hook or blacklists the Morpho singleton, **every liquidation of nALPHA/nOPAL reverts** and underwater positions become permanent bad debt. Today the hook is **not paused** and Morpho is **not blacklisted** (simulated transfers succeed), so this is dormant — but it is controlled by Nest, a party outside Solera. **What settles it:** Nest's operational commitments and the hook's role-holders (`owner 0xa08a0dc4…`, `authority 0x93786916…`).

### OQ-3 — Is `SoleraStaking` deployed and does it hold user funds? *(cost: unknown; the contract's own auditor showed admin-drain paths, since fixed)*
Zellic (Feb 2025) audited `SoleraStaking.sol` and found three Critical/High admin-privileged drain/DoS paths (all fixed pre-deployment). I could **not locate a live `SoleraStaking` deployment holding material value** among the top pUSD/WPLUME holders on Plume, and Zellic noted the code "was not deployed" at audit time. **What settles it:** the deployed staking address from Solera's docs/app; if live and holding funds, its live role-holders and fee/vesting parameters must be read (the fixed bugs were all admin-gated, so the residual risk is admin-key custody).

### OQ-4 — Does the low-TVL Hemi deployment actually belong to Solera? *(cost: ~$1.3k — negligible, but it is a premise error)*
DefiLlama's adapter lists two "Solera" Hemi vaults; on-chain they are **Clearstar** vaults (`CSUSDCE`, `CSHEMIBTC`, owner `0x30988479…`, ~$1,282 total), a different curator on the same shared Morpho infrastructure. Not a security risk at this size, but the attribution is wrong. **What settles it:** confirmation from Solera/DefiLlama whether Clearstar-on-Hemi is a Solera-operated deployment or an unrelated tenant miscredited by the adapter.

---

## 2. Verdict

**No vulnerability clears the reachability gate.** On the system that holds the money — the Morpho/MetaMorpho deployment on Plume (~$4.95M) — there is **no unprivileged, live, cheap path by which an attacker can take value or seize control.** The reasons are concrete and cited, not the absence of a search:

1. **The code is canonical.** The Morpho Blue singleton (`0x42b18785…`), the three MetaMorpho v1.1 vaults, the `MorphoChainlinkOracleV2` oracles, the `AdaptiveCurveIRM`, and the `PublicAllocator` are all **byte-for-byte identical** (whitespace-normalised source, verified on Blockscout, cross-checked against `morpho-org` upstream) to the extensively-audited Morpho contracts. There is no bespoke Solera logic in the value path to break. (Details: `artifacts/02-resolved-system.md`.)
2. **Prices cannot be forged on-chain.** Both critical oracles resolve to `StorkChainlinkAdapter` → the canonical `UpgradeableStork` oracle, whose `updateTemporalNumericValuesV1` requires an ECDSA signature over `(pubKey,id,timestamp,value,…)` recovering to `storkPublicKey`, rejects `v ∉ {27,28}`, and only accepts monotonically-newer timestamps. An unprivileged actor cannot push an arbitrary or replayed price.
3. **Governance is not an unprivileged surface.** The Morpho owner is an **inert contract** (`0x7d7d0076…`) whose only function returns a constant address — no owner action (fee, IRM/LLTV enablement, ownership transfer) is even reachable. The vault owners/guardian are **Gnosis Safe multisigs** (Re7 2-of-N, Mystic 2-of-N, guardian 3-of-N).
4. **The one permissionless helper is bounded.** `PublicAllocator` (`0x58485338…`, canonical, wired to the Plume Morpho) lets anyone reallocate the Re7 vault's liquidity, but only **among markets the curator already enabled** (all Stork-oracle markets) and only within curator-set flow caps. It cannot extract value.

What actually protects the funds today is a mix of audited code **and live values/relationships that only privileged or external parties control** — Stork's honesty, Nest's decision not to pause the collateral, and the Re7/Mystic curators' market configuration. Those are real risks; they are simply not *unprivileged on-chain* risks. They are laid out in §4 and the dormant-path register.

**A clean on-chain result here does not mean Solera-the-business is safe.** It means an anonymous attacker with a flash loan cannot, right now, drain the Morpho vaults through their code. The value remains fully exposed to the off-chain oracle and the external RWA collateral (OQ-1, OQ-2).

---

## 3. Findings

**None.** Nothing cleared all three conditions of the reachability gate (unprivileged, live, cheap). This is a genuine clean result on the money-holding system, demonstrated by the artifacts rather than asserted — see the entry-point ledger, the canonical-code diffs, the solvency reconciliation, and the rebuttal register.

---

## 4. Context (things seen that do **not** clear the gate)

One line each, per the reachability-gate rules. Detail for the flag-gated ones is in `artifacts/05-dormant-paths.md`.

- **Curator trust / no guardian on Re7.** The Re7 vault (`0xc0Df5784…`, holds 99.9% of TVL) has `guardian = 0x0`; its owner (a 2-of-N Safe) can add markets, raise caps, and set fees behind only the 3-day timelock, with **no guardian able to veto**. Privileged (curator), so out of gate; but it is the central trust assumption of the whole $4.95M.
- **Oracle staleness is unchecked on-chain.** `StorkChainlinkAdapter.latestRoundData()` uses `getTemporalNumericValueUnsafeV1` and Morpho's lib skips staleness — a stalled Stork feed is consumed as current. Requires an external condition (Stork stalls + price moves), so it is a degradation risk, not an attacker primitive. (Explicitly a non-finding class per the gate.)
- **`updatedAt` is a nanosecond value.** The adapter returns Stork's `timestampNs` (~1.79e18) in the Chainlink `updatedAt` slot. Morpho ignores it, so no on-chain impact; any off-chain consumer treating it as seconds would misjudge freshness.
- **Two markets have reverting oracles.** A second nALPHA oracle (`0x780b1a3e…`) and the wsuperOETHp oracle (`0x29356cc5…`) revert on `price()`. The first market is not in any vault's queue; the second holds ~$400 of MysticWETH. DoS of near-empty markets; negligible.
- **Aave V3 fork is a live but near-empty separate deployment.** Pool `0x2a8d6a5f…`, 9 reserves, **~$25,510 total**. Standard Aave-V3 fork code + audited looping helpers. Below any material threshold; not deeply audited here (see verdict scope).
- **Admin/upgrade powers exist across the stack** (Stork proxy owner `0x771115b0…` can upgrade the oracle impl; vault curators; Nest hook roles). Standard centralization; privileged, out of gate; named in the off-chain-trust list.
- **A single EOA holds 2.27M pUSD + 44.0M WPLUME** (`0xcB7279f7…`). Not a protocol contract; noted for concentration awareness only.

---

## 5. Off-chain / external components the on-chain result does not cover

A clean on-chain result must not be read as "the system is sound." These decide the safety of the funds and cannot be verified from Plume state:

| Component | Decision it controls | What goes wrong if it misbehaves | Evidence gathered on-chain |
|---|---|---|---|
| **Stork publisher** (`storkPublicKey 0x0a803f9b…`) | The USD price of nALPHA/nOPAL (and all Solera markets) | Over-priced collateral → borrow beyond backing → vault loss (OQ-1). No on-chain staleness/deviation guard. | Prices currently ~$1.11/$1.09; signature-gated; ~30-min observed update interval; `validTimePeriodSeconds=3600` exists but the Unsafe path bypasses it. |
| **Stork oracle admin** (`0x771115b0…`, ERC1967 proxy) | Can upgrade the oracle implementation | A malicious upgrade could return arbitrary prices | Proxy → impl `0x48fd2cdd…` = canonical `UpgradeableStork` today. |
| **Nest** (BoringVault owner `0x8faacdc6…`, hook roles `0xa08a0dc4…`/`0x93786916…`) | Can pause/blacklist nALPHA/nOPAL transfers; sets the vaults' NAV/accountant rate | Liquidation DoS → bad debt (OQ-2); NAV manipulation feeds OQ-1 | Hook not paused, Morpho not blacklisted now; Morpho holds 4.0M nALPHA + 1.08M nOPAL. |
| **Re7 / Mystic curators** (Safes `0xd6316ae3…`, `0x4f08d2a7…`) | Which markets the vaults lend into, caps, fees | A bad market or manipulable oracle added over the 3-day timelock could drain a vault; Re7 has no guardian veto | Current markets all use Stork oracles; timelock 3 days; fee 20%. |
| **pUSD issuer** (`0xdddd73f5…`, "Plume USD") | Backing/peg of the main loan & unit-of-account token | pUSD depeg/insolvency repriced the whole book | External Plume-ecosystem stablecoin; not in scope; flagged. |

---

## 6. Artifacts

| File | Contents |
|---|---|
| `artifacts/01-intake.md` | The link → slug → record → adapter → addresses, every field used, on-chain confirmation, TVL reconciliation, and every place DefiLlama disagreed with chain state. |
| `artifacts/02-resolved-system.md` | The full trust graph, proxy resolutions, canonical-code diffs, recovered bespoke behavior, token & chain semantics, prior-art/incident search, and the system map. |
| `artifacts/03-entry-point-ledger.md` | Every externally-reachable selector on each value-path contract, its guard, and why it is not exploitable. |
| `artifacts/04-live-state-and-solvency.md` | Live authority, configuration, raw-slot notes, and the solvency reconciliation. |
| `artifacts/05-dormant-paths.md` | Paths that fail the gate only because a privileged/external party has them switched off, analysed as findings would be. |
| `artifacts/06-rebuttal-register.md` | Every attack candidate considered and the specific reason it died, incl. the "argue-the-other-side" construction. |
| `artifacts/data/` | Raw data: decoded markets, extracted selectors, the DefiLlama adapter/helper, and the RPC/solvency scripts used. |
| `artifacts/src/` | Recovered/verified source of the bespoke-adjacent contracts (Stork adapter, BlacklistHook). |

## 7. What I could not read / assumed, and where it cuts
- **`SoleraStaking` live deployment** — not located on-chain (OQ-3). If it exists and holds funds, it is unassessed here; the residual risk per its own audit is admin-key custody (drain paths were admin-gated and fixed).
- **Off-chain Stork/Nest internals** — assessed only through their on-chain footprint (OQ-1, OQ-2). If Stork ≠ true NAV, the solvency conclusion in §0/§4 flips; that is the single assumption the whole clean result leans on.
- **Aave-V3 fork + looping helpers** — reviewed only to size them (~$25.5k) and confirm they are a separate, near-empty deployment; their bespoke listing/looping code was not line-audited (low materiality). If value returns to the Aave fork, it deserves its own pass.
