# Artifact 01 — Intake record

## Link → slug → record
- **Given:** `https://defillama.com/protocol/solera`
- **Slug:** `solera`; record pulled from `https://api.llama.fi/protocol/solera` (341 KB, read in full).
- **Selected fields:**

| Field | Value | What I did with it |
|---|---|---|
| `name` / `id` | Solera / 5733 | orientation |
| `category` | **Lending** | premise to verify (see mismatch) |
| `address` | `null` | no governance token; not a lead |
| `chains` | `["Plume Mainnet","Hemi"]` | multi-deployment checklist |
| `currentChainTvls` | Plume `$4,967,057.87`, Hemi `$1,282.64` | TVL to reconcile |
| `module` | `solera/index.js` | **highest-value field** → adapter read below |
| `forkedFromIds` | `["1599"]` → **Aave V3** | premise to verify (see mismatch) |
| `oraclesBreakdown` | Stork (Primary), eOracle (Secondary) | oracle claims to confirm against code |
| `audit_links` | Zenith 2024-12-18; Zellic 2025-02-04; Zellic 2025-05-19 (report dated 2025-03-19) | prior art (read all three) |
| `github` | `null` | repo found via audits: `github.com/SoleraMarkets/*` |
| `hallmarks` / `hacks` | none / `[]` | no annotated incidents |

## Adapter source (read, not skimmed)
`projects/solera/index.js` computes TVL as the sum of `totalAssets()` over **MetaMorpho ERC-4626 vaults** via `helper/morpoho.js::getMorphoVaultTvl`, `isOG4626:true`. Explicit vault lists:

- **Plume** (`morphoFactory 0x2525D453D9BA13921D5aB5D8c12F9202b0e19456`):
  - `0xc0Df5784f28046D11813356919B869dDA5815B16` — **Re7 RWA Yield** (99.9% of TVL)
  - `0x0b14D0bdAf647c541d3887c5b1A4bd64068fCDA7` — Mystic MEV Capital pUSD (~$15k)
  - `0xBB748a1346820560875CB7a9cD6B46c203230E07` — Mystic wETH (~$1.8k)
- **Hemi:** `0x05c2e246…` (**Clearstar USDC.e**), `0xA7dB73F8…` (**Clearstar Reactor hemiBTC**) — see mismatch #4.

`doublecounted: true` is set by the adapter authors.

## On-chain confirmation of every extracted address (Plume, block ≈ 88,702,490)
| Address | Claimed | Confirmed on-chain |
|---|---|---|
| `0xc0Df5784…` | vault | MetaMorphoV1_1, asset pUSD(6d), `totalAssets=4,947,483,130,535` (=$4.947M), MORPHO=`0x42b18785…` |
| `0x0b14D0bd…` | vault | MetaMorphoV1_1, asset pUSD, totalAssets ≈ $15,058 |
| `0xBB748a13…` | vault | MetaMorphoV1_1, asset WETH(18d), totalAssets ≈ 0.716 WETH |
| `0x2525D453…` | morphoFactory | contract (24 KB) — MetaMorpho factory (unused by adapter since `vaults` provided) |
| `0x42b18785…` | (derived) | **Morpho Blue singleton**, verified "Morpho", not a proxy |

## TVL reconciliation (re-derived from balances, not trusted)
- Re7 vault `totalAssets` = **$4,947,483**, split by live Morpho positions: **$3,946,294** in market `0x7a96549c…` (collateral nALPHA) + **$1,001,060** in market `0xc867a94e…` (collateral nOPAL) = $4,947,353 (rounding). ✔ reconciles to the vault's reported `totalAssets` and to DefiLlama's ~$4.97M.
- Hemi: two Clearstar vaults, ~$1,282 total. ✔ matches DefiLlama's Hemi figure but see mismatch #4.

## Where the index disagreed with the chain (the valuable part)
1. **`forkedFrom = Aave V3` vs adapter = Morpho.** Both true of different Solera subsystems. DefiLlama's *category/forkedFrom* describe the **Aave-V3 fork** (Pool `0x2a8d6a5f…`), but its *TVL adapter* measures the **Morpho vaults**. The money is in Morpho; the Aave fork holds only **~$25,510** today. A reader trusting the category would audit the wrong system.
2. **"Lending market" vs where value sits.** The `address` field is null and the category is "Lending," but the value-bearing contracts are ERC-4626 vaults three hops from anything the record names (vault → Morpho Blue → market → oracle → Stork).
3. **At least four Solera systems, one counted.** Audits reveal: (a) Aave-V3 fork (`solera-contracts`, Zenith), (b) `Looping`/`WrappedTokenGatewayV3` leverage helpers (Zellic Mar-2025), (c) `SoleraStaking` (Zellic Feb-2025), (d) the Morpho vaults (counted by DefiLlama, **covered by none of the three Solera audits** — it relies on Morpho's own audits).
4. **Hemi "Solera" vaults are Clearstar.** On-chain the two Hemi vaults are `CSUSDCE`/`CSHEMIBTC` (owner `0x30988479…`), a different curator on the shared Morpho infra — misattributed to Solera by the adapter.

## TVL history (read as evidence)
563-point series. Large swings without hallmarks: → $16M (2025-05-19), → $284k (2025-06-10, −95%), → **$70M (2025-10-25)**, → $34M (2025-11-05), now $4.95M. Consistent with volatile RWA-vault deposits/withdrawals and adapter vault-set changes rather than an exploit (no hallmark, `hacks:[]`, and current state reconciles cleanly). Not chased further as a security matter; noted.
