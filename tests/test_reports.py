import csv
import tempfile
import unittest
from pathlib import Path

from file_deduper.models import Result
from file_deduper.reports import write_report


class ReportTests(unittest.TestCase):
    def test_writes_csv(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "report.csv"
            write_report([Result(Path("a.txt"), 3, ".txt", Path("b.txt"), "duplicate")], output)
            with output.open(encoding="utf-8-sig", newline="") as stream:
                rows = list(csv.reader(stream))
            self.assertEqual(rows[0][0], "source")
            self.assertEqual(rows[1][4], "duplicate")

    def test_writes_xlsx(self):
        from openpyxl import load_workbook

        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "report.xlsx"
            write_report([Result(Path("a.txt"), 3, ".txt", None, "unique")], output)
            sheet = load_workbook(output, read_only=True).active
            self.assertEqual(sheet["A1"].value, "source")
            self.assertEqual(sheet["E2"].value, "unique")

    def test_rejects_unknown_format(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ValueError, "xlsx or .csv"):
                write_report([], Path(directory) / "report.txt")


if __name__ == "__main__":
    unittest.main()
