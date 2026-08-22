# Artifact 06 — Rebuttal register

Every attack candidate considered against the money-holding system, and the specific, cited reason it died. Negative results that can't be inspected are indistinguishable from work not done; this is where a live issue would otherwise vanish.

| # | Candidate | Why it dies (cited) |
|---|---|---|
| R-1 | **Oracle manipulation → over-borrow / bad debt** (classic Morpho RWA kill) | Price source is `StorkChainlinkAdapter` → `UpgradeableStork`. `updateTemporalNumericValuesV1` requires ECDSA sig recovering to `storkPublicKey` over `(pubKey,id,ts,value,merkleRoot,algHash)`, rejects `v∉{27,28}`, accepts only newer timestamps (`StorkVerify.sol`). Unprivileged actors cannot forge/replay a price. **Not on-chain reachable.** (Off-chain trust → OQ-1.) |
| R-2 | **ERC-4626 inflation / first-deposit attack on the MetaMorpho vault** | MetaMorpho v1.1 is byte-identical to canonical; `DECIMALS_OFFSET=12` (Re7) virtual shares make donation attacks non-profitable (per OZ analysis Zellic cites). |
| R-3 | **Rounding / share-math drain in Morpho Blue** | `SharesMathLib`/`MathLib`/`Morpho.sol` byte-identical to audited upstream; no bespoke change to exploit. |
| R-4 | **`PublicAllocator` used to route funds into a bad market** | Canonical PublicAllocator can only move funds **among the vault's own enabled markets** (all Stork-oracle) within curator flow caps; cannot extract or introduce a new market. |
| R-5 | **Governance self-grant / privileged self-drain from an EOA** | Morpho owner is an **inert contract** (`0x7d7d0076…`, only returns a constant) → owner functions unreachable. Vault owners/guardian are Gnosis Safes (2/2/3-of-N). No self-grant path. |
| R-6 | **Liquidation DoS to create bad debt (unprivileged)** | The DoS lever is `BlacklistHook.pause/blacklist`, both `requiresAuth` (Nest). An unprivileged actor cannot pause or blacklist Morpho. → dormant D-1, not a finding. |
| R-7 | **Decimals misconfiguration in `MorphoChainlinkOracleV2`** | `baseTokenDecimals=quoteTokenDecimals=0` but collateral & loan are both 6d, so the `(qDec−bDec)` term is 0 regardless; `price()` scale verified correct (1.1117e36 for a $1.11 asset, 6/6 decimals, 18-dec feed). No mispricing. |
| R-8 | **Read-only reentrancy via vault `totalAssets` / Morpho** | MetaMorpho computes `totalAssets` from Morpho positions (canonical, view-consistent), and Morpho's state-changing paths are `nonReentrant`/checks-effects. No bespoke callback surface added. |
| R-9 | **Mint nALPHA cheap, borrow against higher oracle value** | Requires mint cost < oracle×LLTV = oracle×0.86, i.e. a ≥14% gap between Nest mint/redeem rate and Stork price. Stork tracks the same NAV; LLTV buffer absorbs normal drift. No standing arbitrage observed (127%/130% aggregate collateralisation). Residual = OQ-1 if the gap ever opens off-chain. |
| R-10 | **Aave-V3 fork / Looping helper drain** | Live but holds **~$25.5k** total (summed aTokens); standard Aave-V3 fork + Zellic-audited looping helpers. Below materiality; scoped out (verdict). |
| R-11 | **Cross-market contagion (bad debt in one market hits the vault)** | Morpho markets are isolated; the Re7 vault is exposed only to the two Stork markets it lends into. Contagion requires those two markets to fail (→ R-1/D-1/D-3), not an independent path. |

## Argue-the-other-side (strongest case that Solera *is* exploitable, built only from what I found)
**Best attack:** wait for a real NAV drop in a Nest RWA vault (nALPHA/nOPAL). Because the Stork feed is consumed with **no on-chain staleness/deviation guard** (D-3) and the Nest hook can **block liquidations** (D-1), a window opens where positions are truly under-collateralised but (a) read healthy on-chain and/or (b) cannot be liquidated. An attacker who front-runs the on-chain price correction borrows the vault's remaining pUSD against soon-to-be-worthless collateral, or an existing borrower simply walks, leaving the ~$4.4M of borrowed pUSD as bad debt to Re7 depositors.

**Weakest link:** every step requires an **external** condition the attacker cannot cause — Stork must be wrong/stale, or Nest must pause. The attacker cannot move the Stork price (R-1), cannot pause the hook (R-6), and anyone (incl. keepers) can refresh the price for 1 wei, collapsing the staleness window (D-3). So the chain does not close under an *unprivileged, self-sufficient* attacker.

**Conclusion of the exercise:** the system is not exploitable by an anonymous on-chain attacker today. It is exposed to Stork error/staleness and to Nest's pause power — both correctly outside the unprivileged gate, both real, both documented (OQ-1, OQ-2, D-1, D-3). The steps that "nearly work" are exactly those, which is why they lead the report rather than sitting at the bottom.
