.PHONY: install test lint typecheck check run docker

install:
	pip install -e ".[dev]"

test:
	python -m unittest discover -s tests -v

lint:
	ruff check src tests tracker.py

typecheck:
	mypy

check: test lint typecheck

run:
	python3 tracker.py examples/sample_prices.csv

docker:
	docker build -t bapok-price-tracker .
