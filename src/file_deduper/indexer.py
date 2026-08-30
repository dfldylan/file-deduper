from collections import defaultdict
from pathlib import Path
from typing import DefaultDict, Iterable, List, Tuple

from .models import FileRecord

IndexKey = Tuple[str, int]
FileIndex = DefaultDict[IndexKey, List[FileRecord]]


def normalized_extension(path: Path) -> str:
    return path.suffix.casefold()


def walk_files(roots: Iterable[Path], minimum_size: int, ignored: set[str]):
    for root in roots:
        for path in root.rglob("*"):
            try:
                if path.is_file() and path.suffix.casefold() not in ignored:
                    size = path.stat().st_size
                    if size >= minimum_size:
                        yield FileRecord(path, size, normalized_extension(path))
            except (FileNotFoundError, PermissionError, OSError):
                continue


def build_index(
    roots: Iterable[Path], minimum_size: int, ignored: set[str], match_extension: bool
) -> FileIndex:
    index: FileIndex = defaultdict(list)
    for record in walk_files(roots, minimum_size, ignored):
        extension = record.extension if match_extension else ""
        index[(extension, record.size)].append(record)
    return index

