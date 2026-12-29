# PR #42: save a snapshot of every scan

Issue: #38. Plan: `plan/issue-38-scan-snapshots.md`.

## 1. Criticality
Criticality: high

- Technical risk: high. This stores the project's real data for the first time, in a format that later work will read, and part of it cannot be fetched again (analyst growth estimates in particular). If a value were saved wrongly or left out, nobody would notice until the snapshots were used, perhaps months later. Reverting the PR would stop new files but would not repair or recover the ones already written. The other risks are small: scores and the CSV are unchanged, and nothing leaves the machine.
- Design decisions: med. Scans gain a lasting record (§3.1), which is new, but the way stocks are fetched, scored and listed stays the same.
- Considered higher: critical, no. It doesn't apply to a solo project, and no critical criterion is met: no existing data is changed and no data is exposed.
- Criteria resting only on testing-table rows: none

## 2. What was built

### 2.1 A record of each scan

A scan used to leave behind only a ticker, a name and a total score. That can't answer "were those picks any good?" or "what would the corrected model have said?", because the numbers behind the score were gone.

Each full scan now also writes one file in `snapshots/`, named after the date and time it started. Its first line describes the scan: the code version, the `yfinance` version, the margin of safety and the two bond yields you typed. Each following line is one stock: what Yahoo said about it, what each of the six models decided, and the total. The README's "Snapshots" section describes the format. The code is in the new `snapshot.py`.

### 2.2 Surviving a stopped scan, and a second scan

A full scan is long and can be interrupted or crash. Each stock's line is written as soon as that stock is finished, so everything done so far is kept. The stock being processed at that moment gets no line.

The CSV is overwritten by a second scan on the same day. Snapshots are not: a file is only ever created new, and if the name is taken a number is added.

### 2.3 Saving what was scored

Three models (discounted cash flow, Peter Lynch and dividend discount) fetch their own data from Yahoo, separately from the main script. Fetching once more for the snapshot could return different numbers from the ones scored. So each of these models hands over the values it read, through a small `snapshot.record(...)` call that does nothing outside an analysis. If a model stopped before reading a value, the snapshot takes it from the main script's copy of the stock, since no model scored it.

### 2.4 Compared with the plan

Built as planned, with one addition. The code that reads the growth estimate used to catch every error, including Ctrl-C. Pressing Ctrl-C at that moment did not stop the scan; it scored the stock with the 8% default, which the snapshot would then have recorded as a genuine fallback. In `master.py` it now catches ordinary errors only, so Ctrl-C stops the scan.

## 3. Design decisions

### 3.1 A scan leaves a permanent, private record

- **Component:** the full scan, the main thing the project does. The snapshot is an extra output next to the CSV.
- **Before and after:** before, you got a CSV. Now you get the same CSV plus a snapshot, and one more printed line saying where it is.
- **What it asks of you:** you have to back the files up yourself. The issue chose to keep them out of Git, because the repo is public and the data is Yahoo's. The only copy is on your machine.

### 3.2 "Not run" and "not found" are different from 0

- **Component:** the saved results, not the scoring.
- **Before and after:** the CSV shows 0 both for a stock that failed every model and for a ticker Yahoo doesn't know. The snapshot separates them: a model that was not run has no result, and an unknown ticker is marked as not found with no total. A 0 can still mean that a model ran without usable data, for example Peter Lynch with no earnings.
- **Who chose:** the planner, as assumptions. The alternative was to copy the CSV's zeros, which would have counted unscored stocks as rejected ones.

### 3.3 Only full scans are saved

The single-stock sample run saves nothing. The planner assumed this because that run is for development and has never saved results. If you use it for real decisions, those won't be recorded.

### 3.4 Smaller choices by the planner

- Inputs are saved as Yahoo gave them, before a model replaces a missing beta with 1 or a missing yield with 0. Re-scoring must apply the same replacements.
- "Market" is Yahoo's own label, such as `nz_market`, and is missing if Yahoo gives none.
- Bond yields are saved as typed, in percent.
- NaN ("not a number") is saved as missing, and infinity as the text "Infinity", because the file format can hold neither.

## 4. Technical notes

### 4.1 Format

One JSON object per line, so that adding a stock never means rewriting the file. Field names are the project's own rather than Yahoo's, so #7 can replace the fetching without changing the format. A `schema_version` allows for later changes.

### 4.2 A missing growth estimate can sit next to a pass

