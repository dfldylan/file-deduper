import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from file_deduper.cli import main


class CliTests(unittest.TestCase):
    def test_end_to_end_csv_report(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "source"
            destination = root / "destination"
            output = root / "report.csv"
            source.mkdir()
            destination.mkdir()
            (source / "copy.txt").write_text("same", encoding="utf-8")
            (destination / "original.txt").write_text("same", encoding="utf-8")

            with redirect_stdout(StringIO()):
                exit_code = main(
                    [
                        "--source",
                        str(source),
                        "--destination",
                        str(destination),
                        "--minimum-size",
                        "0",
                        "--output",
                        str(output),
                    ]
                )

            self.assertEqual(exit_code, 0)
            self.assertTrue(output.is_file())
            self.assertIn("duplicate", output.read_text(encoding="utf-8-sig"))

    def test_invalid_directory_returns_error(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            destination = root / "destination"
            destination.mkdir()

            with redirect_stdout(StringIO()):
                exit_code = main(
                    ["-s", str(root / "missing"), "-d", str(destination)]
                )

            self.assertEqual(exit_code, 2)


if __name__ == "__main__":
    unittest.main()
