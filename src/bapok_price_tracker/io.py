"""CSV input: parsing and validation.

Validation policy (fail fast, with line numbers):
- Required columns: commodity, market, date, price (case-insensitive).
- Commodity and market must be non-empty after trimming.
- Dates must be ISO format (YYYY-MM-DD).
- Prices must be positive numbers. Indonesian thousand separators are
  accepted ("13.500" and "13,500" both parse as 13500); a decimal comma
  with sen ("13500,50") is also accepted.
- Exact duplicate rows are de-duplicated. The same commodity/market/date
  with two different prices is a conflict and is rejected, because picking
  one silently would corrupt the report.
"""

from __future__ import annotations

import csv
import io as _io
import re
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import TextIO

from .models import PricePoint

REQUIRED_COLUMNS = {"commodity", "market", "date", "price"}

_THOUSANDS_RE = re.compile(r"^\d{1,3}([.,]\d{3})+$")


class PriceDataError(ValueError):
    """Raised when the input CSV is structurally or semantically invalid."""


def parse_price(raw: str) -> Decimal:
    """Parse a rupiah price, accepting common Indonesian formats."""
    text = raw.strip().removeprefix("Rp").strip()
    if not text:
        raise PriceDataError("price is empty")
    if _THOUSANDS_RE.match(text):
        text = text.replace(".", "").replace(",", "")
    elif "," in text and "." not in text:
        # Decimal comma, e.g. "13500,50".
        text = text.replace(",", ".")
    else:
        text = text.replace(",", "")
    try:
        value = Decimal(text)
    except InvalidOperation as error:
        raise PriceDataError(f"price {raw!r} is not a number") from error
    if not value.is_finite() or value <= 0:
        raise PriceDataError(f"price {raw!r} must be a positive number")
    return value


def load_prices(source: Path | TextIO) -> list[PricePoint]:
    """Load and validate price points from a CSV path or text stream."""
    if isinstance(source, Path):
        with source.open(newline="", encoding="utf-8-sig") as handle:
            return _load(handle)
    return _load(source)


def load_prices_from_text(text: str) -> list[PricePoint]:
    """Load and validate price points from a CSV string."""
    return _load(_io.StringIO(text))


def _load(handle: TextIO) -> list[PricePoint]:
    reader = csv.DictReader(handle)
    if reader.fieldnames is None:
        raise PriceDataError("CSV file is empty; expected a header row")
    header = {name.strip().lower() for name in reader.fieldnames if name}
    missing = REQUIRED_COLUMNS - header
    if missing:
        raise PriceDataError(
            "CSV is missing required column(s): " + ", ".join(sorted(missing))
        )

    points: list[PricePoint] = []
    seen: dict[tuple[str, str, date], Decimal] = {}
    for line_number, row in enumerate(reader, start=2):
        normalised = {
            key.strip().lower(): (value or "").strip()
            for key, value in row.items()
            if key
        }
        if not any(normalised.values()):
            continue
        try:
            commodity = normalised["commodity"]
            market = normalised["market"]
            if not commodity:
                raise PriceDataError("commodity is empty")
            if not market:
                raise PriceDataError("market is empty")
            day = date.fromisoformat(normalised["date"])
            price = parse_price(normalised["price"])
        except (KeyError, ValueError) as error:
            raise PriceDataError(
                f"Invalid row on line {line_number}: {error}"
            ) from error

        key = (commodity, market, day)
        existing = seen.get(key)
        if existing is not None:
            if existing == price:
                continue  # exact duplicate: de-duplicate
            raise PriceDataError(
                f"Conflicting prices on line {line_number} for "
                f"{commodity!r} at {market!r} on {day.isoformat()}: "
                f"{existing} vs {price}"
            )
        seen[key] = price
        points.append(
            PricePoint(commodity=commodity, market=market, day=day, price=price)
        )

    if not points:
        raise PriceDataError("No price rows found in the CSV file.")
    return points
