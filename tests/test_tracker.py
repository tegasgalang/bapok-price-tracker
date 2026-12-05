import tempfile
import unittest
from pathlib import Path

from tracker import format_rupiah, load_prices, render_markdown, summarise


class TrackerTest(unittest.TestCase):
    def test_summarise_reports_latest_price_and_change(self):
        with tempfile.TemporaryDirectory() as directory:
            csv_path = Path(directory) / "prices.csv"
            csv_path.write_text(
                "commodity,market,date,price\n"
                "Beras,Pasar A,2026-12-04,10000\n"
                "Beras,Pasar A,2026-12-05,11000\n",
                encoding="utf-8",
            )
            summaries = summarise(load_prices(csv_path))

        self.assertEqual(len(summaries), 1)
        self.assertEqual(summaries[0].latest_price, 11000)
        self.assertAlmostEqual(summaries[0].change_percent, 10.0)
        self.assertIn("Rp11.000", render_markdown(summaries))

    def test_format_rupiah_uses_dot_thousands_separator(self):
        self.assertEqual(format_rupiah(13500), "Rp13.500")

    def test_missing_columns_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            csv_path = Path(directory) / "bad.csv"
            csv_path.write_text("commodity,price\nBeras,10000\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                load_prices(csv_path)


if __name__ == "__main__":
    unittest.main()
