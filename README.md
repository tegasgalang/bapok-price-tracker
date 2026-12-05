# Bapok Price Tracker

[![CI](https://github.com/tegasgalang/bapok-price-tracker/actions/workflows/ci.yml/badge.svg)](https://github.com/tegasgalang/bapok-price-tracker/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

A dependency-free Python CLI that summarises staple-food (*bahan pokok*)
prices from CSV data. For each commodity/market series it reports the latest
price, the percentage change from the previous observation, and
min/max/average statistics — as Markdown, JSON, or CSV — with optional
threshold alerts designed for cron/monitoring use.

It works fully offline: bring your own CSV export from a market, spreadsheet,
or public price source. The bundled sample data is illustrative, not live
prices.

## Install

Requires Python 3.10 or newer.

```bash
git clone https://github.com/tegasgalang/bapok-price-tracker.git
cd bapok-price-tracker
pip install .
bapok-price-tracker examples/sample_prices.csv
```

Without installing, the compatibility shim works from a checkout:

```bash
python3 tracker.py examples/sample_prices.csv
```

Or with Docker:

```bash
docker build -t bapok-price-tracker .
docker run --rm -v "$PWD/examples:/data:ro" bapok-price-tracker /data/sample_prices.csv
```

## Usage

```text
bapok-price-tracker CSV_FILE [--format markdown|json|csv]
                    [--output FILE]
                    [--commodity NAME]... [--market NAME]...
                    [--since YYYY-MM-DD] [--until YYYY-MM-DD]
                    [--alert-threshold PERCENT] [--verbose]
```

Examples:

```bash
# Markdown report (default)
bapok-price-tracker prices.csv

# Machine-readable output for pipelines
bapok-price-tracker prices.csv --format json --output report.json

# One commodity, recent rows only, read from stdin
cat prices.csv | bapok-price-tracker - --commodity "Beras Medium" --since 2026-12-01

# Monitoring: exit code 2 + ALERT lines on stderr when a price moves >= 5%
bapok-price-tracker prices.csv --alert-threshold 5
```

Exit codes: `0` success, `1` input/output error, `2` alert threshold crossed
(report still produced).

Example output:

```markdown
| Commodity | Market | Latest date | Latest price | Change | Obs | Min | Max | Average |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Beras Medium | Pasar Tamin | 2026-12-05 | Rp13.500 | +2.27% | 2 | Rp13.200 | Rp13.500 | Rp13.350 |
```

## CSV format

```csv
commodity,market,date,price
Beras Medium,Pasar Tamin,2026-12-05,13500
```

- Columns `commodity, market, date, price` are required (case-insensitive,
  extra columns are ignored).
- `date` uses ISO format (`YYYY-MM-DD`).
- `price` is in rupiah; `13500`, `13.500`, `13,500`, and `Rp13.500` are all
  accepted. Prices must be positive.
- Exact duplicate rows are de-duplicated. The same commodity/market/date
  with conflicting prices is rejected with the offending line number,
  rather than silently picking one.

## Development

```bash
pip install -e ".[dev]"
python -m unittest discover -s tests -v
ruff check src tests tracker.py
mypy
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines and
[CHANGELOG.md](CHANGELOG.md) for release history.

## License

[MIT](LICENSE)
