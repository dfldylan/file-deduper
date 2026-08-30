import tempfile
import unittest
from pathlib import Path

from file_deduper.service import CompareOptions, compare_folders


class CompareFoldersTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        root = Path(self.temporary.name)
        self.source = root / "source"
        self.destination = root / "destination"
        self.source.mkdir()
        self.destination.mkdir()

    def tearDown(self):
        self.temporary.cleanup()

    def options(self, **changes):
        values = {"minimum_size": 0, "workers": 2}
        values.update(changes)
        return CompareOptions(**values)

    def test_finds_duplicate_by_content(self):
        (self.source / "copy.txt").write_text("same", encoding="utf-8")
        original = self.destination / "original.txt"
        original.write_text("same", encoding="utf-8")

        result = compare_folders([self.source], [self.destination], self.options())

        self.assertEqual(result[0].action, "duplicate")
        self.assertEqual(result[0].duplicate_of, original.resolve())

    def test_same_size_different_content_is_unique(self):
        (self.source / "a.bin").write_bytes(b"abc")
        (self.destination / "b.bin").write_bytes(b"xyz")

        result = compare_folders([self.source], [self.destination], self.options())

        self.assertEqual(result[0].action, "unique")

    def test_extension_matching_is_case_insensitive(self):
        (self.source / "a.TXT").write_text("same", encoding="utf-8")
        (self.destination / "b.txt").write_text("same", encoding="utf-8")

        result = compare_folders([self.source], [self.destination], self.options())

        self.assertEqual(result[0].action, "duplicate")

    def test_different_extensions_do_not_match_by_default(self):
        (self.source / "a.txt").write_text("same", encoding="utf-8")
        (self.destination / "a.md").write_text("same", encoding="utf-8")

        result = compare_folders([self.source], [self.destination], self.options())

        self.assertEqual(result[0].action, "unique")

    def test_minimum_size_and_ignored_extension(self):
        (self.source / "tiny.txt").write_bytes(b"x")
        (self.source / "ignored.tmp").write_bytes(b"long enough")

        result = compare_folders(
            [self.source],
            [self.destination],
            self.options(minimum_size=2, ignored_extensions={"tmp"}),
        )

        self.assertEqual(result, [])

    def test_delete_only_removes_confirmed_duplicate(self):
        duplicate = self.source / "duplicate.txt"
        unique = self.source / "unique.txt"
        duplicate.write_text("same", encoding="utf-8")
        unique.write_text("different", encoding="utf-8")
        (self.destination / "original.txt").write_text("same", encoding="utf-8")

        results = compare_folders(
            [self.source], [self.destination], self.options(delete=True)
        )

        actions = {item.source.name: item.action for item in results}
        self.assertEqual(actions, {"duplicate.txt": "deleted", "unique.txt": "unique"})
        self.assertFalse(duplicate.exists())
        self.assertTrue(unique.exists())

    def test_delete_refuses_overlapping_roots(self):
        nested = self.source / "destination"
        nested.mkdir()

        with self.assertRaisesRegex(ValueError, "overlapping"):
            compare_folders([self.source], [nested], self.options(delete=True))

    def test_reports_directory_summary(self):
        folder = self.source / "album"
        folder.mkdir()
        (folder / "copy.jpg").write_bytes(b"photo")
        (self.destination / "original.jpg").write_bytes(b"photo")

        results = compare_folders([self.source], [self.destination], self.options())

        summary = next(item for item in results if item.item_type == "directory")
        self.assertEqual(summary.source, folder.resolve())
        self.assertEqual(summary.action, "duplicate_contents")

    def test_delete_reports_removed_empty_directory(self):
        folder = self.source / "album"
        folder.mkdir()
        (folder / "copy.jpg").write_bytes(b"photo")
        (self.destination / "original.jpg").write_bytes(b"photo")

        results = compare_folders(
            [self.source], [self.destination], self.options(delete=True)
        )

        summary = next(item for item in results if item.item_type == "directory")
        self.assertEqual(summary.action, "empty_directory_removed")
        self.assertFalse(folder.exists())

    def test_ignored_file_keeps_directory_during_delete(self):
        folder = self.source / "album"
        folder.mkdir()
        ignored = folder / "metadata.tmp"
        ignored.write_bytes(b"keep me")
        (folder / "copy.jpg").write_bytes(b"photo")
        (self.destination / "original.jpg").write_bytes(b"photo")

        results = compare_folders(
            [self.source],
            [self.destination],
            self.options(delete=True, ignored_extensions={".tmp"}),
        )

        summary = next(item for item in results if item.item_type == "directory")
        self.assertEqual(summary.action, "duplicate_contents")
        self.assertTrue(folder.is_dir())
        self.assertEqual(ignored.read_bytes(), b"keep me")

    def test_hash_cache_invalidates_changed_file(self):
        cache = Path(self.temporary.name) / "cache.json"
        source_file = self.source / "a.txt"
        destination_file = self.destination / "a.txt"
        source_file.write_text("first", encoding="utf-8")
        destination_file.write_text("first", encoding="utf-8")
        options = self.options(cache_path=cache)
        self.assertEqual(compare_folders([self.source], [self.destination], options)[0].action, "duplicate")

        destination_file.write_text("other", encoding="utf-8")
        self.assertEqual(compare_folders([self.source], [self.destination], options)[0].action, "unique")


if __name__ == "__main__":
    unittest.main()
