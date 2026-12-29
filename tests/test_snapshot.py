"""Scan snapshots (issue #38). All stock data is made up."""
import csv
import importlib
import json
import subprocess
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest
import yfinance as yf

import config
import snapshot
from test_dividend_failures import failing_fetch
from test_master import CHEAP

REPO = Path(__file__).resolve().parent.parent
ALL_PASS = dict.fromkeys(snapshot.MODELS, 1)
INFO = dict(CHEAP["info"], market="nz_market", currency="NZD", totalCash=7,
            beta=0.5, dividendYield=2.5)
FULL = dict(CHEAP, info=INFO)


@pytest.fixture
def scan(fake_market, monkeypatch, tmp_path):
    """Run evaluate_market() over made-up stocks and return the snapshot lines.

    scan({"A": data, ...}) scans A.NZ and so on, typing 10 and 4.4 as yields.
    """
    master = importlib.import_module("master")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(snapshot, "SNAPSHOT_DIR", tmp_path / "snapshots")

    def run(stocks, prepare=lambda added: None):
        added = {s: fake_market(f"{s}.NZ", **data) for s, data in stocks.items()}
        prepare(added)
        monkeypatch.setattr(master, "NZX_TICKERS", list(stocks))
        monkeypatch.setattr(yf, "Tickers", lambda _: SimpleNamespace(
            tickers={stock.ticker: stock for stock in added.values()}))
        answers = iter(["10", "4.4"])
        monkeypatch.setattr("builtins.input", lambda _: next(answers))
        master.evaluate_market()
        return latest(tmp_path)

    return run


def latest(tmp_path):
    path = max((tmp_path / "snapshots").iterdir(), key=lambda p: p.stat().st_mtime_ns)
    return read(path)


def read(path):
    def reject(constant):
        raise ValueError(f"{constant} is not JSON")

    return [json.loads(line, parse_constant=reject)
            for line in path.read_text(encoding="utf-8").splitlines()]


def test_stock_record_has_every_input_and_result(scan):
    _, stock = scan({"A": FULL})
    fetched = datetime.fromisoformat(stock.pop("fetched_at"))
    assert fetched.tzinfo is not None
    assert stock == {
        "type": "stock", "ticker": "A.NZ", "market": "nz_market", "found": True,
        "name": "Cheap Co", "price": 5, "currency": "NZD", "eps": 2, "pe": 10,
        "growth_estimate": 0.15, "growth_is_default": False,
        "dividend_yield": 2.5,
        "dividends": {f"{year}-06-01": 1.0 for year in range(2020, 2025)},
        "beta": 0.5, "free_cash_flow": 100, "market_cap": 1000, "cash": 7,
        "scores": ALL_PASS, "total_score": 6,
    }


def test_each_models_own_result_is_saved(scan):
    # Price 13 is above the Graham (12.32), dividend and Tom (11.4) buy prices,
    # but below the InvestingPH one (14).
    info = dict(INFO, currentPrice=13, beta=0)
    _, stock = scan({"A": dict(CHEAP, info=info)})
    assert stock["scores"] == {
        "discounted_cashflow": 1, "benjamin_graham": 0, "peter_lynch": 1,
        "dividend_discount": 0, "investing_ph": 1, "investing_w_tom": 0,
    }
    assert stock["total_score"] == 3


def test_scan_details(scan, monkeypatch):
    monkeypatch.setattr(config, "MARGIN_OF_SAFETY", 0.25)
    header, _ = scan({"A": CHEAP})
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO, check=True,
                          capture_output=True, text=True).stdout.strip()
    assert datetime.fromisoformat(header.pop("started_at")).tzinfo is not None
    assert header.pop("git_dirty") in (True, False)
    assert header == {
        "type": "scan", "schema_version": 1, "git_commit": head,
        "yfinance_version": yf.__version__, "margin_of_safety": 0.25,
        "treasury_10yr_percent": 10.0, "aaa_bond_yield_percent": 4.4,
    }


