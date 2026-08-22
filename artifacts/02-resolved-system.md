# Artifact 02 — Resolved system

## 2.1 Trust graph (money-holding system, Plume)

```
DefiLlama adapter
   └── MetaMorpho v1.1 vault (Re7 RWA Yield) 0xc0Df5784…  [holds $4.95M claim; owner=Re7 Safe; guardian=0x0]
         ├── deposits into → Morpho Blue singleton 0x42b18785…  [canonical; holds pUSD liquidity + all collateral]
         │      ├── market 0x7a96549c…  loan=pUSD  coll=nALPHA  LLTV 86%  oracle 0x7824e4b3…  [~$3.95M supplied]
         │      │      └── MorphoChainlinkOracleV2 → BASE_FEED_1 = StorkChainlinkAdapter 0x9a137fdb…
         │      │                                          └── Stork (UpgradeableStork) 0xacc0a0cf… (proxy→0x48fd2cdd…)  priceId 0x23a8a51d…
         │      ├── market 0xc867a94e…  loan=pUSD  coll=nOPAL   LLTV 86%  oracle 0x0e768e46…  [~$1.00M supplied]
         │      │      └── MorphoChainlinkOracleV2 → StorkChainlinkAdapter 0x9ff8bfa5…  priceId 0xc4fd7cb8…
         │      ├── idle market 0x234b5cc9…  (loan pUSD, no collateral/oracle)
         │      └── AdaptiveCurveIRM 0x7420302d…  (canonical, all markets)
         ├── allocators: PublicAllocator 0x58485338… (permissionless, capped) + 2 EOA bots
         └── owner: Re7 Safe 0xd6316ae3… (2-of-N)

Collateral tokens (Nest RWA "BoringVault"):
   nALPHA 0x593ccca4…  owner 0x8faacdc6…  authority 0xe04ed3c5…  hook 0xb9b833b3…
   nOPAL  0x119dd7da…  owner 0x8faacdc6…  authority 0x4e9be1e4…  hook 0xb9b833b3…
        └── hook = BlacklistHook (beforeTransfer reverts if isPaused || isBlacklisted[from])
```

Other Solera systems (not where the money is): Aave-V3 fork Pool `0x2a8d6a5f…` (~$25.5k), its `Looping`/`WrappedTokenGatewayV3` helpers, and `SoleraStaking` (not located live).

## 2.2 Proxy resolutions
- **Stork** `0xacc0a0cf…` = ERC1967Proxy → impl `0x48fd2cdd…` (`UpgradeableStork`, UUPS, owner `0x771115b0…`).
- **MetaMorpho vaults / Morpho Blue / oracles / IRM** = **not proxies** (immutable deployments). Vault codehashes differ across the three vaults only because MORPHO/asset/DECIMALS_OFFSET are immutables embedded in runtime bytecode.
- **Morpho Blue** codehash differs Plume vs Hemi only by the chain-id-dependent immutable `DOMAIN_SEPARATOR` (both 15,582 bytes, same source).

## 2.3 Canonical-code verification (byte-level)
Verified source pulled from Blockscout Plume and compared to `morpho-org` upstream after stripping all whitespace/comments:

| Contract | Address | Result |
|---|---|---|
| Morpho Blue (`Morpho.sol`) | `0x42b18785…` | **identical** to upstream (14,700 chars stripped, both) |
| ConstantsLib / SharesMathLib / MathLib / MarketParamsLib / SafeTransferLib | (in Morpho) | **identical** (434 / 903 / 758 / 327 / 1080 chars, all match) |
| MetaMorpho v1.1 (`MetaMorphoV1_1.sol`) | `0xc0Df5784…` | **identical** to upstream (20,284 chars stripped, both) |
| AdaptiveCurveIrm | `0x7420302d…` | verified "AdaptiveCurveIrm", compiler 0.8.19 (canonical) |
| MorphoChainlinkOracleV2 | `0x7824e4b3…`, `0x0e768e46…` | verified canonical Morpho oracle; libs incl. `ChainlinkDataFeedLib` match upstream |
| PublicAllocator | `0x58485338…` | verified "PublicAllocator", `MORPHO()` = Plume singleton |
| StorkChainlinkAdapter | `0x9a137fdb…`, `0x9ff8bfa5…` | canonical Stork SDK adapter (source in `../src/`) |
| UpgradeableStork | `0x48fd2cdd…` | canonical Stork; `StorkVerify.verifyStorkSignatureV1` = ECDSA recover == storkPubKey |

**Consequence:** there is no bespoke Solera code in the value path to audit for logic bugs. The Morpho stack inherits Morpho's audits; correctness reduces to *configuration* (markets/oracles/caps/LLTVs) and *oracle data quality* (Stork), analysed below.

