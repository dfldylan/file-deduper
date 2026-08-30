from dataclasses import dataclass
from pathlib import Path
from typing import Optional


@dataclass
class FileRecord:
    path: Path
    size: int
    extension: str


@dataclass
class Result:
    source: Path
    size: int
    extension: str
    duplicate_of: Optional[Path]
    action: str
    error: str = ""
    item_type: str = "file"
