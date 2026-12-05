import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from bapok_price_tracker.cli import main
from bapok_price_tracker.io import PriceDataError, load_prices_from_text, parse_price
from bapok_price_tracker.models import summarise
from bapok_price_tracker.report import format_rupiah, render

SAMPLE = """commodity,market,date,price
Beras Medium,Pasar Tamin,2026-12-04,13200
Beras Medium,Pasar Tamin,2026-12-05,13500
Cabai Merah,Pasar Tamin,2026-12-04,48000
Cabai Merah,Pasar Tamin,2026-12-05,46000
Minyak Goreng,Pasar Kangkung,2026-12-05,18500
"""


class ParsingTest(unittest.TestCase):
    def test_parse_price_indonesian_formats(self):
        self.assertEqual(parse_price("13500"), Decimal("13500"))
        self.assertEqual(parse_price("13.500"), Decimal("13500"))
        self.assertEqual(parse_price("13,500"), Decimal("13500"))
        self.assertEqual(parse_price("Rp13.500"), Decimal("13500"))
        self.assertEqual(parse_price("13500,50"), Decimal("13500.50"))

    def test_parse_price_rejects_non_positive_and_garbage(self):
        for raw in ("0", "-100", "abc", "", "NaN", "Infinity"):
            with self.assertRaises(PriceDataError, msg=raw):
                parse_price(raw)

    def test_missing_columns_are_rejected(self):
        with self.assertRaises(PriceDataError):
            load_prices_from_text("commodity,price\nBeras,10000\n")

    def test_invalid_row_names_the_line(self):
        bad = "commodity,market,date,price\nBeras,Pasar A,not-a-date,10000\n"
        with self.assertRaisesRegex(PriceDataError, "line 2"):
            load_prices_from_text(bad)

    def test_empty_commodity_or_market_rejected(self):
        with self.assertRaises(PriceDataError):
            load_prices_from_text(
                "commodity,market,date,price\n,Pasar A,2026-12-05,10000\n"
            )

    def test_exact_duplicates_deduplicated_conflicts_rejected(self):
        points = load_prices_from_text(
            "commodity,market,date,price\n"
            "Beras,Pasar A,2026-12-05,10000\n"
            "Beras,Pasar A,2026-12-05,10000\n"
        )
        self.assertEqual(len(points), 1)
        with self.assertRaisesRegex(PriceDataError, "Conflicting"):
            load_prices_from_text(
                "commodity,market,date,price\n"
                "Beras,Pasar A,2026-12-05,10000\n"
                "Beras,Pasar A,2026-12-05,11000\n"
            )

    def test_empty_file_rejected(self):
        with self.assertRaises(PriceDataError):
            load_prices_from_text("commodity,market,date,price\n")


class SummaryTest(unittest.TestCase):
    def test_summarise_latest_change_and_stats(self):
        summaries = summarise(load_prices_from_text(SAMPLE))
        self.assertEqual(len(summaries), 3)
        beras = summaries[0]
        self.assertEqual(beras.commodity, "Beras Medium")
        self.assertEqual(beras.latest_price, Decimal("13500"))
        self.assertAlmostEqual(float(beras.change_percent), 2.2727, places=3)
        self.assertEqual(beras.observations, 2)
        self.assertEqual(beras.minimum_price, Decimal("13200"))
        self.assertEqual(beras.maximum_price, Decimal("13500"))
        self.assertEqual(beras.average_price, Decimal("13350"))

    def test_single_observation_has_no_change(self):
        summaries = summarise(load_prices_from_text(SAMPLE))
        minyak = [s for s in summaries if s.commodity == "Minyak Goreng"][0]
        self.assertIsNone(minyak.change_percent)

    def test_format_rupiah_uses_dot_thousands_separator(self):
        self.assertEqual(format_rupiah(Decimal("13500")), "Rp13.500")


class ReportTest(unittest.TestCase):
    def setUp(self):
        self.summaries = summarise(load_prices_from_text(SAMPLE))

    def test_markdown_escapes_pipes(self):
        points = load_prices_from_text(
            "commodity,market,date,price\nBeras | Premium,Pasar A,2026-12-05,10000\n"
        )
        self.assertIn("Beras \\| Premium", render(summarise(points), "markdown"))

    def test_json_structure(self):
        payload = json.loads(render(self.summaries, "json"))
        self.assertEqual(len(payload["summaries"]), 3)
        self.assertEqual(payload["summaries"][0]["latest_price"], 13500.0)

    def test_csv_header_and_rows(self):
        lines = render(self.summaries, "csv").splitlines()
        self.assertTrue(lines[0].startswith("commodity,market,latest_date"))
        self.assertEqual(len(lines), 4)


class CliTest(unittest.TestCase):
    def _run(self, argv, stdin_text=None):
        stdout, stderr = io.StringIO(), io.StringIO()
        old_stdin = sys.stdin
        if stdin_text is not None:
            sys.stdin = io.StringIO(stdin_text)
        try:
            with redirect_stdout(stdout), redirect_stderr(stderr):
                code = main(argv)
        finally:
            sys.stdin = old_stdin
        return code, stdout.getvalue(), stderr.getvalue()

    def test_cli_markdown_and_filters(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "prices.csv"
            path.write_text(SAMPLE, encoding="utf-8")
            code, out, _ = self._run([str(path), "--commodity", "beras medium"])
        self.assertEqual(code, 0)
        self.assertIn("Beras Medium", out)
        self.assertNotIn("Cabai", out)

    def test_cli_stdin_and_json(self):
        code, out, _ = self._run(["-", "--format", "json"], stdin_text=SAMPLE)
        self.assertEqual(code, 0)
        self.assertEqual(len(json.loads(out)["summaries"]), 3)

    def test_cli_alert_threshold_exit_code(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "prices.csv"
            path.write_text(SAMPLE, encoding="utf-8")
            code, _, err = self._run([str(path), "--alert-threshold", "2"])
            self.assertEqual(code, 2)
            self.assertIn("ALERT", err)
            code, _, _ = self._run([str(path), "--alert-threshold", "50"])
            self.assertEqual(code, 0)

    def test_cli_missing_file_exit_code(self):
        code, _, err = self._run(["/nonexistent/prices.csv"])
        self.assertEqual(code, 1)
        self.assertIn("Error", err)

    def test_cli_output_written_atomically(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "prices.csv"
            target = Path(directory) / "nested" / "report.md"
            source.write_text(SAMPLE, encoding="utf-8")
            code, _, _ = self._run([str(source), "--output", str(target)])
            self.assertEqual(code, 0)
            self.assertIn("Beras Medium", target.read_text(encoding="utf-8"))
            self.assertEqual(list(target.parent.glob("*.tmp")), [])


if __name__ == "__main__":
    unittest.main()
