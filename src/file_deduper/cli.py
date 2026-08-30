from __future__ import annotations

import argparse
import os
from pathlib import Path
from typing import Sequence

from .reports import write_report
from .service import CompareOptions, compare_folders


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Find source files already present in destination folders."
    )
    parser.add_argument("--source", "-s", action="append", required=True, type=Path)
    parser.add_argument("--destination", "-d", action="append", required=True, type=Path)
    parser.add_argument("--output", "-o", type=Path, default=Path("file_compare.xlsx"))
    parser.add_argument("--minimum-size", type=int, default=1024, metavar="BYTES")
    parser.add_argument("--ignore-extension", action="append", default=[".ds_store"])
    parser.add_argument("--workers", type=int, default=min(4, os.cpu_count() or 1))
    parser.add_argument("--cache", type=Path, help="Optional JSON hash cache path")
    parser.add_argument(
        "--ignore-file-extension",
        action="store_true",
        help="Match same-size, same-content files even when extensions differ",
    )
    parser.add_argument(
        "--delete",
        action="store_true",
        help="Delete confirmed duplicate files from source folders",
    )
    parser.add_argument(
        "--keep-empty-directories",
        action="store_true",
        help="Do not remove empty source directories after deletion",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    options = CompareOptions(
        minimum_size=args.minimum_size,
        ignored_extensions=set(args.ignore_extension),
        match_extension=not args.ignore_file_extension,
        delete=args.delete,
        remove_empty_directories=not args.keep_empty_directories,
        workers=args.workers,
        cache_path=args.cache,
    )
    try:
        results = compare_folders(args.source, args.destination, options)
        write_report(results, args.output)
    except (OSError, ValueError) as exc:
        print(f"Error: {exc}")
        return 2

    files = [item for item in results if item.item_type == "file"]
    duplicates = sum(item.action in {"duplicate", "deleted"} for item in files)
    deleted = sum(item.action == "deleted" for item in files)
    failed = sum(item.action == "delete_failed" for item in files)
    print(f"Scanned: {len(files)} files; duplicates: {duplicates}; deleted: {deleted}; failed: {failed}")
    print(f"Report: {args.output.resolve()}")
    return 1 if failed else 0