@pytest.mark.parametrize("status, dirty", [("", False), (" M master.py\n", True)])
def test_uncommitted_changes_are_flagged(scan, monkeypatch, status, dirty):
    monkeypatch.setattr(subprocess, "run",
                        lambda *a, **k: SimpleNamespace(stdout=status))
    header, _ = scan({"A": CHEAP})
    assert header["git_dirty"] is dirty


def test_scan_runs_without_git(scan, monkeypatch):
    def no_git(*args, **kwargs):
        raise FileNotFoundError("git")

    monkeypatch.setattr(subprocess, "run", no_git)
    header, _ = scan({"A": CHEAP})
    assert header["git_commit"] is None
    assert header["git_dirty"] is None


def test_missing_values_are_saved_as_missing(scan):
    _, stock = scan({"A": dict(info={"shortName": "Bare Co"})})
    for key in ("market", "price", "currency", "eps", "pe", "dividend_yield",
                "beta", "free_cash_flow", "market_cap", "cash"):
        assert stock[key] is None, key
    # Only the DCF screen runs without a price or EPS; Lynch runs and fails.
    assert stock["scores"] == dict(dict.fromkeys(snapshot.MODELS),
                                   discounted_cashflow=0, peter_lynch=0)
    assert stock["total_score"] == 0


def test_default_growth_is_marked(scan):
    _, stock = scan({"A": dict(CHEAP, growth=None)})
    assert stock["growth_estimate"] == 0.08
    assert stock["growth_is_default"] is True


def test_an_estimate_of_8_percent_is_not_marked(scan):
    _, stock = scan({"A": dict(CHEAP, growth=0.08)})
    assert stock["growth_is_default"] is False


def test_unusable_numbers_stay_valid_json(scan):
    info = dict(INFO, trailingPE="Infinity", beta=float("nan"),
                totalCash=float("inf"), dividendYield=float("-inf"))
    _, stock = scan({"A": dict(CHEAP, info=info, growth=float("nan"))})
    assert stock["pe"] == "Infinity"
    assert stock["beta"] is None
    assert stock["cash"] == "Infinity"
    assert stock["dividend_yield"] == "-Infinity"
    assert stock["growth_estimate"] is None
    assert stock["growth_is_default"] is False


def test_pandas_and_numpy_values_are_saved(scan):
    dividends = pd.Series([1.5], index=pd.to_datetime(["2024-06-01"]))
    info = dict(INFO, marketCap=pd.Series([1000]).iloc[0])
    _, stock = scan({"A": dict(CHEAP, info=info)},
                    lambda added: setattr(added["A"], "dividends", dividends))
    assert stock["dividends"] == {"2024-06-01 00:00:00": 1.5}
    assert stock["market_cap"] == 1000


def test_saves_what_the_models_scored_not_the_callers_copy(scan, fake_market,
                                                           monkeypatch):
    """The DCF, Lynch and dividend models fetch for themselves."""
    later = dict(INFO, marketCap=2000, totalCash=9, beta=0.25, dividendYield=4.0)
    newer = fake_market("NEW", info=later, free_cash_flow=250,
                        dividends={"2024-01-01": 3.0})

    def prepare(added):
        # The models' yf.Ticker() now returns different data from the batch.
        monkeypatch.setattr(yf, "Ticker", lambda symbol: added["A"]
                            if symbol == "validity" else newer)
        master = importlib.import_module("master")
        monkeypatch.setattr(master, "is_valid_ticker", lambda symbol: True)

    _, stock = scan({"A": FULL}, prepare)
    assert stock["free_cash_flow"] == 250
    assert stock["market_cap"] == 2000
    assert stock["cash"] == 9
    assert stock["beta"] == 0.25
    assert stock["dividend_yield"] == 4.0
    assert stock["dividends"] == {"2024-01-01": 3.0}


def test_failed_dividend_fetch_is_not_tried_again(scan, fake_market, monkeypatch):
    broken = fake_market("BROKEN", **FULL)
    failing_fetch(broken, TypeError("down"))

    def prepare(added):
        monkeypatch.setattr(yf, "Ticker", lambda symbol: broken)
        master = importlib.import_module("master")
        monkeypatch.setattr(master, "is_valid_ticker", lambda symbol: True)
        # Reading the batch copy's dividends would be the second fetch.
        failing_fetch(added["A"], pytest.fail.Exception("fetched again"))

    # The batch copy has dividends, but the model never saw them.
    _, stock = scan({"A": FULL}, prepare)
    assert stock["dividends"] is None
    assert stock["beta"] == 0.5


