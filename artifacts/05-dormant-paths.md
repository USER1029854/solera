# Artifact 05 — Dormant-path register

Paths that fail the reachability gate **only** because a privileged or external party currently has them switched off / configured safely. Each is analysed as a finding would be, labelled contingent. These are not in the findings list (they are not unprivileged-reachable today) but they are where real money breaks if state changes.

---

## D-1 — Liquidation DoS via Nest `BlacklistHook` → bad debt
- **Path:** nALPHA/nOPAL (`0x593ccca4…` / `0x119dd7da…`) call `BlacklistHook.beforeTransfer(from)` on every transfer. A Morpho `liquidate` transfers seized collateral **from the Morpho singleton** to the liquidator. If Nest sets `isPaused=true` or `isBlacklisted[Morpho]=true`, that transfer reverts → liquidation of every nALPHA/nOPAL position becomes impossible.
- **Invariant broken:** "an unhealthy position can always be liquidated." Without it, a price decline produces unrecoverable bad debt.
- **What the exploit is worth:** up to the borrowed amount against these collaterals — **~$4.41M** ($3.509M nALPHA-market + $0.901M nOPAL-market) if a downturn coincides with a pause.
- **Who flips it & how fast:** Nest hook roles (`owner 0xa08a0dc4…`, `authority 0x93786916…`), instantly, one tx. **Not Solera-controlled.**
- **Current state (why dormant):** `isPaused=false`, `isBlacklisted[Morpho]=false`; liquidation transfers simulate successfully today.
- **Note:** blacklist checks only `from`, so a blacklisted borrower can still *receive* but not *send*; the DoS lever that matters here is the global pause / blacklisting Morpho.

## D-2 — Curator adds a manipulable-oracle or over-LLTV market → vault drain (Re7 has no guardian)
- **Path:** the Re7 vault owner (Safe `0xd6316ae3…`, curator powers, **guardian = 0x0**) can `submitCap`/`acceptCap` a new market after the 3-day timelock, e.g. one with a collateral it also controls or an oracle it can move, then borrow the vault's pUSD against near-worthless collateral.
- **Invariant broken:** "vault funds are only lent into markets whose oracle/LLTV the depositors would accept."
- **Worth:** up to the full Re7 balance (**~$4.95M**).
- **Who & how fast:** the 2-of-N curator Safe, gated by a **3-day timelock** — but with **no guardian to veto**, the only defence is depositors withdrawing within the window. Privileged, so out of the findings gate; but the missing guardian materially weakens the standard MetaMorpho protection.
- **Current state (why dormant):** all enabled markets use canonical Stork oracles; no pending cap/timelock changes observed (`pendingTimelock`/`pendingGuardian` empty).
- **Fix worth taking regardless:** set a guardian on the Re7 vault.

## D-3 — Stork staleness exploited during a NAV move
- **Path:** the price path has **no on-chain staleness check** (Stork `…UnsafeV1` + Morpho lib skips it). If Stork stops updating while the true NAV of nALPHA/nOPAL falls, Morpho keeps valuing collateral at the stale-high price; a borrower can hold/withdraw beyond true backing, or new borrows exceed real value → bad debt.
- **Invariant broken:** "collateral is valued at a current price."
- **Worth:** proportional to the gap × exposed size; bounded by the borrowed ~$4.41M.
- **Who & how fast:** requires Stork (external) to stall AND the RWA price to move — neither attacker-controlled; anyone can push a fresh signed price for 1 wei, closing the gap. This is why it is a degradation risk, not an unprivileged primitive.
- **Current state:** feeds updating (~30 min old); prices plausible.
- **Fix worth taking:** wrap the Stork adapter in a staleness/deviation guard (or use Stork's `…V1` getter with a heartbeat) so a stalled feed reverts rather than serving stale prices.

## D-4 — Stork oracle implementation upgrade
- **Path:** Stork proxy owner `0x771115b0…` upgrades `UpgradeableStork` to an implementation that returns arbitrary prices → immediate mispricing of all Solera markets.
- **Worth:** up to all Morpho TVL that borrows against Stork-priced collateral (~$4.4M+).
- **Who & how fast:** Stork admin, one tx. External, privileged.
- **Current state:** impl `0x48fd2cdd…` is canonical Stork.
