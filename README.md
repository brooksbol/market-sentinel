# Market Sentinel

An independent utility for monitoring technical-indicator crossings on 19 fixed
equities and notifying one operator. Notifications support manual review; they
never authorize or execute a trade.

## Current scope

Market Sentinel is an **attention mechanism**: informational screening signals
prompt independent manual review, never execution or authoritative investment
recommendations. The Principal selected **Tradier** and accepts occasional extra
or missed screening signals from imperfect historical prices.

Implemented: standalone Pushover test transport, TA-Lib Stochastic(14,3,3), pure
crossing detection, and an explicitly invoked Tradier report for all 19 configured
symbols. Range inconsistencies produce structured warnings without price repair.
A pure full-universe formatter and explicitly authorized one-message Pushover
report are also implemented. Local opening/closing launchd delivery and a bounded pre-close preview are commissioned
and implemented, with a protected report-delivery ledger and wake/startup catch-up.
An on-demand local browser now reads those retained reports and delivery state.
RSI, SQLite monitoring/event persistence and automatic actionable alerts remain
unimplemented. This is
independent of Wheelwright's runtime, credentials and Product boundaries.

## Environment and development

Target: macOS, a maintained Python **3.12 or later**, and an iPhone with Pushover.
Offline tests can run on other Python-supported operating systems. macOS Keychain
integration and the local launchd installation are macOS-specific.

Use a separately installed maintained Python, not an obsolete system Python:

```sh
python3.14 -m venv .venv
.venv/bin/python -m pip install -e .
```

Production indicator mathematics use **TA-Lib==0.8.3**, the maintained Python
binding to the open-source C library. This current release is pinned for deliberate,
tested upgrades. NumPy is installed through TA-Lib's own dependency metadata;
there is no duplicate direct NumPy requirement. Tests use standard-library
`unittest` plus the installed numerical dependency. Packaging uses setuptools.
Routine verification must never contact Pushover or the operator's Keychain.

Binary wheels bundle the C library. Verified here: Python **3.14.10**, macOS arm64,
TA-Lib Python/C **0.8.3**, NumPy **2.5.4**, installed without a compiler, Homebrew
TA-Lib or a separate native-library installation. PyPI also publishes Python 3.12
macOS and Linux wheels; those platforms were not executed here. To require wheels:

```sh
.venv/bin/python -m pip install --only-binary=TA-Lib,numpy -e .
```

The chosen Python/OS/architecture must have matching wheels. Otherwise an explicit
source build needs a compiler and CMake; upstream 0.8.3 downloads and verifies its
pinned C source during that build unless configured to use an existing C library.
For future cloud packaging, prefer matching Linux wheels and rerun fixtures on
that runtime. No cloud runtime or Wheelwright environment is changed here. NumPy's
resolved version is recorded above, not separately pinned by this project.

```sh
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/market-sentinel --help
.venv/bin/market-sentinel push-test
```

The last command is safe: without `--send`, it sends nothing, reads no credentials
and exits **2**. The installed entry point also works as
`.venv/bin/python -m market_sentinel`.

## Pushover transport proof — implemented

This slice sends only this fixed test message:

> **Market Sentinel — Test**
>
> Push transport verification. No market signal or trading action.

It posts once to the fixed HTTPS Pushover endpoint with a 10-second network
timeout, normal certificate validation, no redirects and no ambient HTTP proxies.
It checks both HTTP 200 and integer JSON `status: 1`. It never prints credentials,
raw response bodies or raw transport errors. There are no automatic retries:
a timeout can occur after the provider accepted the notification.

Exit **0** means API acceptance only; exit **1** means request failure or unknown
acceptance; exit **2** means command misuse or the missing `--send` flag.
Neither a successful exit nor a provider response confirms phone delivery.

### Operator setup — do this yourself; do not share secrets