def test_inputs_are_saved_when_no_model_read_them(scan):
    # No price: no dividend model. No EPS: Lynch stops before reading the yield.
    info = {k: v for k, v in INFO.items()
            if k not in ("currentPrice", "trailingEps")}
    _, stock = scan({"A": dict(CHEAP, info=info)})
    assert stock["dividend_yield"] == 2.5
    assert stock["beta"] == 0.5
    assert len(stock["dividends"]) == 5


def test_dividend_failure_outside_the_model_does_not_stop_the_scan(scan):
    info = {k: v for k, v in INFO.items() if k != "currentPrice"}
    _, stock = scan({"A": dict(CHEAP, info=info)},
                    lambda added: failing_fetch(added["A"], TypeError("down")))
    assert stock["dividends"] is None


def test_unknown_ticker_gets_a_record(scan):
    _, gone, after = scan({"GONE": dict(listed=False), "A": CHEAP})
    assert gone["ticker"] == "GONE.NZ"
    assert gone["found"] is False
    assert gone["total_score"] is None
    assert gone["scores"] == dict.fromkeys(snapshot.MODELS)
    assert after["ticker"] == "A.NZ"


def test_one_stocks_values_do_not_leak_into_the_next(scan):
    _, first, second = scan({"A": FULL, "B": dict(info={"shortName": "Bare"})})
    assert first["market_cap"] == 1000
    assert second["market_cap"] is None
    assert second["dividends"] == {}


def test_stopped_scan_keeps_finished_records(scan, tmp_path):
    def interrupt(added):
        def stop(**kwargs):
            raise KeyboardInterrupt

        added["B"].get_growth_estimates = stop

    with pytest.raises(KeyboardInterrupt):
        scan({"A": CHEAP, "B": CHEAP}, interrupt)
    assert [line.get("ticker") for line in latest(tmp_path)] == [None, "A.NZ"]


def test_snapshots_are_never_overwritten(scan, monkeypatch, tmp_path):
    frozen = datetime(2030, 1, 2, 3, 4, 5).astimezone()
    monkeypatch.setattr(snapshot, "_now", lambda: frozen)
    scan({"A": CHEAP})
    first = tmp_path / "snapshots" / "scan_2030-01-02_030405.jsonl"
    before = first.read_bytes()
    scan({"B": CHEAP})
    scan({"C": CHEAP})
    assert first.read_bytes() == before
    names = sorted(p.name for p in first.parent.iterdir())
    assert names == ["scan_2030-01-02_030405.jsonl",
                     "scan_2030-01-02_030405_2.jsonl",
                     "scan_2030-01-02_030405_3.jsonl"]
    assert read(first.parent / names[2])[1]["ticker"] == "C.NZ"


def test_csv_is_unchanged(scan, tmp_path):
    scan({"A": CHEAP, "GONE": dict(listed=False)})
    path, = tmp_path.glob("nz_stocks_*.csv")
    with open(path, newline="") as file:
        assert list(csv.reader(file)) == [
            ["Ticker", "Name", "Value Score"],
            ["A.NZ", "Cheap Co", "6"],
            ["GONE.NZ", "Not Found", "0"],
        ]


def test_single_stock_run_saves_nothing(fake_market, monkeypatch, tmp_path):
    master = importlib.import_module("master")
    monkeypatch.setattr(snapshot, "SNAPSHOT_DIR", tmp_path / "snapshots")
    stock = fake_market("X.NZ", **CHEAP)
    master.run_analysis_one_stock(stock, 0.10, 4.4)
    assert not (tmp_path / "snapshots").exists()


def test_snapshot_folder_is_gitignored():
    assert snapshot.SNAPSHOT_DIR == REPO / "snapshots"
    subprocess.run(["git", "check-ignore", "-q", "snapshots/scan_x.jsonl"],
                   cwd=REPO, check=True)
