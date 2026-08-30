from __future__ import annotations

import argparse
import csv
import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Tuple


@dataclass
class DuplicateRecord:
    source_path: str
    target_path: str
    size_bytes: int
    sha256: str
    deleted: bool


def iter_files(directories: Iterable[Path]) -> Iterable[Path]:
    for directory in directories:
        for path in directory.rglob("*"):
            if path.is_file():
                yield path


def hash_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build_target_index(target_dirs: Iterable[Path]) -> Dict[Tuple[int, str], List[Path]]:
    index: Dict[Tuple[int, str], List[Path]] = {}
    for target_file in iter_files(target_dirs):
        key = (target_file.stat().st_size, hash_file(target_file))
        index.setdefault(key, []).append(target_file)
    return index


def find_duplicates(source_dirs: Iterable[Path], target_index: Dict[Tuple[int, str], List[Path]]) -> List[DuplicateRecord]:
    records: List[DuplicateRecord] = []
    for source_file in iter_files(source_dirs):
        key = (source_file.stat().st_size, hash_file(source_file))
        matching_targets = target_index.get(key, [])
        if matching_targets:
            records.append(
                DuplicateRecord(
                    source_path=str(source_file),
                    target_path=str(matching_targets[0]),
                    size_bytes=key[0],
                    sha256=key[1],
                    deleted=False,
                )
            )
    return records


def write_csv(report_path: Path, records: List[DuplicateRecord]) -> None:
    report_path.parent.mkdir(parents=True, exist_ok=True)
    with report_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=["source_path", "target_path", "size_bytes", "sha256", "deleted"],
        )
        writer.writeheader()
        for record in records:
            writer.writerow(record.__dict__)


def write_xlsx(report_path: Path, records: List[DuplicateRecord]) -> None:
    try:
        from openpyxl import Workbook
    except ImportError as exc:
        raise RuntimeError("XLSX output requires openpyxl. Install dependencies from requirements.txt.") from exc

    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = "duplicates"
    worksheet.append(["source_path", "target_path", "size_bytes", "sha256", "deleted"])
    for record in records:
        worksheet.append([
            record.source_path,
            record.target_path,
            record.size_bytes,
            record.sha256,
            record.deleted,
        ])
    report_path.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(report_path)


def write_report(report_path: Path, records: List[DuplicateRecord]) -> None:
    suffix = report_path.suffix.lower()
    if suffix == ".csv":
        write_csv(report_path, records)
    elif suffix == ".xlsx":
        write_xlsx(report_path, records)
    else:
        raise ValueError("Report path must end with .csv or .xlsx")


def delete_confirmed_duplicates(records: List[DuplicateRecord]) -> None:
    for record in records:
        source_file = Path(record.source_path)
        if source_file.exists():
            source_file.unlink()
            record.deleted = True


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Scan source directories, detect files that already exist in target directories, "
            "generate CSV/XLSX reports, and optionally delete confirmed source duplicates."
        )
    )
    parser.add_argument("--source", action="append", required=True, help="Source directory to scan (repeatable)")
    parser.add_argument("--target", action="append", required=True, help="Target directory for duplicate checks (repeatable)")
    parser.add_argument("--report", required=True, help="Output report path (.csv or .xlsx)")
    parser.add_argument("--delete", action="store_true", help="Delete source files confirmed as duplicates")
    parser.add_argument(
        "--yes",
        action="store_true",
        help="Required together with --delete to confirm file deletion",
    )
    return parser.parse_args()


def validate_directories(paths: Iterable[str], arg_name: str) -> List[Path]:
    directories = [Path(path).expanduser().resolve() for path in paths]
    for directory in directories:
        if not directory.exists() or not directory.is_dir():
            raise ValueError(f"{arg_name} directory does not exist or is not a directory: {directory}")
    return directories


def main() -> int:
    args = parse_args()
    source_dirs = validate_directories(args.source, "source")
    target_dirs = validate_directories(args.target, "target")
    if args.delete and not args.yes:
        raise ValueError("Deletion requires explicit confirmation: add --yes together with --delete")

    target_index = build_target_index(target_dirs)
    records = find_duplicates(source_dirs, target_index)

    if args.delete:
        delete_confirmed_duplicates(records)

    write_report(Path(args.report).expanduser().resolve(), records)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
