# Scan snapshots

Set up the environment as described in
[Local verification setup](../TESTING_AND_EVALUATION.md#local-verification-setup).
Use Git Bash, macOS or Linux, and run each command from the repo root with the
environment active. Only row 9 needs Yahoo Finance.

Rows 1 to 6 and 8 use the script below, which runs the real scan over four
made-up stocks and writes everything to `/tmp/lode-snapshot`, so your own
snapshots are not touched. Create it once by pasting this into the shell:

```bash
mkdir -p /tmp/lode-snapshot && cat > /tmp/lode-snapshot/fake_scan.py <<'EOF'
import os
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace as N

sys.path.insert(0, os.getcwd())
import master
import snapshot

INFO = {"shortName": "Test Co", "currentPrice": 5, "trailingEps": 2, "trailingPE": 10,
        "marketCap": 1000, "totalCash": 7, "beta": 0.5, "dividendYield": 2.5,
        "market": "nz_market", "currency": "NZD"}
mode = sys.argv[1]


def growth(symbol):
    def get(**kwargs):
        if mode == "stop" and symbol == "BARE.NZ":
            raise KeyboardInterrupt
        return {} if symbol == "NOEST.NZ" else {"stockTrend": {"+1y": 0.15}}
    return get


def stock(symbol):
    return N(ticker=symbol, info={"shortName": "Bare Co"} if symbol == "BARE.NZ" else INFO,
             dividends={f"{year}-06-01": 1.0 for year in range(2015, 2035)},
             history=lambda period: N(empty=symbol == "GONE.NZ"),
             get_cashflow=lambda **k: {"2024": {"Free Cash Flow": 100}},
             get_growth_estimates=growth(symbol))


master.yf = N(Ticker=stock, Tickers=lambda names: N(tickers={s: stock(s) for s in names.split()}))
for module in (master.dc, master.pl, master.dd):
    module.yf = master.yf
master.NZX_TICKERS = ["FULL", "NOEST", "BARE", "GONE"]

out = Path("/tmp/lode-snapshot/out")
if mode != "again":
    shutil.rmtree(out, ignore_errors=True)
out.mkdir(exist_ok=True)
snapshot.SNAPSHOT_DIR = out / "snapshots"
os.chdir(out)
try:
    if mode == "single":
        master.run_analysis_one_stock(stock("FULL.NZ"), 0.0478, 5.9)
    else:
        master.evaluate_market()
except KeyboardInterrupt:
    print("STOPPED")
EOF
```

| Functionality | How to simulate/test | Expected output | Mode |
|---|---|---|---|
| 1. A scan saves one record per stock, with every input and each model's result | `printf '4.78\n5.9\n' \| python /tmp/lode-snapshot/fake_scan.py normal && sed -n 2p /tmp/lode-snapshot/out/snapshots/*.jsonl` | Exits 0. The output includes `Saving snapshot to` and a path ending `scan_<today>_<time>.jsonl`. The last line is JSON with `"ticker": "FULL.NZ"`, `"market": "nz_market"`, a `fetched_at` time, `"found": true`, `"price": 5`, `"currency": "NZD"`, `"eps": 2`, `"pe": 10`, `"growth_estimate": 0.15`, `"growth_is_default": false`, `"dividend_yield": 2.5`, `dividends` with 20 dates, `"beta": 0.5`, `"free_cash_flow": 100`, `"market_cap": 1000`, `"cash": 7`, a `scores` object with six models each scoring 0 or 1, and `total_score` equal to their sum | cli |
| 2. The first line holds the scan's details | `printf '4.78\n5.9\n' \| python /tmp/lode-snapshot/fake_scan.py normal > /dev/null && head -1 /tmp/lode-snapshot/out/snapshots/*.jsonl; git rev-parse HEAD; python -c "import yfinance, config; print(yfinance.__version__, config.MARGIN_OF_SAFETY)"` | Exits 0. The JSON line has `"type": "scan"`, `"treasury_10yr_percent": 4.78` and `"aaa_bond_yield_percent": 5.9`. Its `git_commit`, `yfinance_version` and `margin_of_safety` match the two lines printed after it. `git_dirty` is `false` if `git status --porcelain --untracked-files=no` prints nothing, otherwise `true` | cli |
| 3. Missing values, a defaulted growth estimate and an unknown ticker are marked | `printf '4.78\n5.9\n' \| python /tmp/lode-snapshot/fake_scan.py normal > /dev/null && sed -n 3,5p /tmp/lode-snapshot/out/snapshots/*.jsonl` | Exits 0 and prints three JSON lines. `NOEST.NZ` has `"growth_estimate": 0.08` and `"growth_is_default": true`. `BARE.NZ` has `null` for `price`, `eps`, `pe`, `beta`, `market_cap` and `cash`, scores of `0` for `discounted_cashflow` and `peter_lynch`, `null` for the other four, and `"total_score": 0`. `GONE.NZ` has `"found": false`, and `null` for every input, score and the total | cli |
| 4. A second scan on the same day gets its own file | `printf '4.78\n5.9\n' \| python /tmp/lode-snapshot/fake_scan.py normal > /dev/null; cksum /tmp/lode-snapshot/out/snapshots/*; printf '4.78\n5.9\n' \| python /tmp/lode-snapshot/fake_scan.py again > /dev/null; cksum /tmp/lode-snapshot/out/snapshots/*` | Exits 0 and prints one file, then two. The first file has the same checksum and size both times. If both scans start in the same second, the second name ends in `_2.jsonl` | cli |
| 5. A scan stopped partway keeps the finished stocks | `printf '4.78\n5.9\n' \| python /tmp/lode-snapshot/fake_scan.py stop \| tail -1; cut -c1-45 /tmp/lode-snapshot/out/snapshots/*.jsonl` | Prints `STOPPED`, then exactly three lines: one starting `{"type": "scan"`, then the ones for `FULL.NZ` and `NOEST.NZ`. There is no `BARE.NZ` line (the scan was interrupted during that stock) | cli |
| 6. The CSV keeps its three columns, and shows 0 for an unknown ticker | `printf '4.78\n5.9\n' \| python /tmp/lode-snapshot/fake_scan.py normal > /dev/null && cat /tmp/lode-snapshot/out/nz_stocks_*.csv` | Exits 0 and prints the header `Ticker,Name,Value Score`, then rows for `FULL.NZ`, `NOEST.NZ`, `BARE.NZ` and `GONE.NZ`. The last two are `BARE.NZ,Bare Co,0` and `GONE.NZ,Not Found,0` | cli |
| 7. Real snapshots go in the project folder, and Git ignores them | `python -c "import snapshot; print(snapshot.SNAPSHOT_DIR)"; git check-ignore -v snapshots/scan_x.jsonl` | Exits 0. Prints the repo's own path ending in `snapshots`, then a line naming `.gitignore` and the rule `snapshots/` | cli |
| 8. Analysing a single stock saves no snapshot | `python /tmp/lode-snapshot/fake_scan.py single; ls /tmp/lode-snapshot/out` | Prints one line starting `Value Score for FULL.NZ:`, and nothing is listed after it | cli |
| 9. A short scan on live data saves real values (needs Yahoo Finance) | `(P="$PWD"; mkdir -p /tmp/lode-snapshot/live && cd /tmp/lode-snapshot/live && printf '4.78\n5.9\n' \| PYTHONPATH="$P" python -c "import master, snapshot, pathlib; snapshot.SNAPSHOT_DIR = pathlib.Path('snapshots').resolve(); master.NZX_TICKERS = ['FCG', 'SPK']; master.evaluate_market()" && tail -n 2 "$(ls -t snapshots/*.jsonl \| head -1)")` | Exits 0. The last two lines are JSON for `FCG.NZ` and `SPK.NZ` with `"found": true`, `"market": "nz_market"`, `"currency": "NZD"`, a price, and dated `dividends`. `growth_estimate` can be `null` for FCG. A connection or rate limit error, or `"found": false`, means the row **could not be checked** | cli |
