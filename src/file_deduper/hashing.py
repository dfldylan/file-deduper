from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Dict


class HashCache:
    """Cache hashes only when path, file size, and modification time match."""

    def __init__(self, cache_path: Path | None = None) -> None:
        self.cache_path = cache_path
        self._values: Dict[str, dict] = {}
        if cache_path and cache_path.is_file():
            try:
                data = json.loads(cache_path.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    self._values = data
            except (OSError, ValueError):
                self._values = {}

    def hash_file(self, path: Path, algorithm: str = "sha256") -> str:
        stat = path.stat()
        key = str(path.resolve())
        cached = self._values.get(key, {})
        if cached.get("size") == stat.st_size and cached.get("mtime_ns") == stat.st_mtime_ns:
            value = cached.get(algorithm)
            if isinstance(value, str):
                return value

        digest = hashlib.new(algorithm)
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
        value = digest.hexdigest()
        self._values[key] = {
            "size": stat.st_size,
            "mtime_ns": stat.st_mtime_ns,
            algorithm: value,
        }
        return value

    def save(self) -> None:
        if not self.cache_path:
            return
        self.cache_path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.cache_path.with_suffix(self.cache_path.suffix + ".tmp")
        temporary.write_text(
            json.dumps(self._values, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        temporary.replace(self.cache_path)