1. Install the [Pushover iPhone app](https://pushover.net/clients), create/sign into
   your own Pushover account, and enable iPhone notifications. The trial can be
   used before deciding whether to purchase the individual iOS license. This code
   creates no account and purchases nothing.
2. On your [Pushover dashboard](https://pushover.net/), find your **User Key**.
3. Use [Create an Application/API Token](https://pushover.net/apps/build) to register
   your own application named **Market Sentinel**. Choose the appropriate script/
   application type; obtain its **API Token/Key**. No market-data or brokerage
   account is involved. Never reuse example tokens from documentation.
4. Prefer **Keychain Access** on the Mac. In your login keychain, create two
   password items (File → New Password Item):

   | Keychain Item Name (service) | Account | Password |
   |---|---|---|
   | `market-sentinel.pushover` | `application-token` | Your application token |
   | `market-sentinel.pushover` | `user-key` | Your User Key |

   Enter values directly into Keychain Access, never into repository files or
   shell commands. The client reads them through `/usr/bin/security` only when
   `push-test --send` is explicitly invoked. macOS may ask you to allow Keychain
   access; a locked/missing item fails safely. Retrieval is limited to 15 seconds
   per item, so complete any access prompt promptly or run again after resolving
   it. Environment overrides take precedence and must supply both values.
5. **Stop until the operator explicitly authorizes one live transport test.**
   Provider setup alone is not permission for a coding actor to send a message.

After that authorization, the operator can run exactly once:

```sh
.venv/bin/market-sentinel push-test --send
```

Independently verify that the exact test appears on the locked iPhone, with the
app not foregrounded, and confirm receipt to the engineer. Check iOS notification
permissions and Focus settings if the API accepts but no notification appears.
Do not describe this as a market signal or an operational daily monitor.

### Initial environment handoff alternative (interactive zsh)

If Keychain has not been configured, hidden terminal input is acceptable. Never
type the actual values as command arguments or save them in an `.env` file inside
the checkout. The following subshell keeps values out of shell history, disables
tracing and drops its environment on exit. **It sends a real request: use only
after explicit authorization.**

```sh
(
  set +x
  read -rs 'PUSHOVER_APP_TOKEN?Pushover application token (hidden): '
  printf '\n'
  read -rs 'PUSHOVER_USER_KEY?Pushover user key (hidden): '
  printf '\n'
  export PUSHOVER_APP_TOKEN PUSHOVER_USER_KEY
  .venv/bin/market-sentinel push-test --send
)
```

Environment values are temporarily available to the child process and potentially
privileged local inspection. Use Keychain for ongoing operation. No command accepts
credentials as arguments, and argument errors do not echo supplied arguments.

### Failure handling and maintenance

- Rejected credentials/request: check the dashboard, token, User Key and active
  device. Fix setup before another authorized attempt; repeated requests do not
  repair authentication.
- Quota: wait for reset or investigate usage; do not loop. Network/TLS/server
  failure or timeout: acceptance may be unknown. Check the phone before authorizing
  another test; duplicate delivery remains possible after an ambiguous failure.
- Revoke/replace compromised credentials through the provider, update Keychain,
  unset stale environment overrides and authorize a fresh test. Never put old or
  new values in a report. Error output intentionally omits raw provider diagnostics.
- API acceptance, OS notification display and operator-confirmed receipt are
  separate observations. There is no receipt tracking or durable retry queue in
  this transport-only proof.

Tests mock HTTP and Keychain using synthetic credentials, including successful
request construction, rejected credentials, malformed/provider errors, timeout,
safe diagnostics, explicit send intent and CLI exit status. No live push is needed
for code-level completion. Stochastic fixtures and pure crossings are implemented
below. Future acceptance includes independent real-data validation, RSI, durable identities,
deduplication, missed-session recovery, all-symbol data validation, then scheduling.

## Full daily universe report — explicit one-message delivery

There are two separate notification products:

- **Actionable attention alerts:** future event-driven notifications for new
  downward crossings; automatic delivery and durable event identity remain planned.
- **Daily universe report:** replaces the proposed generic keep-alive. Always
  includes all 19 fixed symbols, sorted by unrounded smoothed K ascending, with
  symbol as tie-breaker. Columns show close (two decimals), whole-number Stochastic
  score and plain-language state. Crossings and currently oversold/overbought
  counts are distinct and use unrounded smoothed K. D remains in diagnostics only.

`market_sentinel.daily_report.format_daily_report(screening, demonstration=False)`
is pure: it accepts the evaluated dictionary produced by `tradier_report`, validates
its summary and per-symbol results, and returns one complete body. It performs no
price acquisition, indicator calculation, credential access, I/O or mutation.
`send_daily_report(token, user_key, screening, demonstration=False)` preflights
that body and calls Pushover exactly once with `monospace=1`; it never retries,
truncates, splits, sends attachments or omits configured rows.

The score displays rounded Stochastic(14,3,3) smoothed K as a whole number,
using Python's nearest-even rounding for exact halfway values. Internal K/D and
crossing inputs remain unrounded. `stochastic_state(k)` is a pure classification:

| Unrounded K | State |
|---|---|
| Below 20 | Oversold |
| 20 through 80, inclusive | Neutral |
| Above 80 | Overbought |
| Unavailable (`None`) | Unavailable |

These are technical screening states, not valuations or recommendations. A score
that displays 20 may still be Oversold, or a displayed 80 Overbought, because
classification and ordering use full precision. No D column is sent. D is still
calculated, validated and retained unchanged in the screening JSON.

All 19 symbol identities are required exactly once. Rows with known K sort by
unrounded K/symbol; failed or unavailable-K rows sort last by symbol. Explicit
upstream failures show `--` for unknown close/score and Unavailable for state.
Unavailable K contributes to neither oversold nor overbought counts. A real same-session close can still be shown. If only diagnostic D or
the adjacent comparison is unavailable, the known K still determines score, state
and ordering; a separate line identifies the missing diagnostics and evaluation
is incomplete. Existing source diagnostics remain untouched. The header
counts successfully usable evaluations (for example 18/19), not merely attempted
calculations. Incomplete reports explicitly label the number unavailable/failed
and show `Crossings: incomplete (N known)`, never a successful zero-signal claim.

Malformed/nonfinite prices or indicators, missing required fields (distinct from
explicit indicator nulls), duplicate/missing symbols, stale or mixed-session
substitutions and inconsistent summary counts raise `ReportError` before HTTP.
No price is repaired or silently substituted. Accepted range warnings remain
visible as `Warnings: N sample; M on session`, separating historical-sample
occurrences from those dated to the report session. This does not independently
certify calendar continuity or market-price truth.

The title is **Market Sentinel — Daily Report**, with **TEST** appended for a
demonstration. Demo bodies identify previously verified data and say they are not
a live scheduled result. The October 30, 2026 retained dataset formats to
**735 characters / 735 UTF-8 bytes**, including all 19 rows, two Oversold, nine
Overbought, zero new crossings and 13 sample warnings (zero on session). RSI
remains a separately authorized future slice; no RSI values or placeholders exist.

Pushover permits **1,024 UTF-8 characters**, not 1,024 bytes or percent-encoded
HTTP bytes. The shared transport validates UTF-8 encodability, body code-point
count and the separate 250-character title limit before HTTP. Combining marks
count individually; malformed surrogate text is rejected. It never rounds or
truncates to satisfy limits. Monospace applies inside supported Pushover clients;
mobile notification banners display plain text. HTML is not enabled. Priority,
sound and other delivery settings remain unchanged. [Official API requirements](https://pushover.net/api)
checked November 2, 2026.

Preview existing evaluated results without reading credentials or sending:

```python
import json
from pathlib import Path
from market_sentinel.daily_report import format_daily_report

# Existing screening JSON kept outside the public checkout.
screening = json.loads(Path("/absolute/path/outside/checkout/report.json").read_text())
body = format_daily_report(screening, demonstration=True)
print(body)
print(len(body), len(body.encode("utf-8")))
```

Only with explicit operator authorization for one real notification:

```python
from market_sentinel.pushover import load_credentials
from market_sentinel.daily_report import send_daily_report

token, user_key = load_credentials()
send_daily_report(token, user_key, screening, demonstration=True)
```

API acceptance does not confirm phone receipt. A timeout can follow acceptance;
check the phone before authorizing another attempt. This explicit-send helper has no automatic retry,
deduplication or delivery schedule; the separate local worker below owns scheduled delivery. The older fixed `push-test` and three-message
historical `demo_push` remain separate, tested commands; the latter is preserved
as a demonstration fixture, not the daily report product. Earlier RETEST receipt,
locked-screen display and audible delivery were independently operator-confirmed.
Each new live demonstration requires its own authorization and receipt confirmation.

The original K/D-column report was accepted in one Pushover request on November
2, 2026 and independently confirmed by the operator and latest iPhone screenshot.
The revised 735-character operator-friendly demonstration was accepted by Pushover
in one HTTPS request (HTTP 200/status 1), with monospace and unchanged priority/
sound settings. No retry occurred. The operator confirmed receipt and accepted
the revised display; the November 2 iPhone screenshot independently shows all 19
rows and the new score/state columns.

**159 offline tests passed** for the presentation slice. Classification boundaries,
full-precision sorting, unavailable/failure visibility, warning scope, whole-number
display, message-size preflight, no D display, and existing calculation/transport
regressions are covered. TA-Lib, Tradier acquisition, crossing rules, fixed
`push-test` and the historical `demo_push` implementation are unchanged.

## Stochastic(14,3,3) — TA-Lib migration complete

The Principal selected TA-Lib for production Stochastic and future RSI mathematics.
Market Sentinel owns input/session validation, crossing semantics and availability;
there is no indicator registry or parallel custom smoothing implementation.

Public API in `market_sentinel.stochastic` is retained:

```python
from datetime import date, timedelta
from market_sentinel.stochastic import DailyOHLC, crossed_below_20, stochastic_14_3_3

# Synthetic caller-supplied dates, not actual exchange-calendar observations.
bars = [DailyOHLC(date(2026, 1, 1) + timedelta(days=i), 60, 110, 10, 60) for i in range(18)]
points = stochastic_14_3_3(bars)
assert (points[-1].raw_k, points[-1].k, points[-1].d) == (50, 50, 50)
assert crossed_below_20(20, 19.999999999) is True
```

Immutable `DailyOHLC(session, open, high, low, close)` inputs produce an immutable
point per supplied session: `session`, `raw_k`, `k`, `d`, `crossed_below_20`,
`zero_range`, and per-session `warnings`. Empty input returns `()`. Inputs are float64 arrays for this exact call:

```python
slow_k, slow_d = talib.STOCH(
    high, low, close,
    fastk_period=14, slowk_period=3, slowk_matype=0,
    slowd_period=3, slowd_matype=0,
)
```

Both moving averages are simple (type 0). **K/D come from TA-Lib.** `raw_k` is a
small, separately calculated **informational** value using the original 14-session
high/low formula, not a TA-Lib output and never a trigger. No custom K/D smoothing
remains. No prices, intermediate results or outputs are deliberately rounded.

### Verified numerical conventions and migration differences

The pre-migration implementation and fixtures are preserved in commit
`d086ff27863a78d90d59509a49fa187737c6f902`. Differences below are deliberate and
independently tested, not silently rewritten reference values.

| Concern | Prior custom implementation | TA-Lib migration |
|---|---|---|
| Raw K | First at observation 14 | Retained as informational at 14 |
| K/D warm-up | K at 16; D at 18 | STOCH exposes **both at 18** (lookback 17) |
| Earliest crossing | Observation 17 | **Observation 19**: first available K has no previous available K |
| Exact flat range | Raw/K/D unavailable in affected windows | Library returns numeric zero; Market Sentinel masks affected outputs as unavailable |
| SMA precision | `math.fsum` on each window | TA-Lib's rolling floating-point sums; tiny residuals possible |
| Machine-near-flat range | Exact-formula raw K | TA-Lib's relative zero tolerance may produce K/D=0 even for a nonzero range |
| Extreme finite magnitude | Safe custom formula could handle it | Reject OHLC when `high + low` is nonfinite; TA-Lib's magnitude guard would otherwise misleadingly return zero |

**Exact zero-range availability:** raw K is `None` with `zero_range=True` when the
14-session highest high equals the lowest low. K is masked if any of its three
contributing ranges is unavailable from warm-up or exact flatness; D checks five
contributing ranges. Overflow of informational raw K alone does not mask finite
TA-Lib K/D. This small validity mask retains the existing no-undefined-signal
policy. It performs no substitute indicator calculation and never skips a gap.
TA-Lib still computes K/D; after those affected windows pass, its outputs resume.

**Near-flat convention:** TA-Lib C 0.8.3 uses a scale-aware zero test against
`abs(highest) + abs(lowest)`. For low=100 and high=close=100+1e-12, informational
raw K is 100, but library K/D are 0. `zero_range` means **exact** zero range, so is
false in that fixture. This library numerical convention is adopted under the
TA-Lib selection; near-flat transitions can consequently differ from the prior
custom calculation. It is distinct from missing data and from the exact-flat mask.

**NaN/invalid data:** missing/nonfinite inputs fail before TA-Lib is called. Direct
library probing shows a NaN close can contaminate the remaining SMA series rather
than recover after its nominal window; H/L NaNs can contaminate later. Market
Sentinel never passes these inputs or fills them. Nonfinite library outputs map to
`None`; adjacent unavailable K values cannot establish a crossing.

**Floating-point behavior and accepted warned data:** outputs are never clamped
or rounded. Finite K/D may be outside [0,100] when a reported close is outside its
rolling range; the Principal's screening policy accepts those numerical outputs.
`crossed_below_20` therefore accepts finite values outside [0,100], retaining the
exact comparison `previous >= 20 and current < 20`. Nonfinite inputs to the helper
remain errors; unavailable library outputs become `None` and cannot establish a
crossing. This supersedes the former bounds guard, without changing the threshold,
SMA parameters, direction or adjacent-session semantics. Raw K and D never trigger.
A recovery to exactly 20 or above permits a subsequent crossing. No durable event
identity, re-arming store, notification or deduplication is implemented.

### Input and validation contract

Supply one security's chronological completed sessions on a consistent OHLC
adjustment basis. Session identity must be `datetime.date`, not string/datetime;
dates must strictly increase without duplicates. All OHLC fields must be finite
Python int/float values (not booleans/strings), with
`open > 0`, `close > 0`, `0 < low <= high`, and safe magnitude as described above.
Open/close outside [low,high] remain unchanged and produce `RangeWarning` records
(`session`, `code`, `value`, `low`, `high`) on each corresponding point. Structurally invalid
records/values/order raise `ValueError`; a missing dataclass constructor argument
raises `TypeError`. The entire input is validated before calculation.

The caller establishes consecutive completed trading-session coverage. This pure
layer cannot distinguish holidays from omitted sessions or infer market completion.
It does not sort, interpolate, fill, adjust prices, fetch data or retain state.
Revised observations must be supplied explicitly for recomputation.

### TA-Lib migration evidence

At the TA-Lib migration on November 2, 2026: **60 offline tests passed**, including all 20
unchanged Pushover tests, on Python 3.14.10. Editable and clean non-editable wheel
installation were exercised; package dependency checks and safe CLI behavior passed.

Hand-derived fixtures remain authoritative checks on standard arithmetic: fixed
range [10,110] and closes `10+x` give raw K=x. The unchanged reference sequence
`30,60,90,30,0,0,0,60,0,0,0` has mathematical K
`None,None,60,60,40,10,0,20,20,20,0` and first D `160/3`, then `110/3`.
TA-Lib withholds the two early K=60 values to align outputs; the exposed results
match within 1e-12. Existing flat-window and rolling-extreme fixtures are retained.
Tests explicitly classify changed availability, library tolerance, NaN propagation,
parameterization, bounds noise, unsafe magnitudes and full-precision crossings.

**TradingView comparison is no longer a mandatory acceptance gate or dependency.**
Independent synthetic references plus later, separately authorized real-data
validation replace it. The subsequent Tradier acceptance evidence is recorded
below. This earlier library migration itself acquired no prices or credentials.

Upstream sources checked November 2, 2026:
[Python package metadata/wheels](https://pypi.org/project/TA-Lib/0.8.3/),
[installation documentation](https://github.com/TA-Lib/ta-lib-python),
[STOCH C implementation](https://github.com/TA-Lib/ta-lib/blob/v0.8.3/src/ta_func/ta_STOCH.c),
[scaled-zero guard](https://github.com/TA-Lib/ta-lib/blob/v0.8.3/src/ta_func/ta_utility.h).

## Tradier — selected provider, 19-symbol informational reporting

The explicitly invoked command uses one `GET /v1/markets/history` per configured
symbol. It requests daily OHLCV over explicit dates and calculates Stochastic
using the same normalized bars a future RSI slice can reuse. There are no account,
order, options, notification, storage or scheduler operations. No new dependency.

### Warning versus failure policy

The Principal accepts mixed dividend-related historical close conventions for
screening. Tradier's documented basis is split-adjusted/dividend-unadjusted, but
observed pre-dividend closes can differ from that stated convention. **Use the
prices as supplied.** Do not correct dividends, alter high/low, clamp closes,
substitute previous prices, discard rows or reconcile providers automatically.

- **Warnings:** `close_below_low`, `close_above_high`, `open_outside_range`.
  Every occurrence records session, supplied value and low/high. Warned prices
  still enter TA-Lib and may establish a crossing. Reports are screening evidence,
  not independently verified market truth. Warnings on excluded rows remain
  visible and are labeled excluded from calculation.
- **Failures:** missing/malformed/nonfinite/nonpositive required prices, high < low,
  unsafe TA-Lib magnitude, malformed dates, duplicates or out-of-order sessions,
  invalid supplied volume, empty history and acquisition errors. Structurally
  invalid OHLC is identified as a failure, not a fourth nonfatal range warning.
- **Unavailable indicators:** warm-up, exact flat-range masks or nonfinite library
  outputs remain unavailable. Do not fabricate values or bridge missing K values.
  Nonfinite informational raw K also becomes unavailable if arithmetic overflows.

Chronology must be strictly increasing. The old normalization sort is removed;
`History.reordered` is retained for compatibility and is always false on accepted
input. Optional/null volume stays `None` and is reported. Invalid rows reject the
symbol, including invalid rows after the cutoff; no row is silently discarded.

### Interfaces, report and completion status

- `tradier.load_token(environment)` retrieves credentials separately.
- `tradier.fetch_history(token, *, symbol, environment, start, end, completed_through)`
  performs one fixed-endpoint HTTPS GET. `normalize_history(payload, **same_metadata)`
  is the pure validation entry point and returns immutable `History`, including
  chronological `DailyOHLC`, aligned volumes, exclusions and `warnings`.
- `tradier_report.history_report(history)` returns latest close/K/D, adjacent-bar
  crossing availability, historical crossings, warning counts/details, staleness,
  warm-up count and unavailable post-warm-up sessions.
- `python -m market_sentinel.tradier_report ... --fetch` evaluates the selected
  universe once. `--universe active` is the default: it follows the scheduler's
  existing `aristopaper-hourly` marker in the normal automatic-report directory.
  While that trial is enabled, the CLI selects the same 70-symbol Aristopaper
  watchlist; otherwise it selects the original 19. `--universe original` explicitly
  selects the 19-symbol subset, and `--universe aristopaper` explicitly selects 70
  without enabling the scheduled trial. Selection only reads marker metadata;
  it never creates a marker, writes state, starts a worker or sends notifications.
  JSON is labeled **Market Sentinel — Informational Screening Results** and
  includes a manual-review notice, UTC evidence timestamp and batch summary.
  `universe.requested`, `universe.selected` and `universe.symbols` make the selected
  membership explicit; summary coverage counts apply to that membership.
  A command without `--fetch` prints the selected universe/count and reads no
  credentials or market data. For example, this safe dry run shows the current
  selection (add `--universe original` to inspect the 19-symbol alternative):

  ```sh
  ~/kiro/market-sentinel/.venv/bin/python -m market_sentinel.tradier_report \
    --environment production --start 2026-11-02 --end 2026-12-01 \
    --completed-through 2026-12-01
  ```

  Add `--fetch` only when intending live acquisition. Date validation, historical
  range/warning semantics, partial results and access/quota stop behavior are
  unchanged. The 70-symbol selection remains the pinned research watchlist, not
  an automatically refreshed S&P index feed; existing symbol/provider failures
  remain explicitly unavailable rather than being repaired by universe selection.

A finite warned result is `calculated_with_warnings`; warnings alone do not make
it incomplete. Summary statuses are `complete`, `complete_with_warnings`, or
`incomplete`. Acquired, evaluated and usable-latest symbol counts distinguish
successful zero-crossing runs from failures. Missing latest K/D, unavailable
adjacent K comparison or cutoff staleness is degraded; unavailable crossing flags
are JSON null. Historical warning details remain visible even when latest data
is usable. Repeating a report may show the same crossing: no durable deduplication.

A symbol-specific acquisition, data or calculation failure remains in the report
and evaluation continues for other symbols. Authentication/entitlement or quota
failure stops further requests, marking unattempted symbols explicitly. Exit 0
means every selected symbol's latest evaluation is usable, with warnings allowed; exit 1 means
setup failure or incomplete evaluation; exit 2 means command misuse/no fetch intent.

The caller certifies the completed-session cutoff. Later rows are excluded before
calculation, never assumed complete because the API returned them. The CLI remains
conservative: end/cutoff must predate today in America/New_York and the cutoff
cannot be a weekend. Date ranges are bounded to 366 calendar days. The library
can accept a separately certified same-day cutoff; it does not establish finality.

**Calendar continuity is not implemented in the command.** Its report says
unverified; omitted weekdays cannot be distinguished from exchange holidays.
`complete` describes batch processing, not independent exchange-calendar proof.
Coverage is checked separately for the bounded manual evidence. The automatic
worker below now verifies calendar continuity and regular-session close times.
Same-day publication latency and finality remain unproven: a missing bar delays
the closing report rather than substituting an earlier session. No multi-session
timing study is installed.

### Secure setup and operation

Keep the existing production token outside Git. In macOS Keychain Access → login
→ File → New Password Item, use service **`market-sentinel.tradier`**, account
**`production-token`**, and the token as its password. Sandbox uses the separate
account **`sandbox-token`** and matching token. Do not paste secrets into chat,
arguments, source, issues or logs. No credentials were created or changed here.

Portable alternative: securely inject `TRADIER_TOKEN` at runtime. It overrides
Keychain, including rejecting empty values. Hidden interactive zsh handoff:

```sh
(
  set +x
  read -rs 'TRADIER_TOKEN?Tradier production token (hidden): '
  printf '\n'
  export TRADIER_TOKEN
  # Run the authorized command below within this subshell.
)
```

Personal Tradier tokens grant full account access even though this code only
requests history. They persist until regenerated. No market-data-only personal
scope or OAuth flow is introduced. Keychain retrieval is limited to 15 seconds;
macOS may require operator approval. Environment values may be visible to
privileged local processes. Never reuse Pushover service identifiers or keys.

```sh
.venv/bin/python -m unittest discover -s tests -v
# Safe: no --fetch; reads no credentials, sends no requests, exits 2.
.venv/bin/python -m market_sentinel.tradier_report --environment production \
  --start 2026-02-01 --end 2026-10-30 --completed-through 2026-10-30
```

Append `--fetch` only for an authorized live run. This targets about 189 completed
sessions per symbol. For later runs, explicitly select a known completed exchange
session and sufficient preceding history; the command does not guess holidays.
Keep raw responses and operating reports outside the public checkout.

HTTPS uses normal TLS verification, no redirects/ambient proxies, a 15-second
network timeout, a 1 MB response cap and no automatic retry. Errors suppress raw
provider bodies, headers and credentials. Both HTTP 400 `Quota Violation` and 429
are recognized. Production market-data quota is documented as 120/minute/token;
sandbox 60. This command makes at most one history request per selected symbol; sandbox's delayed
data is not equivalent evidence of production freshness.

### Bounded acceptance evidence — November 2, 2026

**115 offline tests passed** on Python 3.14.10/macOS arm64, including all unchanged
Pushover tests. Earlier strict range-rejection, sorted-input and three-symbol
expectations were explicitly updated for this Principal-authorized policy; the
underlying test cases were retained. New tests cover the three observed CLX/MCD
rows, unchanged source values, warning classes, finite out-of-range K/D, nonfinite
outputs, fatal input, partial failures and successful quiet/warned batches.

Production verification made exactly **19 history requests**, all HTTP 200.
Every symbol returned **189 completed sessions, February 2–October 30, 2026**.
A separate bounded check against the published exchange calendar found no missing
or unexpected dates. All latest K/D values and adjacent comparisons were usable;
there were **zero October 30 downward crossings** and **13 close-below-low warnings
across nine symbols**. The known CLX April 21 and MCD March 2/August 31 rows now
calculate with warnings and unchanged values. No symbol failed. Raw responses,
full-precision results, historical crossings, timestamps and hashes remain outside
Git. This establishes the bounded manual screening path, not daily-bar finality,
independently verified prices or unattended operation. No live notification sent.

Official references:
[history](https://docs.tradier.com/market-data/get-historical-pricing),
[market-data conventions](https://docs.tradier.com/docs/market-data),
[authentication](https://docs.tradier.com/docs/authentication),
[rate limits](https://docs.tradier.com/overview/rate-limits).

## Remaining monitor requirements

Keep scheduling, data acquisition, pure indicator calculations, crossing
detection, persistence and notification transport independently replaceable.
Implement two concrete indicators, not a general technical-analysis framework.

Fixed initial universe:

`CLX, O, CVX, NUE, ADM, MCD, IBM, XOM, CAT, TGT, SWK, SHW, WMT, PG, ABBV, APD, TROW, KO, PEP`

- **Stochastic(14,3,3):** raw close position in the rolling 14-session high/low
  range; three-period SMA for displayed %K; another three-period SMA for %D.
  Trigger on smoothed %K; %D is informational, not a crossover requirement.
- **Wilder RSI(14):** closing-price changes, initial 14-change arithmetic averages
  and recursive Wilder smoothing. Trigger on RSI itself.
- Both trigger only when the previous completed-session value is **>= 20** and
  the current completed-session value is **< 20**, using unrounded values.
  Re-arm independently per symbol and indicator after recovery to >= 20.
- Calculate and record both indicators; initially enable Stochastic notifications
  only. Higher expected event frequency is an operational-testing hypothesis,
  not evidence of better acquisition performance. RSI remains a separate
  acquisition-signal hypothesis. Any historical strategy study is a separate task.
- Stochastic delegates K/D to TA-Lib with the explicit policies above. RSI will
  also use TA-Lib in a separate slice. Independent numerical fixtures and later
  real-data/session validation are required; TradingView comparison is optional.

**Data:** Tradier is selected. The 19-symbol informational command is implemented
above. Source OHLC is preserved, and accepted range warnings remain visible.
Future monitoring must establish completed sessions, calendar coverage, freshness
and revision handling. Missing data is failure, never proof of no crossing.

**State:** eventual local SQLite retains inputs/provenance, event identities,
per-symbol/indicator progress, run status, notification attempts and sanitized
provider responses. Event identity includes symbol, indicator/configuration,
threshold/direction and completed session date. Recover unprocessed sessions
chronologically; prevent ordinary duplicate alerts. Exactly-once event recording
does not imply exactly-once notification delivery.

**Daily universe report: “Nothing is something.”** Every completed session should
eventually have one accountable report containing all 19 symbols, ordered by
ascending unrounded Stochastic K, regardless of crossing activity. This replaces
the generic keep-alive. Explicit single-message formatting/delivery is implemented
above; the local worker below adds a delivery ledger and automatic twice-daily delivery. Actionable new
crossing alerts remain a separate product. Incomplete evaluation must not be
presented as successful zero signals. Future state must retain failures, retries
and revisions; exactly-once phone delivery is not promised.

**Scheduling:** the Principal superseded the proposed 18:37 window with opening
and closing checks at approximately 09:31 and 16:01 Eastern, with wake/startup
catch-up. This local report scheduling is implemented below. Catch-up delay while
the Mac is off is accepted; actionable alerts remain unimplemented.

## Automatic opening and closing reports — local macOS operation

The Principal explicitly authorized activation on November 2, 2026. This is a
local **LaunchAgent**, not cloud hosting. The operator must be logged into the
Mac; sleep or power-off delays delivery until wake/login. No always-on promise
is made. There are **two completed-session reports per trading day**, plus the preview below:

- **Opening, open +1 minute (normally 09:31 America/New_York):** uses the previous
  completed session, never the current intraday bar. It also recalculates that
  session from freshly retrieved history, so overnight corrections may be visible.
- **Closing, close +1 minute (normally 16:01 Eastern):** uses that day's completed
  regular session. Early closes follow Tradier's regular-session calendar (for
  example 13:01 Eastern). Holidays/weekends generate no new report slots.

Every report identifies the observation date/type and the completed **data session**.
The crossing count concerns that data session, not newly delivered event alerts;
opening and the previous closing report can describe the same crossing. This does
not activate event-driven actionable notifications. K/D math, thresholds, warning
policy, sound and priority are unchanged.

`market_sentinel.scheduled_report` separates due-slot selection, acquisition,
formatting and sending. `launchd` checks once per minute while awake, with
`RunAtLoad` and calendar ticks coalesced on wake. These ticks are **local checks**,
not one market-data request per minute. Eastern `ZoneInfo` handles DST independently
of the Mac's time zone. Tradier's `/v1/markets/calendar` supplies regular sessions;
complete month responses are validated, historical months cached, and the current
month refreshed daily. No assumed weekday calendar fills omitted bars.

For each due slot, the worker requests **19 contiguous completed exchange sessions**
through the target session for all 19 symbols, one history request per symbol.
TA-Lib STOCH(14,3,3), with both smoothing types SMA, has a 17-bar lookback:
K/D first appear on bar 18; bar 19 supplies the adjacent-session comparison.
The exchange calendar selects the start date, including holidays. Missing,
invalid or unexpected in-window bars make that symbol unavailable; none are dropped,
bridged, fabricated or replaced with older evidence. Exact-flat/unavailable
comparisons also make only that symbol unavailable. Finite price-range warnings
remain visible, without clamping. Warning totals and historical crossings now describe this recent window.

The scheduled report's authoritative calculation basis is a fresh 19-session
window, recorded in its evidence JSON. The general historical CLI remains strict
about its entire explicitly requested range. Scheduled acquisition does not request
obsolete history; if Tradier nevertheless returns dated rows before the requested
start, only those rows are excluded before price validation. Their dates and invalid
OHLC dates are retained as `excluded_old_sessions` and `invalid_old_sessions` in
report evidence (no raw invalid values). Rows whose dates cannot establish their
scope still fail closed, as do duplicate
or out-of-order in-window rows and unexpected newer rows. Proven older rows cannot
block the calculation even if duplicated or out of order; response size bounds
still apply.

**Numerical qualification:** the mathematical SMA dependency is finite, but TA-Lib's
rolling sums retain start-dependent floating-point roundoff. On installed TA-Lib
0.8.3, comparing the last two K/D values of 1,000 seeded synthetic 190-bar histories
with fresh 19-bar calculations gave maximum absolute difference
`1.9184653865522705e-13`, with zero changed crossings. This is measured evidence,
not a universal error bound. A constructed exact-20 boundary produced
`19.999999999999982` with the long history versus `20.0` with the recent window,
changing that crossing. We explicitly adopt the recent basis, rather than promise
bitwise historical parity or add a rounding/tolerance rule. The strict full-precision
`previous K >= 20 and current K < 20` classification remains unchanged. Previously
accepted reports/evidence are not recomputed or resent. Numerical regression tests
preserve both the ordinary comparison and this boundary distinction. November 12
verification also compared the same fresh provider observations for the 14 symbols
whose full history remained valid: maximum last-two K/D difference was
`1.5631940186722204e-13`, with no crossing changes. Full-history comparison for the
other five was unavailable because of the invalid March bars. Comparing fresh data
against the November 11 retained report showed a larger `0.07657805491755454`
maximum K/D difference and no crossing changes; the fresh **long** calculation also
differed from that retained evidence, so that difference cannot be attributed to
the recent-window policy alone.

**Symbol isolation (November 16, 2026):** every scheduled snapshot includes all 19
configured symbols. Individual acquisition, validation and calculation failures are
retained as sanitized unavailable rows; successful peers are still delivered.
Authentication/entitlement and quota errors stop unnecessary requests; unrequested
symbols are explicitly named, while already verified results remain available.
Coverage (for example `18/19 available`) and known crossing counts are separate from
unavailable evaluations. Zero known crossings with missing evaluations does not mean
no signal. Compact scheduled text preserves K ordering, closing prices, states,
warning counts and every symbol within Pushover's 1,024-character limit. Very wide
numbers use scientific display notation, with classification and sorting based on
full precision. All-symbol failure sends one `0/19 available` report with unavailable
rows, reason categories and recovery status, rather than only an error alert.
Detailed sanitized symbol reasons and acquisition timestamps remain in report JSON.

**Bounded recovery:** per-slot progress retains verified results for exactly the
same slot and completed session. Only unresolved symbols are fetched after each
15-minute backoff; new successes are retained even if another symbol still fails.
The initial snapshot is immutable. An accepted partial/unavailable report starts a
separate `<slot>:recovery` delivery identity in the ledger. Incomplete recovery updates
status/progress silently; when every symbol is verified, at most one `UPDATE Opening`
or `UPDATE Closing` notification identifies the original observation date. Retained
successes are not refreshed, so per-symbol acquisition timestamps can differ; no
other session's data is reused. Before a newer report of the same type runs, any
older waiting recovery expires with a recorded reason. Closing does not expire
opening recovery. Unknown sends remain unknown and require explicit reconciliation;
they do not start an automatic recovery notification chain.

Publication at the scheduled minute is not guaranteed: bounded concurrent, rate-limited network
requests/timeouts take time, sleep delays checks, and a provider may revise completed
bars. Missing data never become stale or fabricated values.

Runtime files are protected (directory 0700, files 0600) outside the checkout:

`~/Library/Application Support/Market Sentinel/automatic-reports/`

- `state.json`: activation date, cached calendars and per-observation delivery
  intent/acceptance. **Preserve this file**; deleting/resetting it can duplicate
  reports or lose recovery history. This small report ledger is not the planned
  SQLite event/monitoring subsystem.
- `YYYY-MM-DD-opening.json` / `...-closing.json`: initial screening evidence.
- `...-progress.json`: atomically updated same-slot recovery progress; successfully
  evaluated symbol rows are retained unchanged. `...-recovery.json`: immutable full
  recovery evidence. A timestamp suffix preserves any already-existing snapshot;
  each delivery entry's `evidence_file` records the exact file used. No old report
  files or ledger entries are overwritten/reset by installation.
- `worker.log` (bounded, one rotated predecessor) and `launchd.log`: sanitized
  diagnostics. Per-slot `last_failure`, `last_attempt`, `retry_after`, failure count
  and recovery time retain acquisition outcomes independently of delivery status.
  Top-level `last_failure` summarizes unresolved acquisition failures.

A nonblocking file lock prevents overlapping workers. At most **one eligible report
acquisition per invocation/minute tick** runs. Never-attempted due slots run before
retries; otherwise the least recently attempted eligible slot runs first (due time
breaks ties). An opening failure therefore cannot monopolize the closing slot, even
when its backoff expires. All missed slots remain eligible for recovery; holidays,
early closes, schedules and wake/login catch-up are unchanged. Legacy global
pre-send backoff/failure is attached to its pending slot on upgrade without resetting
the ledger. Calendar acquisition failure, which prevents verified slot selection,
retains a shared 15-minute backoff.

**One notification experience:** symbol failures produce the partial or unavailable
market report, with no redundant `report unavailable` alert for that attempt.
Operational alerts remain for failures that prevent constructing/delivering a report
at all (for example calendar selection or preflight/persistence failures). Accepted
partial reports do not generate further operational pushes during recovery; genuine
recovery failures remain in protected status/logs. Existing alert identities remain
intact across upgrade. Calendar failures have one alert identity per Eastern date;
other pre-report failures have one per slot. Credentials must be available for any
phone notification; protected status/logs remain available when push reporting fails.

The existing version-1 ledger accepts additive recovery metadata. Legacy accepted
or uncertain slots without a recovery identity are terminal: upgrade does not replay
them or infer recovery from an old failure alert. Legacy pending slots may deliver a
new partial snapshot without repeating their earlier failure alert. No reset or
scheduler reinstallation is used.

For both market reports and operational alerts, intent is atomically persisted/fsynced
**before** push HTTP. Acceptance is recorded separately. Accepted sends are never
ordinarily resent. A crash during send, timeout, rejection or other send exception
leaves acceptance unknown and **does not automatically retry that notification**.
Interrupted intents become unknown on recovery. Inspect the phone and ledger before
separately authorizing manual reconciliation. Unknown failure-alert delivery does not
stop market-data retries or a later recovered report. A successfully accepted full
initial report or recovery update
records recovery while preserving its failure history. Original and recovery-update
acceptance remain separate; neither proves phone receipt. Subsequent report slots
remain independent. API acceptance never proves phone receipt. Local storage failure
or missing/locked Keychain can still require operator attention.

Inspect operation (no notifications sent by `--status`):

```sh
.venv/bin/python -m market_sentinel.scheduled_report --status
launchctl print gui/$(id -u)/com.market-sentinel.daily-reports
```

Explicit installation/activation, only after operator authorization:

```sh
.venv/bin/python -m market_sentinel.scheduled_report --install
```

Installation refuses to overwrite an existing ledger or LaunchAgent. It creates
`~/Library/LaunchAgents/com.market-sentinel.daily-reports.plist`, referencing this
checkout's absolute virtual-environment Python and working directory; no secrets
are in the plist. Keep the checkout/venv at that location. The worker uses the
existing protected Keychain credentials, with no account/order endpoints or new
credentials. It sends scheduled universe reports and bounded operational failure alerts, using
the existing Pushover transport. To stop, preserving the ledger:

```sh
launchctl bootout gui/$(id -u)/com.market-sentinel.daily-reports
```

To resume the preserved installation, use `launchctl bootstrap gui/$(id -u)` with
the existing plist path (rather than `--install`). A future cloud deployment and
SQLite/event deduplication remain separate decisions. Offline tests cover calendar
validation, holiday/early-close/DST boundaries, independent catch-up, full coverage,
stale-data delay, accepted/ambiguous sends, intent-before-HTTP, locking and secret
redaction. [Tradier calendar](https://docs.tradier.com/market-data/get-market-calendar)
and the installed macOS `launchd.plist(5)` wake semantics were verified November 2,
2026. No data publication SLA is inferred.

**Activation verified November 2, 2026:** the installed LaunchAgent completed its
first unattended run with exit 0. Existing Keychain credentials were accessible,
ten calendar months were validated, and all 19 production histories contained
189 matching sessions through October 30. The opening catch-up report had zero
new crossings and 13 sample warnings (zero on session), fit in 712 ASCII
characters/UTF-8 bytes, and was accepted by Pushover. This verifies launchd-to-API
operation; phone receipt for this newly automatic report still requires independent
operator confirmation. Future closing-bar publication time remains unverified.

## Pre-close preview — close minus 30 minutes

Commissioned November 20, 2026. The existing minute LaunchAgent also checks one
`YYYY-MM-DD:preclose` identity, due 30 minutes before the exchange calendar's
regular-session close: normally **15:30 Eastern / 13:30 Mountain**; a 13:00 Eastern
early close moves it to **12:30 Eastern / 10:30 Mountain**. Holidays/weekends have
no slot. Opening and closing schedules and completed-session calculations are
unchanged. No separate service, credentials, options-chain acquisition or trade
capability is added. The push prompts the operator to review chains independently.

The preview is **provisional**, not a completed daily signal. For each symbol,
Tradier production `markets/history` supplies 18 verified contiguous completed
exchange sessions; `markets/timesales` supplies today's regular-session `1min`
OHLC with `session_filter=open`. The developing daily bar uses the first minute's
open, maximum high, minimum low and latest returned close. The newest minute may
still be forming. Its bucket-start timestamp is shown conservatively as the data
time, **not** an independently verified last-trade timestamp. The data-time range
across available symbols is in Eastern Time. A minute must be no more than 180
seconds old when acquisition completes; timestamps, exact session-long minute
continuity, daily-history calendar coverage and positive/finite OHLC are checked.
Missing minutes are unavailable, never assumed to mean no trades or filled.
Finite out-of-range prices retain structured warnings and are not clamped.

TA-Lib STOCH(14,3,3), SMA/SMA, runs on the 18 completed bars plus exactly one
provisional bar. The previous K is computed from the same sequence. The push lists
all known oversold names (`K < 20`) by **full-precision K**, with symbol tie breaks;
rounding is display only. It names unavailable symbols and reports coverage.
Endpoint comparisons describe below-20 or back-at/above-20 changes **since the
previous completed close**. They do not claim an observed crossing tick, the full
intraday path, or that a provisional condition will persist to the close. Missing
symbol evaluations do not imply no signal. Evidence retains per-symbol timestamps,
completed inputs, the provisional candle, comparisons and warnings. Its
`completed_session` remains the prior completed day; `provisional_session`
identifies today explicitly, avoiding a false claim that today's candle is final.

Preview work takes priority over old report-recovery work during its short window.
Partial and even zero-coverage previews disclose unavailable evaluations using the
existing symbol-isolation policy. There is **one push**, no recovery-update chain
for an accepted preview. Pre-send failures can retry after the existing 15-minute
backoff, obtaining fresh intraday inputs rather than reusing an old partial candle.
Accepted and uncertain sends never automatically resend. Operational preview
failures are retained in state/logs, without a redundant failure push.

**Hard expiry:** no preview catch-up is created at/after the scheduled close.
Waiting previews become `expired` with a reason. Expiry is checked before and after
acquisition, after credential lookup, and by an optional transport callback after
request preparation immediately before HTTP begins. That known no-send outcome is
recorded as expired, while an actual transport exception remains unknown. Original
opening/closing paths do not use the callback. An HTTP request started before the
close may be accepted or reach a phone afterward; neither provider/device latency
nor phone receipt is controlled or guaranteed. Sleep/login and retries can deliver
only while the preview window is still open. Installation adds no LaunchAgent and
preserves existing report JSON, logs and ledger entries. Version-1 ledger metadata
adds `kind=preclose`, `expires`, and the terminal `expired` status for this slot.

### Provider verification and precise coverage gap

Official [Tradier market-data documentation](https://docs.tradier.com/brokerage-api/market-data)
describes production real-time equities and 1-minute time-and-sales data (20 days
with the open-session filter); sandbox data are delayed. Existing production market
data credentials support the endpoint. A bounded **retrospective** November 20
probe requested data through the 15:29 Eastern bucket, representing the moment just
before the normal preview. Thirteen of 19 symbols supplied usable history and
contiguous regular-session inputs. This verifies the acquisition/calculation path,
not live pre-close publication latency or a complete-universe availability SLA.

The six unavailable symbols had missing minute intervals. Follow-up reads over
09:30–15:29 Eastern observed: CLX 358/360 intervals (missing 10:42, 14:10); ADM
358/360 (10:42, 11:58); SWK 350/360; SHW 357/360; APD 345/360; TROW 355/360.
For these follow-up responses there were no invalid OHLC, time/epoch disagreements
or duplicates in the five fully classified diagnostics; ADM's successful second
follow-up established its two missing intervals. Raw runtime evidence and complete
missing-minute lists remain protected outside Git. Tradier has not supplied a
verified empty-minute meaning, so absent intervals cannot prove the daily high/low.
No quote fallback with unverified regular-session scope or historical daily-bar
substitution masks this gap. Partial coverage remains explicit, as commissioned.

### Synthetic sample — not sent

```text
Pre-close preview 2026-11-02
PROVISIONAL | 18/19 available
Data: 15:30:00–15:30:00 ET (minute buckets)
Oversold (K<20): 3 known
ADM K 3.00
IBM K 3.00
XOM K 3.01
Below 20 vs prior close: ADM,IBM,XOM
Back >=20 vs prior close: none known
Unavailable: CLX
Warnings: 0 | missing signals unknown
Crossings provisional; intraday path unobserved.
Informational. Review option chains independently.
```

This synthetic sample is 389 characters, within Pushover's 1,024-character limit.
Offline tests cover normal/early-close/holiday/DST selection, missing/stale/sparse
inputs, partial and zero coverage, quota stops, warnings, calculation and sorting,
restart/uncertain-send deduplication, expiry during acquisition/credentials/request
preparation, and the unchanged closing report running after an expired preview.

## Local report history — read-only browser

Install the `sentinel` console command using the Mac's existing Market Sentinel
Python environment. From this checkout, run this one installation command:

```sh
~/kiro/market-sentinel/.venv/bin/python -m pip install --no-deps . && ln -sfn ~/kiro/market-sentinel/.venv/bin/sentinel ~/.local/bin/sentinel
```

`~/.local/bin` is already on this Mac's PATH. The installed command uses the
existing virtual environment; it does not need the checkout, its working directory
or `PYTHONPATH` at runtime. No new runtime dependency is added. After source
updates, repeat the installation command. No scheduler installation is involved.

From any directory, run:

```sh
sentinel
```

It starts the loopback server and opens **http://127.0.0.1:8765/** in the default
browser. An occupied port fails clearly without opening a browser. If browser
opening fails, the server remains available at the printed URL.
The list shows newest scheduled slots
first, with opening and closing kept separate even when their completed data
session matches. Open a row for all retained symbol results, full-precision K/D,
crossings, individual warnings and source details. Refresh to reread the files;
Ctrl-C stops the viewer. `--port 8766` selects another local port. An existing
alternate report directory may be selected with `--reports-dir /path/to/reports`.
The viewer uses the standard library and does not require TA-Lib to read reports.
The original `python -m market_sentinel.report_history` entry remains available
without automatic browser opening.

The existing `automatic-reports` JSON files and `state.json` are the only data
sources. No directory, database, browser storage, report cache or retention policy
is created. Opening a page never acquires data, reads provider credentials,
sends a message, modifies a ledger, retries a delivery or starts another service.
No Wheelwright dependency or integration is introduced.

The report is the artifact, independent of Pushover's compact notification.
The page renders retained substantive data, not a reconstructed push message.
Evidence timestamps are source report metadata; an exact notification-generation
time is not independently recorded. The attempt marker is the worker's recorded
invocation clock, not an exact HTTP-start time. `accepted` means Pushover API
acceptance; `unknown` includes rejection or uncertain acceptance. Device receipt
is **not recorded**. A retained report can precede its ledger entry. Missing,
malformed, oversized (above 16 MiB per JSON file), or disagreeing records remain
visible as unavailable/inconsistent; the viewer never repairs them. Report and
ledger reads are separate snapshots and are not an atomic pair. The history covers
retained scheduled reports, not every failed acquisition or a separate delivered
crossing-alert archive. Historical crossings shown in source details are retained
sample observations, not proof that an alert was sent.

Access binds only to `127.0.0.1`. Host/origin checks, escaped text, no-store
responses and explicit GET routes restrict local serving; there is no general
directory browser, write operation, third-party asset or request log. This is for
a trusted single-user Mac: loopback is not per-user authentication. Do not expose
it through a proxy/tunnel or change it into a LAN/cloud service. The existing
scheduler and phone delivery work independently of the viewer being open.

### Reuse assessment — November 4, 2026

[Pushover's browser client](https://pushover.net/clients/desktop) can display
messages delivered to that browser. Its [Open Client API](https://pushover.net/api/client)
is also available to third-party device clients, but retrieves **pending messages
for a registered device**, not a durable archive of previously delivered messages.
It requires account login/session secrets, device registration and desktop
licensing, and expects clients to store messages and update receipt progress.
[Delivered messages are removed from Pushover's servers](https://pushover.net/privacy).
The existing application token/user-key transport is not an archive-reading API.

The sent message already contains the compact 19-symbol table, without truncation,
but omits D, precise K, per-symbol crossing flags and full warning records. A
Pushover-backed history would add credentials, synchronization and local message
storage while still lacking those retained report details. This slice therefore
uses **existing Market Sentinel artifacts** for content and the existing ledger
for known delivery outcomes. Pushover continues to own phone notification delivery;
no client synchronization, routing, acknowledgments or device management is added.

`report_history.read_history`, `report` and `ledger` read data without HTML,
provider access or application startup. HTML rendering and the local HTTP handler
are separate consumers. These are small internal Python functions, not a newly
published API. A future Wheelwright v2 web consumer could use an explicitly
designed read interface around this capability without Market Sentinel importing
or starting Wheelwright, and without either application requiring the other to
start. No remote endpoint, cross-application contract or v2 integration is part
of this slice.

Verification: 200 offline tests passed on Python 3.14.10, including 19 viewer
tests and all existing acquisition, scheduler and Pushover tests. Synthetic
Safari list/detail navigation, all 19 symbol rows, warning expansion and the
separate acceptance record were exercised. No live acquisition, credentials,
notification, scheduler change or production-history mutation was used.

Launcher follow-up: 204 offline tests passed both against source and the installed
package, including browser-after-bind, occupied-port failure, browser failure and
Ctrl-C cleanup. Installed `sentinel` was invoked from `/tmp` without `PYTHONPATH`;
default-browser opening, existing report-directory selection, clean exit and port
release were verified. Installation reused the existing Python 3.14 environment;
all ten pre-existing operational modules remain byte-identical. No new daemon,
LaunchAgent, notification or report/ledger mutation was introduced.

## Security and operational boundaries

- The repository is public. Keep secrets, personal operating data, SQLite files,
  logs and local configuration **outside the checkout**. `.gitignore` is a guard,
  not a substitute for checking staged contents.
- Prefer macOS Keychain for credentials. Never paste secrets into chat, issues,
  pull requests, source, command history, logs or fixtures.
- No trading, brokerage integration, equity selection, portfolio optimization,
  dashboard, cloud deployment or GitHub Actions scheduling is commissioned.
- Do not create accounts, purchase services, send a live notification or install
  a scheduler without the corresponding operator authorization.
- Preserve the distinction between provider API acceptance and independent phone
  receipt confirmation. Transport failures must remain visible.

## Provider references

Verified November 1, 2026 (Mountain Time):

- [Pushover API](https://pushover.net/api): HTTPS POST, application token and user
  key; accepted requests return HTTP 200 and JSON `status: 1`.
- [Pushover pricing](https://pushover.net/pricing): 30-day trial, $4.99 one-time
  individual iOS license, no recurring individual subscription. No purchase is
  required or performed by this repository bootstrap.
- [Python support status](https://devguide.python.org/versions/): use a maintained
  runtime. Provider terms and prices may change.

## Hourly Aristopaper trial

Enable this on the Market Sentinel Mac by creating an empty
`aristopaper-hourly` file in the automatic-report runtime directory
(`~/Library/Application Support/Market Sentinel/automatic-reports` by default).
Remove the file to return to the original 19-symbol pre-close preview. The
opening and closing reports keep their existing schedules. While enabled, new
opening and closing slots also use the 70-symbol watchlist and the compact daily
format below. Existing accepted reports and in-flight recovery retain their
original universe; enabling the trial never resends an accepted slot.

The trial scans the 70 symbols from Aristopaper's November 27 export 30 minutes
after the open and hourly until the final scan 30 minutes before the scheduled
close. The final scan uses the existing pre-close Pushover slot. Interim scans
send one grouped message only when provisional Stochastic %K falls below 20
from a verified reading of at least 20. Comparisons use the last valid scan
from that session, or the prior completed session before the first valid scan.
The retained snapshot includes all rows and crossings even when the push is
abbreviated to fit. A missing observation does not reset the comparison.

The watchlist is a pinned snapshot. BF.B remains unavailable under the current
Tradier symbol validator. Fixture tests cover the trial; measure actual
coverage and sweep duration on the Mac before relying on the hourly cadence.
The 70-symbol sweep can require up to 140 market-data requests per slot.


### Compact 70-symbol daily pushes — November 27, 2026

While the Aristopaper trial is enabled, new opening and closing reports cover all
70 configured symbols. Each push contains one symbol and one-decimal K per line,
sorted by full-precision K, with unavailable scores shown as `--` at the end.
A trailing `*` identifies a downward crossing below 20. The header distinguishes
the observation date from the completed data session. Counts show evaluated
coverage, known crossings, oversold (`K<20`), borderline (`20<=K<25`), overbought
(`K>80`), unavailable evaluations and warnings. Classification and crossings use
unrounded values; display rounding never changes them. Counts concern available
readings only; unavailable observations are unknown, never zero signals.

Prices, D, full warning/failure details and provider provenance remain in the
retained report. No scheduled disclaimers or full state labels are repeated in
this compact push. The complete message is checked against Pushover's 1,024
character limit before sending. Extreme finite scores use scientific notation.
Opening/closing timing, calendar early closes, partial recovery, send-intent
persistence and duplicate protection are unchanged. Interim hourly crossing-only
notifications and the final pre-close preview are unchanged.


## Bounded concurrent acquisition — December 2, 2026

Scheduled completed-session reports, hourly/pre-close scans and the historical
report CLI use up to **four concurrent symbol lookups**, from Python's standard
library. Only four jobs are submitted at once; completed jobs refill the window.
A slow first symbol does not prevent other symbols from advancing. Results are
reassembled in configured-universe order; formatting still sorts by full-precision
K. Calculations, warnings, session validation, partial-result visibility and
retained-success recovery are unchanged. Credential lookup occurs before the pool;
ledger/evidence writes and Pushover delivery remain on the calling thread under
the existing worker lock. This adds no service, dependencies or persistent cache.

Concurrency does not remove provider quotas. A shared process-local request gate
budgets **all actual Tradier GETs** (calendar, history and minute data), allowing
90 starts per rolling minute in production and 45 in sandbox: 25% headroom below the
[published per-token limits](https://docs.tradier.com/brokerage-api/overview/rate-limits)
of 120/60. It also honors lower server-advertised limits and waits for quota expiry
when response headers show no more than four requests remaining. Existing 15-second
HTTP timeouts and 1 MB response bounds remain. The gate is shared across the four
workers, not multiplied per worker. Other applications/processes using the same
Tradier token also consume its quota; this local gate cannot reserve global quota
for them. Provider quota/authentication rejection still stops the batch without
request retries.

Once such a stop is observed, no further symbols are submitted and waiting reads
abort before HTTP; intraday jobs check again between history and minute requests.
Already authorized/in-flight HTTP cannot be recalled, so up to four may finish;
verified results are retained. Unstarted symbols stay explicitly unattempted.
Preview deadlines are checked during rate waits and immediately before HTTP,
as well as by the existing final push guard. Existing after-close preview protection, accepted/uncertain-send deduplication
and one-update recovery behavior remain unchanged.

Offline benchmark: 70 synthetic symbols, 40 ms mock latency per provider request,
one versus four workers, with numerical/result-order equality checked after removing
acquisition timestamps. Daily scan: **3.418 s → 0.903 s (3.79×)**. Intraday scan
(two reads per symbol): **7.009 s → 1.867 s (3.75×)**. These mocked-I/O measurements
exclude real provider pacing and are not a production latency guarantee. With the
90/minute budget, a 70-read daily batch can finish within one window; a 140-read
intraday batch spans at least two windows (roughly a minute or more). Up to four
reads can be in flight; there is no artificial delay between requests while quota
is available. Network latency, failures, quota waits and computation add time. The earlier manual test also had extra 1.25-second request pacing, so it is
not a controlled production baseline.

Offline tests cover actual overlap, the four-job bound, ordered results despite
out-of-order completion, slow-first-symbol progress, auth/quota cancellation,
shared rolling request limits, lower server quota headers, cancellation after rate waits,
preview expiry, retained successes and serial/parallel evidence equivalence.

A bounded live acquisition-only check of the active 70-symbol universe on December
2 completed in **5.847 seconds**, making 69 provider reads and verifying 68/70
symbols through December 1. BF.B remained unavailable under the existing validator;
KVUE returned a provider failure. This check held the existing worker lock, sent
no notification and wrote no ledger entry. It is one observation, not a delivery
SLA or a controlled serial-versus-parallel production comparison.
