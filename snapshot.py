"""Save what each scan saw and how each model scored it.

A snapshot is a JSON Lines file: one "scan" line, then one "stock" line per
stock, written as soon as that stock is finished. The data is Yahoo's, so the
folder is gitignored.

Models call record() with the values they read, so that the snapshot holds what
was scored rather than what a second fetch returns.
"""
import json
import math
import numbers
import subprocess
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

import yfinance as yf

import config

SCHEMA_VERSION = 1
REPO_DIR = Path(__file__).resolve().parent
SNAPSHOT_DIR = REPO_DIR / "snapshots"

MODELS = ("discounted_cashflow", "benjamin_graham", "peter_lynch",
          "dividend_discount", "investing_ph", "investing_w_tom")

# The dict that record() fills, or None when nothing is being captured.
_captured = None


def record(**values):
    """Note values a model read. Does nothing outside capture()."""
    if _captured is not None:
        _captured.update(values)


@contextmanager
def capture():
    """Collect everything passed to record() inside the block."""
    global _captured
    _captured = {}
    try:
        yield _captured
    finally:
        _captured = None


def new_record(ticker):
    """A stock record with every value still missing."""
    return {
        "type": "stock",
        "ticker": ticker,
        "market": None,
        "fetched_at": _now().isoformat(),
        "found": False,
        "name": None,
        "price": None,
        "currency": None,
        "eps": None,
        "pe": None,
        "growth_estimate": None,
        "growth_is_default": None,
        "dividend_yield": None,
        "dividends": None,
        "beta": None,
        "free_cash_flow": None,
        "market_cap": None,
        "cash": None,
        "scores": dict.fromkeys(MODELS),
        "total_score": None,
    }


def model_inputs(stock, captured):
    """The inputs the models read for themselves.

    A value no model read, because it did not run or stopped early, comes from
    the caller's stock object.
    """
    values = {
        "dividend_yield": stock.info.get("dividendYield"),
        "beta": stock.info.get("beta"),
        "market_cap": stock.info.get("marketCap"),
        "cash": stock.info.get("totalCash"),
    }
    # A failed fetch is recorded as None, and must not be tried again here.
    if "dividends" not in captured:
        try:
            values["dividends"] = stock.dividends
        except Exception as e:
            print(f"Dividend fetch failed for {stock.ticker}: {e}")
    values.update(captured)
    return values


def start_scan(treasury_10yr_percent, aaa_bond_yield_percent):
    """Create a new snapshot file for this scan and return its path."""
    started = _now()
    header = {
        "type": "scan",
        "schema_version": SCHEMA_VERSION,
        "started_at": started.isoformat(),
        "git_commit": _git("rev-parse", "HEAD"),
        "git_dirty": _git_dirty(),
        "yfinance_version": yf.__version__,
        "margin_of_safety": config.MARGIN_OF_SAFETY,
        "treasury_10yr_percent": treasury_10yr_percent,
        "aaa_bond_yield_percent": aaa_bond_yield_percent,
    }
    SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)
    stem = f"scan_{started:%Y-%m-%d_%H%M%S}"
    path = SNAPSHOT_DIR / f"{stem}.jsonl"
    number = 1
    while True:
        try:
            # "x" fails on an existing file, so nothing is ever overwritten.
            _write(path, header, "x")
            return path
        except FileExistsError:
            number += 1
            path = SNAPSHOT_DIR / f"{stem}_{number}.jsonl"


def add_stock(path, stock_record):
    """Append one finished stock to the snapshot."""
    _write(path, stock_record, "a")


def _write(path, data, mode):
    line = json.dumps(_clean(data), allow_nan=False)
    with open(path, mode, encoding="utf-8") as file:
        file.write(line + "\n")


def _clean(value):
    """Turn a yfinance value into something JSON can hold."""
    if value is None or isinstance(value, (bool, str)):
        return value
    if isinstance(value, numbers.Integral):
        return int(value)
    if isinstance(value, numbers.Real):
        if math.isnan(value):
            return None
        if math.isinf(value):
            return "Infinity" if value > 0 else "-Infinity"
        return float(value)
    # Dicts, and the pandas Series that holds the dividend history.
    if hasattr(value, "items"):
        return {str(key): _clean(item) for key, item in value.items()}
    return str(value)


def _now():
    return datetime.now().astimezone()


def _git(*args):
    """Output of a git command on this repo, or None if it can't be run."""
    try:
        done = subprocess.run(["git", *args], cwd=REPO_DIR, capture_output=True,
                              text=True, check=True)
    except (OSError, subprocess.CalledProcessError):
        return None
    return done.stdout.strip()


def _git_dirty():
    """True if tracked files differ from the commit, None if unknown."""
    status = _git("status", "--porcelain", "--untracked-files=no")
    return None if status is None else bool(status)
