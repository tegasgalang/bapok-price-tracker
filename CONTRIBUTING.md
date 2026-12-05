# Contributing

Thanks for your interest in improving Bapok Price Tracker.

## Development setup

Requires Python 3.10 or newer. There are no runtime dependencies.

```bash
git clone https://github.com/tegasgalang/bapok-price-tracker.git
cd bapok-price-tracker
pip install -e ".[dev]"
```

## Checks

Run all of these before opening a pull request; CI runs the same checks.

```bash
python -m unittest discover -s tests -v
ruff check src tests tracker.py
mypy
```

## Guidelines

- Keep the runtime dependency-free (standard library only).
- New behaviour needs a test; bug fixes need a regression test.
- Validation errors must name the offending line or value.
- Update `CHANGELOG.md` under an "Unreleased" heading.