For some real stocks (FCG and USF, for example) Yahoo returns NaN as the growth estimate. The Graham and InvestingPH models wrongly pass such stocks. That bug is older than this PR and is in `docs/TODO.md`. The snapshot shows no growth estimate, no default used, and two passes. The passes are what the scan really produced, but they shouldn't be trusted, and re-scoring from the file will give a different answer.

### 4.3 The "uncommitted changes" flag

The commit alone can mislead if the code was edited before a scan, so `git_dirty` records whether it was. The README's usual way to start a full scan is to edit `master.py`, which sets the flag every time and makes it say little. The README now also gives a command that starts a scan without editing anything.

### 4.4 Remaining gaps in what is kept

- Known crashes (free cash flow of exactly 0, or a failed fetch of a stock's details) still stop a scan. The stock in progress and all later ones are not saved.
- A ticker is treated as unknown when its price history for the day comes back empty. If that happened for some other reason, the stock would be marked not found and its inputs would not be saved that day.

Both are in `docs/TODO.md`.

### 4.5 Overlap with other open PRs

#33, #36 and #37 change some of the same files. The edits to the models here are only an import and one or two lines each, so conflicts should be small. After resolving one, check that the `snapshot.record(...)` calls are still there; the tests fail if one is lost.

### 4.6 Harmless leftover

`dividend_discount.py` reads beta twice in a row from the same already-fetched data. It is untidy but has no effect.

## 5. Before you merge

The offline suite passes (157 tests) and covers every criterion except the README text, which was checked by reading. The Verify stage was skipped. While writing this summary I ran all nine rows in §7 once from this cloud session, and they gave the expected output. That includes row 9, a live scan of FCG and SPK. It is not an independent check, so the rows stay marked `pending`.

No full scan of all the NZX tickers has been run on this branch. The thing most worth your time is whether the saved fields are enough for what you want to do later, because anything left out now can't be added to old snapshots.

## 6. Docs updated

- `README.md`: corrected when the growth default is marked; added how raw values and infinity are saved, and how to scan without editing `master.py`.
- `docs/TODO.md`: added what the known crashes and the NaN bug mean for snapshots, and the "not found" gap from §4.4.
- `docs/manual-tests/scan-snapshots.md`: new, with the table below and its setup script.

## 7. Manual testing for this branch

First create the made-up scan script, as described at the top of `docs/manual-tests/scan-snapshots.md`. Run each command from the repo root in Git Bash, macOS or Linux, with the environment active.

| Functionality | How to simulate/test | Expected output | Mode | Verified |
|---|---|---|---|---|
| 1. A scan saves one record per stock, with every input and each model's result | `printf '4.78\n5.9\n' \| python /tmp/lode-snapshot/fake_scan.py normal && sed -n 2p /tmp/lode-snapshot/out/snapshots/*.jsonl` | Exits 0. The output includes `Saving snapshot to` and a path ending `scan_<today>_<time>.jsonl`. The last line is JSON with `"ticker": "FULL.NZ"`, `"market": "nz_market"`, a `fetched_at` time, `"found": true`, `"price": 5`, `"currency": "NZD"`, `"eps": 2`, `"pe": 10`, `"growth_estimate": 0.15`, `"growth_is_default": false`, `"dividend_yield": 2.5`, `dividends` with 20 dates, `"beta": 0.5`, `"free_cash_flow": 100`, `"market_cap": 1000`, `"cash": 7`, a `scores` object with six models each scoring 0 or 1, and `total_score` equal to their sum | cli | pending |
| 2. The first line holds the scan's details | `printf '4.78\n5.9\n' \| python /tmp/lode-snapshot/fake_scan.py normal > /dev/null && head -1 /tmp/lode-snapshot/out/snapshots/*.jsonl; git rev-parse HEAD; python -c "import yfinance, config; print(yfinance.__version__, config.MARGIN_OF_SAFETY)"` | Exits 0. The JSON line has `"type": "scan"`, `"treasury_10yr_percent": 4.78` and `"aaa_bond_yield_percent": 5.9`. Its `git_commit`, `yfinance_version` and `margin_of_safety` match the two lines printed after it. `git_dirty` is `false` if `git status --porcelain --untracked-files=no` prints nothing, otherwise `true` | cli | pending |
| 3. Missing values, a defaulted growth estimate and an unknown ticker are marked | `printf '4.78\n5.9\n' \| python /tmp/lode-snapshot/fake_scan.py normal > /dev/null && sed -n 3,5p /tmp/lode-snapshot/out/snapshots/*.jsonl` | Exits 0 and prints three JSON lines. `NOEST.NZ` has `"growth_estimate": 0.08` and `"growth_is_default": true`. `BARE.NZ` has `null` for `price`, `eps`, `pe`, `beta`, `market_cap` and `cash`, scores of `0` for `discounted_cashflow` and `peter_lynch`, `null` for the other four, and `"total_score": 0`. `GONE.NZ` has `"found": false`, and `null` for every input, score and the total | cli | pending |
| 4. A second scan on the same day gets its own file | `printf '4.78\n5.9\n' \| python /tmp/lode-snapshot/fake_scan.py normal > /dev/null; cksum /tmp/lode-snapshot/out/snapshots/*; printf '4.78\n5.9\n' \| python /tmp/lode-snapshot/fake_scan.py again > /dev/null; cksum /tmp/lode-snapshot/out/snapshots/*` | Exits 0 and prints one file, then two. The first file has the same checksum and size both times. If both scans start in the same second, the second name ends in `_2.jsonl` | cli | pending |
| 5. A scan stopped partway keeps the finished stocks | `printf '4.78\n5.9\n' \| python /tmp/lode-snapshot/fake_scan.py stop \| tail -1; cut -c1-45 /tmp/lode-snapshot/out/snapshots/*.jsonl` | Prints `STOPPED`, then exactly three lines: one starting `{"type": "scan"`, then the ones for `FULL.NZ` and `NOEST.NZ`. There is no `BARE.NZ` line (the scan was interrupted during that stock) | cli | pending |
| 6. The CSV keeps its three columns, and shows 0 for an unknown ticker | `printf '4.78\n5.9\n' \| python /tmp/lode-snapshot/fake_scan.py normal > /dev/null && cat /tmp/lode-snapshot/out/nz_stocks_*.csv` | Exits 0 and prints the header `Ticker,Name,Value Score`, then rows for `FULL.NZ`, `NOEST.NZ`, `BARE.NZ` and `GONE.NZ`. The last two are `BARE.NZ,Bare Co,0` and `GONE.NZ,Not Found,0` | cli | pending |
| 7. Real snapshots go in the project folder, and Git ignores them | `python -c "import snapshot; print(snapshot.SNAPSHOT_DIR)"; git check-ignore -v snapshots/scan_x.jsonl` | Exits 0. Prints the repo's own path ending in `snapshots`, then a line naming `.gitignore` and the rule `snapshots/` | cli | pending |
| 8. Analysing a single stock saves no snapshot | `python /tmp/lode-snapshot/fake_scan.py single; ls /tmp/lode-snapshot/out` | Prints one line starting `Value Score for FULL.NZ:`, and nothing is listed after it | cli | pending |
| 9. A short scan on live data saves real values (needs Yahoo Finance) | `(P="$PWD"; mkdir -p /tmp/lode-snapshot/live && cd /tmp/lode-snapshot/live && printf '4.78\n5.9\n' \| PYTHONPATH="$P" python -c "import master, snapshot, pathlib; snapshot.SNAPSHOT_DIR = pathlib.Path('snapshots').resolve(); master.NZX_TICKERS = ['FCG', 'SPK']; master.evaluate_market()" && tail -n 2 "$(ls -t snapshots/*.jsonl \| head -1)")` | Exits 0. The last two lines are JSON for `FCG.NZ` and `SPK.NZ` with `"found": true`, `"market": "nz_market"`, `"currency": "NZD"`, a price, and dated `dividends`. `growth_estimate` can be `null` for FCG. A connection or rate limit error, or `"found": false`, means the row **could not be checked** | cli | pending |

### Verification run

- Skipped (--skip-verify (cloud session; the laptop can still run Verify))

## 8. Ready to merge? / Suggested further changes?

Ready to merge, once you are happy with the list of saved fields. No changes are needed first.

Worth doing soon, separately: fix the NaN growth bug (§4.2), so that new snapshots don't record passes that can't be trusted.

## Cloud handoff
Issue: #38
PR: #42
Branch: feat/issue-38-scan-snapshots
Base: dev
Plan: plan/issue-38-scan-snapshots.md
Reviewed: 3f59769dfefae272b6891afbdd2d825d7e032e6d
Needs Verify: none
