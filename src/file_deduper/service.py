from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, List, Sequence

from .hashing import HashCache
from .indexer import FileIndex, build_index, walk_files
from .models import FileRecord, Result


@dataclass
class CompareOptions:
    minimum_size: int = 1024
    ignored_extensions: set[str] = field(default_factory=lambda: {".ds_store"})
    match_extension: bool = True
    delete: bool = False
    remove_empty_directories: bool = True
    workers: int = 4
    cache_path: Path | None = None

    def __post_init__(self) -> None:
        if self.minimum_size < 0:
            raise ValueError("minimum_size cannot be negative")
        if self.workers < 1:
            raise ValueError("workers must be at least 1")
        self.ignored_extensions = {
            item.casefold() if item.startswith(".") else f".{item.casefold()}"
            for item in self.ignored_extensions
        }


def _resolved_directories(paths: Iterable[Path]) -> List[Path]:
    result = []
    for path in paths:
        resolved = path.expanduser().resolve()
        if not resolved.is_dir():
            raise ValueError(f"Directory does not exist: {path}")
        result.append(resolved)
    if not result:
        raise ValueError("At least one directory is required")
    return result


def _is_relative_to(path: Path, parent: Path) -> bool:
    try:
        path.relative_to(parent)
        return True
    except ValueError:
        return False


def _validate_delete_roots(sources: Sequence[Path], destinations: Sequence[Path]) -> None:
    for source in sources:
        for destination in destinations:
            if _is_relative_to(source, destination) or _is_relative_to(destination, source):
                raise ValueError(
                    "Delete mode refuses overlapping source and destination directories: "
                    f"{source} / {destination}"
                )


def _find_match(
    source: FileRecord, index: FileIndex, cache: HashCache, match_extension: bool
) -> Path | None:
    key = (source.extension if match_extension else "", source.size)
    candidates = index.get(key, [])
    if not candidates:
        return None
    try:
        source_hash = cache.hash_file(source.path)
    except (OSError, PermissionError):
        return None
    for candidate in candidates:
        try:
            if cache.hash_file(candidate.path) == source_hash:
                return candidate.path
        except (FileNotFoundError, PermissionError, OSError):
            continue
    return None


def _compare_one(
    source: FileRecord, index: FileIndex, cache: HashCache, options: CompareOptions
) -> Result:
    match = _find_match(source, index, cache, options.match_extension)
    if match is None:
        return Result(source.path, source.size, source.extension, None, "unique")
    if not options.delete:
        return Result(source.path, source.size, source.extension, match, "duplicate")
    try:
        source.path.unlink()
        return Result(source.path, source.size, source.extension, match, "deleted")
    except OSError as exc:
        return Result(source.path, source.size, source.extension, match, "delete_failed", str(exc))


def _remove_empty_directories(roots: Sequence[Path]) -> set[Path]:
    removed = set()
    for root in roots:
        directories = sorted(
            (path for path in root.rglob("*") if path.is_dir()),
            key=lambda path: len(path.parts),
            reverse=True,
        )
        for directory in directories:
            try:
                directory.rmdir()
                removed.add(directory)
            except OSError:
                pass
    return removed


def _directory_results(
    roots: Sequence[Path], file_results: Sequence[Result], removed: set[Path]
) -> List[Result]:
    directories = []
    for root in roots:
        directories.extend(path for path in root.rglob("*") if path.is_dir())
        directories.extend(path for path in removed if _is_relative_to(path, root))

    summaries = []
    for directory in set(directories):
        children = [
            result
            for result in file_results
            if _is_relative_to(result.source, directory)
        ]
        if directory in removed:
            action = "empty_directory_removed"
        elif not children:
            action = "no_files_in_scope"
        elif all(item.action in {"duplicate", "deleted"} for item in children):
            action = "duplicate_contents"
        else:
            action = "contains_unique"
        summaries.append(Result(directory, 0, "", None, action, item_type="directory"))
    return summaries


def compare_folders(
    source_directories: Iterable[Path],
    destination_directories: Iterable[Path],
    options: CompareOptions | None = None,
) -> List[Result]:
    """Compare source files with destination files and optionally delete duplicates."""
    options = options or CompareOptions()
    sources = _resolved_directories(source_directories)
    destinations = _resolved_directories(destination_directories)
    if options.delete:
        _validate_delete_roots(sources, destinations)

    cache = HashCache(options.cache_path)
    index = build_index(
        destinations,
        options.minimum_size,
        options.ignored_extensions,
        options.match_extension,
    )
    source_files = list(walk_files(sources, options.minimum_size, options.ignored_extensions))
    with ThreadPoolExecutor(max_workers=options.workers) as executor:
        results = list(
            executor.map(
                lambda record: _compare_one(record, index, cache, options), source_files
            )
        )
    cache.save()
    removed: set[Path] = set()
    if options.delete and options.remove_empty_directories:
        removed = _remove_empty_directories(sources)
    results.extend(_directory_results(sources, results, removed))
    return sorted(results, key=lambda item: (str(item.source).casefold(), item.item_type))
