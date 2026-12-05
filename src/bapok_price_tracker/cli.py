"""Command-line interface.

Exit codes:
    0  report produced, no alert threshold crossed
    1  input or output error
    2  report produced, but at least one series crossed --alert-threshold
"""

from __future__ import annotations

import argparse
import contextlib
import logging
import os
import sys
import tempfile
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

from . import __version__
from .io import PriceDataError, load_prices
from .models import PricePoint, summarise
from .report import FORMATS, render

logger = logging.getLogger("bapok_price_tracker")


def _parse_date(value: str) -> date:
    try:
        return date.fromisoformat(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError(
            f"invalid date {value!r}; expected YYYY-MM-DD"
        ) from error


def _parse_threshold(value: str) -> Decimal:
    try:
        threshold = Decimal(value)
    except InvalidOperation as error:
        raise argparse.ArgumentTypeError(
            f"invalid threshold {value!r}; expected a number"
        ) from error
    if threshold < 0:
        raise argparse.ArgumentTypeError("threshold must not be negative")
    return threshold


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="bapok-price-tracker",
        description=(
            "Summarise staple-food (bahan pokok) prices from a CSV file with "
            "columns: commodity, market, date, price. Use '-' to read stdin."
        ),
    )
    parser.add_argument("csv_file", help="CSV file to summarise, or '-' for stdin")
    parser.add_argument(
        "--format",
        choices=FORMATS,
        default="markdown",
        help="output format (default: markdown)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="write the report to this file (atomically) instead of stdout",
    )
    parser.add_argument(
        "--commodity",
        action="append",
        default=[],
        metavar="NAME",
        help="only include this commodity (repeatable, case-insensitive)",
    )
    parser.add_argument(
        "--market",
        action="append",
        default=[],
        metavar="NAME",
        help="only include this market (repeatable, case-insensitive)",
    )
    parser.add_argument(
        "--since", type=_parse_date, help="only rows on/after YYYY-MM-DD"
    )
    parser.add_argument(
        "--until", type=_parse_date, help="only rows on/before YYYY-MM-DD"
    )
    parser.add_argument(
        "--alert-threshold",
        type=_parse_threshold,
        metavar="PERCENT",
        help=(
            "exit with code 2 when any series moved at least this many "
            "percent since its previous observation"
        ),
    )
    parser.add_argument("--verbose", action="store_true", help="log progress to stderr")
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {__version__}"
    )
    return parser


def _filter(points: list[PricePoint], args: argparse.Namespace) -> list[PricePoint]:
    commodities = {name.casefold() for name in args.commodity}
    markets = {name.casefold() for name in args.market}
    result = [
        point
        for point in points
        if (not commodities or point.commodity.casefold() in commodities)
        and (not markets or point.market.casefold() in markets)
        and (args.since is None or point.day >= args.since)
        and (args.until is None or point.day <= args.until)
    ]
    return result


def _write_atomically(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        dir=path.parent, prefix=path.name + ".", suffix=".tmp"
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(content)
        os.replace(tmp_name, path)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(tmp_name)
        raise


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    logging.basicConfig(
        level=logging.INFO if args.verbose else logging.WARNING,
        format="%(levelname)s %(name)s: %(message)s",
        stream=sys.stderr,
    )

    try:
        if args.csv_file == "-":
            points = load_prices(sys.stdin)
        else:
            points = load_prices(Path(args.csv_file))
    except (OSError, PriceDataError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    logger.info("loaded %d price rows", len(points))
    points = _filter(points, args)
    if not points:
        print("Error: no price rows match the given filters.", file=sys.stderr)
        return 1

    summaries = summarise(points)
    report = render(summaries, args.format) + "\n"

    try:
        if args.output:
            _write_atomically(args.output, report)
            logger.info("wrote report to %s", args.output)
        else:
            sys.stdout.write(report)
    except OSError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    if args.alert_threshold is not None:
        alerted = [
            item
            for item in summaries
            if item.change_percent is not None
            and abs(item.change_percent) >= args.alert_threshold
        ]
        for item in alerted:
            print(
                f"ALERT: {item.commodity} at {item.market} moved "
                f"{item.change_percent:+.2f}% (threshold {args.alert_threshold}%)",
                file=sys.stderr,
            )
        if alerted:
            return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
