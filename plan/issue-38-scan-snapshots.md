# Plan: save a snapshot of raw inputs and model results for every scan

## Source

Issue #38. No scope document. Related: #7 will later replace how data is fetched.

## Acceptance criteria

- [ ] Each scan writes a dated snapshot with one record per stock: ticker, market, time fetched, price and currency, and every raw input the models use (EPS, P/E, growth estimate, dividend yield and history, beta, free cash flow, market cap, cash).
- [ ] Each model's individual result is saved, plus the total score.
- [ ] Missing values are saved as missing. A growth estimate that fell back to the 8% default is marked as such.
- [ ] Scan-level details: git commit, yfinance version, margin of safety and the bond yields entered.
- [ ] Snapshots are never overwritten: a second scan on the same day gets its own file.
- [ ] A scan that stops partway keeps the records it finished.
- [ ] Saved values are the ones the models scored, not a second fetch that may differ.
- [ ] Snapshots stay local and gitignored (this repo is public and the data is Yahoo's). The README says where they are and that they need backing up.
- [ ] The existing CSV is unchanged. Tests are offline.

## Approach

- New `snapshot.py`: builds, cleans and writes records. Models do not depend on
  the file format, and the field names are our own rather than Yahoo's, so #7
  can change the fetching without changing the format.
- One JSON Lines file per scan in `snapshots/`: a scan line, then one stock line
  appended as each stock finishes, so a stopped scan keeps what it did. The file
  is created exclusively, with a numbered suffix if the name is taken.
- Three models fetch their own data (`discounted_cashflow`,
  `dividend_discount`, `peter_lynch`). Each gets a one-line
  `snapshot.record(...)` where it reads a value, so the saved value is the scored
  one. Signatures do not change, which keeps conflicts with open PRs small.
- Values no model read (the model did not run or returned early) come from the
  stock object `master.py` already holds. A dividend history the model tried and
  failed to fetch stays missing and is not fetched again.
- `master.py` keeps each model's result and sums them for the total.

## Assumptions

- ASSUMED: "a scan" means `evaluate_market()`; the single-stock sample run saves nothing (because it saves no results today and is used while developing).
- ASSUMED: "market" is Yahoo's `market` field, for example `nz_market` (because it is the source's own answer, and is missing if Yahoo gives none).
- ASSUMED: a model that was not run is saved as missing, not 0 (because it gave no result).
- ASSUMED: a ticker Yahoo does not know gets a record with `found: false` and a missing total, although the CSV shows 0 (because it was never scored).
- ASSUMED: inputs are saved as Yahoo gave them, before the models substitute a beta of 1 or a yield of 0 (because the issue asks for raw inputs and missing values).
- ASSUMED: NaN is saved as missing, and infinity as the string "Infinity" (because JSON has neither, and yfinance already reports infinity that way).
- ASSUMED: bond yields are saved in percentage form, as typed (because the issue says "entered").
- ASSUMED: a `git_dirty` flag is saved next to the commit (because running a full scan means editing `master.py`, so the commit alone can mislead).
- ASSUMED: `snapshots/` sits next to the code, not in the current directory (because the gitignore rule must cover it wherever the script is run from).
