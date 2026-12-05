#!/usr/bin/env python3
"""Backward-compatible entry point.

The implementation lives in ``src/bapok_price_tracker``; this shim keeps
``python3 tracker.py prices.csv`` working from a fresh checkout without
installing the package. Prefer ``pip install .`` and the
``bapok-price-tracker`` command for real deployments.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from bapok_price_tracker.cli import main  # noqa: E402
from bapok_price_tracker.io import load_prices  # noqa: E402,F401
from bapok_price_tracker.models import summarise  # noqa: E402,F401
from bapok_price_tracker.report import format_rupiah, render_markdown  # noqa: E402,F401

if __name__ == "__main__":
    raise SystemExit(main())
