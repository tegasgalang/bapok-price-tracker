#!/usr/bin/env python3
"""Summarise staple-food (bahan pokok) prices from a CSV file.

Input columns: commodity, market, date, price
Example row:   Beras Medium,Pasar Tamin,2026-12-05,13500

The tool groups rows by commodity and market, then reports the latest
price and how it changed compared with the previous recorded price.
It works fully offline; bring your own CSV export from any source.
"""

from __future__ import annotations

import argparse
import csv
import sys
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from pathlib import Path


@dataclass(frozen=True)
class PricePoint:
    commodity: str
    market: str
    day: date
    price: float


@dataclass(frozen=True)
class Summary:
    commodity: str
    market: str
    latest_day: date
    latest_price: float
    previous_price: float | None

    @property
    def change_percent(self) -> float | None:
        if not self.previous_price:
            return None
        return (self.latest_price - self.previous_price) / self.previous_price * 100


def load_prices(path: Path) -> list[PricePoint]:
    points: list[PricePoint] = []
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        required = {"commodity", "market", "date", "price"}
        if reader.fieldnames is None or not required.issubset(
            {name.strip().lower() for name in reader.fieldnames}
        ):
            raise ValueError(
                "CSV must have these columns: commodity, market, date, price"
            )
        for line_number, row in enumerate(reader, start=2):
            normalised = {
                key.strip().lower(): (value or "").strip()
                for key, value in row.items()
                if key
            }
            if not any(normalised.values()):
                continue
            try:
                points.append(
                    PricePoint(
                        commodity=normalised["commodity"],
                        market=normalised["market"],
                        day=date.fromisoformat(normalised["date"]),
                        price=float(normalised["price"].replace(",", "")),
                    )
                )
            except (KeyError, ValueError) as error:
                raise ValueError(f"Invalid row on line {line_number}: {row}") from error
    if not points:
        raise ValueError("No price rows found in the CSV file.")
    return points


def summarise(points: list[PricePoint]) -> list[Summary]:
    grouped: dict[tuple[str, str], list[PricePoint]] = defaultdict(list)
    for point in points:
        grouped[(point.commodity, point.market)].append(point)

    summaries: list[Summary] = []
    for (commodity, market), rows in sorted(grouped.items()):
        rows.sort(key=lambda row: row.day)
        latest = rows[-1]
        previous = rows[-2] if len(rows) > 1 else None
        summaries.append(
            Summary(
                commodity=commodity,
                market=market,
                latest_day=latest.day,
                latest_price=latest.price,
                previous_price=previous.price if previous else None,
            )
        )
    return summaries


def format_rupiah(value: float) -> str:
    return "Rp" + f"{value:,.0f}".replace(",", ".")


def render_markdown(summaries: list[Summary]) -> str:
    lines = [
        "| Commodity | Market | Latest date | Latest price | Change |",
        "| --- | --- | --- | ---: | ---: |",
    ]
    for item in summaries:
        change = (
            "—" if item.change_percent is None else f"{item.change_percent:+.2f}%"
        )
        lines.append(
            f"| {item.commodity} | {item.market} | {item.latest_day.isoformat()} "
            f"| {format_rupiah(item.latest_price)} | {change} |"
        )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_file", type=Path, help="CSV file to summarise")
    parser.add_argument(
        "--output",
        type=Path,
        help="Write the Markdown report to this file instead of stdout",
    )
    args = parser.parse_args(argv)

    try:
        report = render_markdown(summarise(load_prices(args.csv_file)))
    except (OSError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    if args.output:
        args.output.write_text(report + "\n", encoding="utf-8")
    else:
        print(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
