"""Portable local backup for K2VORA ministry data and generated portal files."""
from __future__ import annotations
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from datetime import datetime


def create_backup(data_directory: str | Path, destination: str | Path) -> str:
    root = Path(data_directory).resolve()
    target = Path(destination).resolve()
    if not root.is_dir():
        raise FileNotFoundError(root)
    target.parent.mkdir(parents=True, exist_ok=True)
    included = []
    for path in root.rglob("*"):
        if not path.is_file() or path.resolve() == target:
            continue
        if any(part.lower() in {"backups", "__pycache__"} for part in path.relative_to(root).parts):
            continue
        included.append(path)
    if not included:
        raise ValueError("No K2VORA data files were found to back up.")
    with ZipFile(target, "w", ZIP_DEFLATED) as archive:
        for path in included:
            archive.write(path, path.relative_to(root).as_posix())
    return str(target)