## 2.4 Oracle configuration (decoded constructor args)
Both critical `MorphoChainlinkOracleV2` instances: `baseVault=0`, `quoteVault=0`, samples=1, `quoteFeed*=0`, single `BASE_FEED_1` = the Stork adapter; `baseTokenDecimals=quoteTokenDecimals=0`.
- Because loan (pUSD) and collateral (nALPHA/nOPAL) are **both 6 decimals**, passing `0/0` for the token decimals is harmless — the `(quoteDec − baseDec)` term is 0 either way. Scale check: feed returns 18-dec `answer`; oracle `price()` = 1.1117e36 for nALPHA. Health math `collateral(6d) × price / 1e36 = loan(6d)` is dimensionally correct. **No decimals bug.** (Verified: `price()` = 1.111734957522e36 / 1.088853472941e36.)
- Price path has **no staleness/deviation/min-max guard at any layer**: Morpho's `ChainlinkDataFeedLib.getPrice` checks only `answer ≥ 0`; the Stork adapter uses `getTemporalNumericValueUnsafeV1`. See Off-chain trust / dormant register.

## 2.5 Recovered bespoke behavior (the only non-canonical value-adjacent contract)
**`BlacklistHook` `0xb9b833b3…`** (verified source; also in `../src/BlacklistHook.json`). Belongs to Nest (the collateral issuer), not Solera. Logic:
```solidity
function beforeTransfer(address from) public view {
    if (isPaused) revert BlacklistHook__Paused();
    if (isBlacklisted[from]) revert BlacklistHook__Blacklisted(from);
}
```
Called by nALPHA/nOPAL on every transfer. `pause`/`blacklist` are `requiresAuth` (Nest roles: owner `0xa08a0dc4…`, authority `0x93786916…`). Current state: `isPaused=false`, `isBlacklisted[Morpho]=false`. → dormant liquidation-DoS (OQ-2, register D-1). No unprivileged trigger.

## 2.6 Token semantics (for every token in a value path)
| Token | Addr | Dec | Type | Semantics relevant to Solera |
|---|---|---|---|---|
| pUSD | `0xdddd73f5…` | 6 | "Plume USD" stablecoin | loan token / unit of account; external issuer; peg risk out of scope (flagged) |
| nALPHA | `0x593ccca4…` | 6 | Nest **BoringVault** | **transfer hook** (pause/blacklist → liquidation DoS); value = off-chain NAV; not standard ERC-4626 (`asset()` reverts) |
| nOPAL | `0x119dd7da…` | 6 | Nest BoringVault | same as nALPHA (different authority `0x4e9be1e4…`) |
| WETH | `0xca59ca09…` | 18 | wrapped ETH | standard; MysticWETH vault only (~$1.8k) |
| WPLUME | `0xea237441…` | 18 | wrapped native | Aave-fork reserve + minor Morpho markets |
| wsuperOETHp | `0x2de8a403…` | 18 | wrapped LST (proxy) | tiny MysticWETH market; its oracle reverts |

No fee-on-transfer / rebasing observed on pUSD; the BoringVaults are share tokens (not rebasing) whose **price** moves off-chain, which is the OQ-1 risk, not a rebasing-accounting risk (Morpho tracks collateral in token units, values via oracle).

## 2.7 Chain semantics (per deployment)
- **Plume** (98866): EVM (paris/cancun contracts present). Morpho/MetaMorpho are chain-agnostic; no `block.number`-as-L1 assumptions in the value path. Stork timestamps are nanosecond and only used as round-id/`updatedAt` (ignored by Morpho).
- **Hemi** (43111): same canonical bytecode (DOMAIN_SEPARATOR immutable aside); the "Solera" vaults there are Clearstar's (~$1.3k). Not materially assessed.

## 2.8 Prior art & incident history (search results)
- **Audits (read in full):** Zenith 2024-12-18 (Aave-fork listing scripts: 1 Med "empty market" fixed, 1 Low caps, 4 Info) · Zellic 2025-02-04 (`SoleraStaking`: 3 Critical/High admin-drain/DoS, all admin-gated, all fixed pre-deploy) · Zellic 2025-03-19 (`Looping`/`WrappedTokenGatewayV3`: 3 Info). **None audits the deployed Morpho vaults** — those rely on Morpho's own audits, and the code here is byte-identical to that audited upstream.
- **Incident history:** DefiLlama `hacks:[]`, no hallmarks; the canonical Morpho Blue / MetaMorpho / Stork code has no unremediated public advisory relevant to these versions. The deployed Morpho core matches current `morpho-org/main`. No prior incident tied to this exact deployment, its byte-identical siblings, or Stork's adapter was found. (Award-relevant duplication check: nothing here is a known published finding against this deployment — the valuable output is the intake correction, not a code bug.)

## 2.9 Where each contract's code / recovered behavior lives
- Canonical source confirmations: this file §2.3.
- Decoded markets: `data/morpho_markets.json` (47 markets).
- Deployed selectors: `data/deployed_selectors.json`.
- Recovered source: `src/StorkChainlinkAdapter_nALPHA.json`, `src/BlacklistHook.json`.
- Adapter + helper: `data/defillama_adapter_index.js`, `data/defillama_morpho_helper.js`.
