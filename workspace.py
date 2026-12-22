"""Local research routes. Never accept a path or a provider URL from the browser."""
from functools import lru_cache
from pathlib import Path
from threading import Lock
from typing import Literal
import os

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import create_engine
from sqlalchemy.exc import SQLAlchemyError

from experiments.tables.index import Paper, decode
from experiments.extraction.qm9 import Measurement
from experiments.extraction.store import save

router = APIRouter()
folder = Path(os.getenv("PAPERTRACE_PAPERS", Path(__file__).parent / "papers"))
pdf_lock = Lock()
demo = ("2011.14115.pdf", "2102.09844.pdf")


def files():
    return {p.name: p for p in folder.glob("*.pdf") if p.is_file() and not p.is_symlink()}


def resolve(name):
    path = files().get(name)
    if not path:
        raise HTTPException(404, "Document introuvable.")
    return path


@router.get("/library")
def library():
    papers = sorted(files())
    return dict(files=papers, comparison=all(name in papers for name in demo),
                provider="GGUF" if os.getenv("PAPERTRACE_GGUF") else "Ollama")


@router.get("/paper")
def pdf(file: str):
    return FileResponse(resolve(file), media_type="application/pdf")


@lru_cache(maxsize=4)
def table_index(path, revision):
    with pdf_lock:
        return Paper(decode(path))


@router.get("/tables")
def tables(file: str, q: str = Query(min_length=2, max_length=500)):
    path = resolve(file)
    try:
        index = table_index(path, path.stat().st_mtime_ns)
        pages, hits = index.search(q)
    except (ValueError, OSError, RuntimeError) as exc:
        raise HTTPException(422, "PDF illisible ou sans texte exploitable.") from exc
    return dict(file=file, tables=hits[:3], pages=pages[:3])


class Comparison(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    left: str = Field(min_length=1, max_length=60)
    right: str = Field(min_length=1, max_length=60)
    target: Literal["U", "U0"] = "U0"
    goal: Literal["reported", "matched"] = "matched"
    tables: int = Field(default=2, ge=1, le=2)


@lru_cache(maxsize=1)
def database():
    default = "sqlite:///" + str(Path.home() / ".papertrace-evidence.sqlite")
    return create_engine(os.getenv("PAPERTRACE_DATABASE_URL", default), pool_pre_ping=True)


@router.post("/compare")
def compare(request: Comparison):
    from experiments.agent.workflow import build, read_pages
    if request.left.casefold() == request.right.casefold():
        raise HTTPException(422, "Choisis deux architectures différentes.")
    for name in demo:
        resolve(name)
    try:
        with pdf_lock:
            pages, digests = read_pages(folder)
    except (ValueError, OSError, RuntimeError) as exc:
        raise HTTPException(422, "Vérifie les deux versions des PDF QM9.") from exc
    state = build(pages, digests, None).invoke({"request": request.model_dump()},
                                               {"max_concurrency": 2})
    response = {k: state[k] for k in ("result", "visited", "observations", "errors")}
    if state["result"].get("reason") == "invalid citation":
        response["observations"] = []
    rows = [Measurement.model_validate(m) for obs in response["observations"] for m in obs["rows"]]
    response["saved"] = False
    if rows:
        try:
            save(database(), rows)
            response["saved"] = True
        except SQLAlchemyError:
            response["errors"].append("Enregistrement indisponible")
    return response
