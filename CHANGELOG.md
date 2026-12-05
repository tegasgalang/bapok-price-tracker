# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-12-06

### Added
- Installable package (`src/` layout) with `bapok-price-tracker` console
  command; `python3 tracker.py` remains as a compatibility shim.
- Output formats: Markdown (default), JSON, and CSV.
- Filters: `--commodity`, `--market`, `--since`, `--until`.
- `--alert-threshold PERCENT`: prints alerts to stderr and exits with code 2
  when a series moves at least that much, for cron/monitoring use.
- stdin input via `-`, atomic `--output` writes, `--verbose` logging.
- Summary statistics per series: observations, min, max, average.
- CI (Python 3.10–3.13, Ruff, Mypy), Dockerfile (non-root), MIT license.

### Changed
- Prices are handled as `Decimal` instead of `float`.
- Validation is strict and line-numbered: empty commodity/market,
  non-positive prices, and conflicting duplicates are rejected; exact
  duplicates are de-duplicated. Indonesian price formats (`13.500`,
  `13,500`, `Rp13.500`) are accepted.

## [0.1.0] - 2026-12-06

### Added
- Initial starter: single-file CSV summariser with Markdown output and
  three unit tests.
