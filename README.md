# Bapok Price Tracker

A small, offline Python tool for summarising staple-food (*bahan pokok*)
prices from a CSV file. It groups prices by commodity and market, then
reports the latest price and its percentage change from the previous
recorded price.

This is a starter project: bring your own CSV export from a market,
spreadsheet, or public price source. The included `sample_prices.csv`
contains sample rows only, not live prices.

## Usage

Requires Python 3.10 or newer. There are no external dependencies.

```bash
python3 tracker.py sample_prices.csv
```

Example output:

```markdown
| Commodity | Market | Latest date | Latest price | Change |
| --- | --- | --- | ---: | ---: |
| Beras Medium | Pasar Tamin | 2026-12-05 | Rp13.500 | +2.27% |
```

Write the report to a file instead:

```bash
python3 tracker.py sample_prices.csv --output report.md
```

## CSV format

```csv
commodity,market,date,price
Beras Medium,Pasar Tamin,2026-12-05,13500
```

- `date` uses ISO format (`YYYY-MM-DD`)
- `price` is a plain number, in rupiah

## Tests

```bash
python3 -m unittest discover -s tests
```

## Roadmap

- Import helpers for public staple-food price exports
- Price charts per commodity
- Alerts when a price moves beyond a chosen threshold
