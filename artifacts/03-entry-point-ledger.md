# Artifact 03 — Entry-point ledger

Selectors were extracted mechanically from **deployed runtime bytecode** dispatchers (PUSH4 scan), not from source, and mapped against canonical Morpho/MetaMorpho ABIs. Raw list: `data/deployed_selectors.json`. Because the code is byte-identical canonical, the value-touching surface is exactly Morpho's — enumerated and dispositioned below.

## Coverage summary
| Contract | Address | Selectors extracted | Unprivileged & value-touching (deep) | Remainder (one-line disposition) |
|---|---|---|---|---|
| Morpho Blue | `0x42b18785…` | 28 | 8 | 20 (views, owner-only setters) |
| MetaMorpho v1.1 (Re7) | `0xc0Df5784…` | 78 | 4 | 74 (ERC20/4626 views, curator/owner/guardian-gated, permit, timelock getters) |
| MorphoChainlinkOracleV2 | `0x7824e4b3…` | 10 | 0 | 10 (all `view`) |
| StorkChainlinkAdapter | `0x9a137fdb…` | 12 | 0 | 12 (all `view`) |
| AdaptiveCurveIRM | `0x7420302d…` | 6 | 0 | 6 (view + `borrowRate` callable only by Morpho) |
| PublicAllocator | `0x58485338…` | 10 | 1 | 9 (views + owner/admin fee/flow-cap setters) |
| BlacklistHook | `0xb9b833b3…` | 11 | 0 | 11 (`beforeTransfer` view; pause/blacklist `requiresAuth`) |

> Selector extraction is a heuristic PUSH4 scan; counts are a lower-bound inventory of the dispatcher. Every value-touching selector below was confirmed by name against canonical Morpho/MetaMorpho. No wildcards.

## Morpho Blue `0x42b18785…` — the 8 unprivileged value-touching entry points
| Selector | Function | Guard / why not exploitable |
|---|---|---|
| `0xa99aad89` | `supply(marketParams,…)` | Adds liquidity; pulls caller's tokens. Canonical share math (virtual shares). No theft. |
| `0x5c2bea49` | `withdraw(…)` | Only withdraws caller's own shares (or via `setAuthorization`). Bounded by position. |
| `0x50d8cd4b` | `borrow(…)` | **Requires health check `borrowed ≤ collateral·price·LLTV/1e36`** using the Stork oracle; price not attacker-controllable (§ oracle). Cannot over-borrow. |
| `0x20b76e81` | `repay(…)` | Reduces caller's debt. Safe. |
| `0x238d6579` | `supplyCollateral(…)` | Pulls caller's collateral. Safe. |
| `0x8720316d` | `withdrawCollateral(…)` | Post-check keeps position healthy at oracle price. Bounded. |
| `0xd8eabcb8` | `liquidate(…)` | Only liquidates positions below LLTV; seizes collateral at oracle price + incentive. Requires an actually-unhealthy position (none at current oracle). Benefits solvency. |
| `0xe0232b42` | `flashLoan(token,assets,data)` | Unbacked flash loan; must be repaid in-callback or reverts. Canonical; no fee, no state left. Not a theft primitive against Morpho. |

Also present but privileged/neutral: `setAuthorization(0xeecea000)` / `setAuthorizationWithSig` (delegation over *own* position), `accrueInterest(0x151c1ade)` (permissionless, no value move), `createMarket(0x8c1358a2)` (permissionless but creates isolated new market — cannot touch existing vault funds), `setOwner/enableIrm/enableLltv/setFee/setFeeRecipient` (owner-only — and the owner is the **inert** contract `0x7d7d0076…`, so unreachable), plus views (`market`, `position`, `idToMarketParams`, `isAuthorized`, `isLltvEnabled`, `isIrmEnabled`, `nonce`, `DOMAIN_SEPARATOR`, `feeRecipient`, `owner`, `extSloads`).

## MetaMorpho Re7 `0xc0Df5784…` — the 4 unprivileged value-touching entry points
| Selector | Function | Guard / why not exploitable |
|---|---|---|
| `0x6e553f65` | `deposit(assets,receiver)` | Canonical ERC-4626 with `DECIMALS_OFFSET=12` virtual shares → inflation attack non-profitable. |
| `0x94bf804d` | `mint(shares,receiver)` | Same. |
| `0xb460af94` | `withdraw(assets,receiver,owner)` | Burns caller's shares; pulls from Morpho markets in `withdrawQueue`. Bounded by shares owned. |
| `0xba087652` | `redeem(shares,receiver,owner)` | Same. |
Curator/allocator/owner/guardian-gated (not unprivileged): `setCurator`, `setIsAllocator`, `setFee`, `setFeeRecipient`, `setSkimRecipient`, `submit/acceptTimelock`, `submit/acceptCap`, `submitMarketRemoval`, `setSupplyQueue`, `updateWithdrawQueue`, `reallocate`, `submit/acceptGuardian`, `skim`. Remainder = ERC20 (`transfer/approve/permit/…`) and ERC-4626/pending views.

## PublicAllocator `0x58485338…` — the 1 permissionless entry point
| Selector | Function | Guard / why not exploitable |
|---|---|---|
| `reallocateTo(vault, withdrawals, supplyMarket)` | Anyone may move a vault's liquidity **between its own enabled markets** within curator-set `flowCap`s, paying `fee`. **Cannot remove funds from the vault**; all target markets use Stork oracles. No theft; at most bounded rebalancing. |
Remainder: `setFlowCaps`/`setFee`/`transferFee` (owner/admin), `withdrawals`/`flowCaps`/`fee`/`admin`/`MORPHO` views.

## Oracle / Stork adapter / IRM / hook
All externally-reachable selectors are `view` (price/round/decimals/description/version/immutables) **except**: IRM `borrowRate` (callable only by the Morpho singleton, reverts otherwise) and BlacklistHook `pause`/`unpause`/`blacklist`/`unblacklist` (`requiresAuth`, Nest-only). No unprivileged value path.

## Conclusion
Every unprivileged entry point that touches value on the money-holding system is a canonical, audited Morpho/MetaMorpho function whose safety depends only on (a) canonical share/health math — confirmed byte-identical — and (b) the oracle price — signature-gated (not attacker-controllable). The ledger has no open row.
