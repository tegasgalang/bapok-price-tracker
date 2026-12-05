"""Report rendering: Markdown, JSON, and CSV."""

from __future__ import annotations

import csv
import io
import json
from decimal import Decimal

from .models import Summary

FORMATS = ("markdown", "json", "csv")


def format_rupiah(value: Decimal) -> str:
    """Format a price as Indonesian rupiah, e.g. ``Rp13.500``."""
    return "Rp" + f"{value:,.0f}".replace(",", ".")


def _escape_cell(text: str) -> str:
    return text.replace("\\", "\\\\").replace("|", "\\|").replace("\n", " ")


def render_markdown(summaries: list[Summary]) -> str:
    lines = [
        "| Commodity | Market | Latest date | Latest price | Change "
        "| Obs | Min | Max | Average |",
        "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for item in summaries:
        change = "—" if item.change_percent is None else f"{item.change_percent:+.2f}%"
        lines.append(
            f"| {_escape_cell(item.commodity)} | {_escape_cell(item.market)} "
            f"| {item.latest_day.isoformat()} | {format_rupiah(item.latest_price)} "
            f"| {change} | {item.observations} | {format_rupiah(item.minimum_price)} "
            f"| {format_rupiah(item.maximum_price)} "
            f"| {format_rupiah(item.average_price)} |"
        )
    return "\n".join(lines)


def _summary_dict(item: Summary) -> dict[str, object]:
    return {
        "commodity": item.commodity,
        "market": item.market,
        "latest_date": item.latest_day.isoformat(),
        "latest_price": float(item.latest_price),
        "previous_price": (
            float(item.previous_price) if item.previous_price is not None else None
        ),
        "change_percent": (
            float(item.change_percent) if item.change_percent is not None else None
        ),
        "observations": item.observations,
        "minimum_price": float(item.minimum_price),
        "maximum_price": float(item.maximum_price),
        "average_price": float(item.average_price),
    }


def render_json(summaries: list[Summary]) -> str:
    return json.dumps(
        {"summaries": [_summary_dict(item) for item in summaries]},
        ensure_ascii=False,
        indent=2,
    )


def render_csv(summaries: list[Summary]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(
        [
            "commodity",
            "market",
            "latest_date",
            "latest_price",
            "previous_price",
            "change_percent",
            "observations",
            "minimum_price",
            "maximum_price",
            "average_price",
        ]
    )
    for item in summaries:
        writer.writerow(
            [
                item.commodity,
                item.market,
                item.latest_day.isoformat(),
                item.latest_price,
                item.previous_price if item.previous_price is not None else "",
                (
                    f"{item.change_percent:.4f}"
                    if item.change_percent is not None
                    else ""
                ),
                item.observations,
                item.minimum_price,
                item.maximum_price,
                f"{item.average_price:.2f}",
            ]
        )
    return buffer.getvalue().rstrip("\n")


def render(summaries: list[Summary], output_format: str) -> str:
    if output_format == "markdown":
        return render_markdown(summaries)
    if output_format == "json":
        return render_json(summaries)
    if output_format == "csv":
        return render_csv(summaries)
    raise ValueError(f"Unknown format {output_format!r}; choose from {FORMATS}")
