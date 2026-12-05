"""Domain models and aggregation logic."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from decimal import Decimal


@dataclass(frozen=True, slots=True)
class PricePoint:
    """One observed price for a commodity at a market on a day."""

    commodity: str
    market: str
    day: date
    price: Decimal


@dataclass(frozen=True, slots=True)
class Summary:
    """Aggregated view of one commodity/market series."""

    commodity: str
    market: str
    latest_day: date
    latest_price: Decimal
    previous_price: Decimal | None
    observations: int
    minimum_price: Decimal
    maximum_price: Decimal
    average_price: Decimal

    @property
    def change_percent(self) -> Decimal | None:
        """Percentage change from the previous observation, if any."""
        if self.previous_price is None:
            return None
        return (self.latest_price - self.previous_price) / self.previous_price * 100


def summarise(points: list[PricePoint]) -> list[Summary]:
    """Group price points by commodity/market and summarise each series.

    Series are returned sorted by commodity, then market. Within a series,
    observations are ordered by day; the caller is responsible for rejecting
    conflicting duplicates (see ``io.load_prices``).
    """
    grouped: dict[tuple[str, str], list[PricePoint]] = defaultdict(list)
    for point in points:
        grouped[(point.commodity, point.market)].append(point)

    summaries: list[Summary] = []
    for (commodity, market), rows in sorted(grouped.items()):
        rows.sort(key=lambda row: row.day)
        latest = rows[-1]
        previous = rows[-2] if len(rows) > 1 else None
        prices = [row.price for row in rows]
        summaries.append(
            Summary(
                commodity=commodity,
                market=market,
                latest_day=latest.day,
                latest_price=latest.price,
                previous_price=previous.price if previous else None,
                observations=len(rows),
                minimum_price=min(prices),
                maximum_price=max(prices),
                average_price=sum(prices, Decimal(0)) / len(prices),
            )
        )
    return summaries
