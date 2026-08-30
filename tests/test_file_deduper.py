import csv
import tempfile
import unittest
from pathlib import Path

from openpyxl import load_workbook

from file_deduper import (
    build_target_index,
    delete_confirmed_duplicates,
    find_duplicates,
    write_report,
)


class FileDeduperTests(unittest.TestCase):
    def test_finds_duplicates_and_writes_csv_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            source_dir = tmp_path / "source"
            target_dir = tmp_path / "target"
            source_dir.mkdir()
            target_dir.mkdir()

            duplicate_content = b"same-file"
            (source_dir / "dup.bin").write_bytes(duplicate_content)
            (source_dir / "unique.bin").write_bytes(b"different")
            (target_dir / "exists.bin").write_bytes(duplicate_content)

            index = build_target_index([target_dir])
            records = find_duplicates([source_dir], index)
            self.assertEqual(len(records), 1)
            self.assertTrue(records[0].source_path.endswith("dup.bin"))

            report_path = tmp_path / "report.csv"
            write_report(report_path, records)
            with report_path.open("r", encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))

            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["deleted"], "False")

    def test_writes_xlsx_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            source_dir = tmp_path / "source"
            target_dir = tmp_path / "target"
            source_dir.mkdir()
            target_dir.mkdir()

            content = b"same"
            (source_dir / "dup.bin").write_bytes(content)
            (target_dir / "exists.bin").write_bytes(content)

            index = build_target_index([target_dir])
            records = find_duplicates([source_dir], index)
            report_path = tmp_path / "report.xlsx"
            write_report(report_path, records)

            workbook = load_workbook(report_path)
            worksheet = workbook["duplicates"]
            self.assertEqual(worksheet.max_row, 2)
            self.assertTrue(worksheet["A2"].value.endswith("dup.bin"))

    def test_delete_confirmed_duplicates(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            source_dir = tmp_path / "source"
            target_dir = tmp_path / "target"
            source_dir.mkdir()
            target_dir.mkdir()

            content = b"to-delete"
            source_file = source_dir / "dup.bin"
            source_file.write_bytes(content)
            (target_dir / "exists.bin").write_bytes(content)

            index = build_target_index([target_dir])
            records = find_duplicates([source_dir], index)
            delete_confirmed_duplicates(records)

            self.assertFalse(source_file.exists())
            self.assertTrue(records[0].deleted)


if __name__ == "__main__":
    unittest.main()
