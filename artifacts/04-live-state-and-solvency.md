# Artifact 04 — Live state & solvency

All values read at Plume block ≈ 88,702,490 (2026-08-22).

## 4.1 Authority state (who actually holds power now)
| Role | Holder | Nature | Notes |
|---|---|---|---|
| Morpho Blue `owner` | `0x7d7d0076…` | **inert contract** | Only function returns a constant address; **no owner action reachable** → global params (fees/IRM/LLTV set) effectively frozen. |
| Re7 vault `owner` | `0xd6316ae3…` | Gnosis Safe (threshold **2**, nonce 0x97) | curator powers (no separate `curator`); sets caps/fee/markets behind 3-day timelock |
| Re7 vault `curator` | `0x0` | — | owner acts as curator |
| Re7 vault `guardian` | **`0x0`** | — | **no guardian → no veto on pending timelocked actions** (register D-2) |
| Re7 `fee` / `feeRecipient` | 20% / `0x93db2e90…` | — | fee = 0.2e18 |
| Re7 allocators | `0x58485338…` (PublicAllocator), `0xe7fb2921…` (EOA), `0x0d0c99da…` (EOA) | — | permissionless allocator + 2 bot EOAs |
| Mystic vaults `owner` | `0x4f08d2a7…` | Gnosis Safe (threshold 2) | pUSD/WETH vaults (~$17k total) |
| Mystic `guardian` | `0x5d845540…` | Gnosis Safe (threshold 3) | present (unlike Re7) |
| Stork oracle admin | `0x771115b0…` | owner of ERC1967 proxy | can upgrade oracle impl |
| Stork publisher | `0x0a803f9b…` | signing key | authorises all price updates |
| Nest BoringVault owner | `0x8faacdc6…` | contract (5.4 KB) | controls nALPHA/nOPAL |
| Nest hook roles | owner `0xa08a0dc4…`, authority `0x93786916…` | — | can pause/blacklist collateral transfers |

## 4.2 Configuration state (parameters correctness depends on)
- **Markets (47 total; 3 vault-connected carry ~all value):**
  - `0x7a96549c…` nALPHA→pUSD, **LLTV 86%**, IRM `0x7420302d…`, oracle `0x7824e4b3…`, cap 10e18 (Re7), supply $3.946M / borrow $3.509M (89% util).
  - `0xc867a94e…` nOPAL→pUSD, **LLTV 86%**, oracle `0x0e768e46…`, cap 1e12 (Re7), supply $1.001M / borrow $0.901M (90% util).
  - `0x234b5cc9…` idle pUSD (no oracle/coll), safe liquidity park.
- **LLTVs enabled:** 0/62.5/77/86/91.5%. 86% on illiquid RWA is aggressive; a curator/config choice (see D-2).
- **Oracle decimals:** collateral & loan both 6d; oracle scale correct (§02 2.4). Feeds report 18d.
- **Stork:** `singleUpdateFeeInWei=1`, `validTimePeriodSeconds=3600` (bypassed by Unsafe getter), version 1.0.6.

## 4.3 Raw-slot / storage checks
- Vaults, Morpho, oracles, IRM are **not upgradeable** and use no unstructured storage in the value path → declared-layout review suffices; no slot reconciliation trigger fired for them.
- Proxies checked at EIP-1967 slots: Stork `0xacc0a0cf…` impl slot → `0x48fd2cdd…` (canonical Stork); wsuperOETHp `0x2de8a403…` impl slot → `0x4a759f78…` (WOETHPlume). No slot held an unexpected/unaccounted value.

## 4.4 Solvency reconciliation (internal accounting vs real balances)
Method: sum Morpho's real collateral-token balances × oracle price, vs total pUSD borrowed in the markets using that collateral.

| Collateral | Morpho balance | Oracle price | Collateral value | Total pUSD borrowed | Aggregate collateralisation |
|---|---|---|---|---|---|
| **nALPHA** `0x593ccca4…` | 4,005,098 | $1.1117 | **$4,452,607** | $3,510,245 (3 markets) | **127%** |
| **nOPAL** `0x119dd7da…` | 1,076,400 | $1.0889 | **$1,172,042** | $901,374 (1 market) | **130%** |

- Both are comfortably above the liquidation threshold (86% LLTV ⇒ liquidation at ~116% collateralisation). **No aggregate bad debt at the current oracle price.**
- Re7 vault `totalAssets` ($4.947M) reconciles exactly to its live Morpho supply positions ($3.946M + $1.001M). No value stranded, none phantom.
- **Caveat that is the whole ballgame:** the "collateral value" above *is* the Stork-attested value. If Stork > true redeemable NAV of the Nest vaults, real collateralisation is lower and this table overstates safety (OQ-1).

## 4.5 Multi-deployment / drift
- **Plume** (primary, $4.95M): fully assessed above.
- **Hemi**: same canonical MetaMorpho/Morpho bytecode; the two "Solera" vaults are **Clearstar** (`CSUSDCE` $500, `CSHEMIBTC` ~$1k), curator `0x30988479…`. Not Solera-operated on evidence; ~$1.3k; not further assessed (OQ-4).
- **Aave-V3 fork** (Pool `0x2a8d6a5f…`, 9 reserves): summed aToken supplies ≈ **$25,510** total (pUSD $16.6k, nALPHA $6.9k, WPLUME $1.2k, rest dust). Separate, near-empty; scoped out of deep review.
