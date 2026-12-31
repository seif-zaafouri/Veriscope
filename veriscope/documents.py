"""Resolve names only within the local, non-symlink PDF library."""
from pathlib import Path
from threading import Lock

from fastapi import HTTPException

from veriscope.config import setting

folder = Path(setting("PAPERS", Path.cwd() / "papers"))
pdf_lock = Lock()


def files():
    return {p.name: p for p in folder.glob("*.pdf") if p.is_file() and not p.is_symlink()}


def resolve(name):
    path = files().get(name)
    if not path:
        raise HTTPException(404, "Document not found.")
    return path
