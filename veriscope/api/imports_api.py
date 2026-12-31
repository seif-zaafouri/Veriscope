"""Opt-in API for a corpus shared by Celery workers and review requests."""

from fastapi import APIRouter, HTTPException, Query
from kombu.exceptions import OperationalError as BrokerError
from sqlalchemy.exc import IntegrityError

from veriscope.ingestion import catalog
from veriscope.ingestion.jobs import ingest

router = APIRouter()


def submit(name, content):
    try:
        job = catalog.stage(name, content)
    except IntegrityError as exc:
        raise HTTPException(
            409, "This filename already identifies another document."
        ) from exc
    if job["state"] == "queued":
        try:
            ingest.delay(job["digest"])
        except BrokerError as exc:
            catalog.mark_failed(job["digest"])
            raise HTTPException(
                503, "Queue unavailable. Resubmit the same file."
            ) from exc
    return job


@router.get("/imports/search")
def search(q: str = Query(min_length=2, max_length=500), dense: bool = False):
    try:
        return catalog.search(q, dense=dense, k=5)
    except ValueError as exc:
        raise HTTPException(422, "Dense search is disabled.") from exc


@router.get("/imports/{digest}")
def progress(digest: str):
    with catalog.database().connect() as conn:
        job = catalog.status(digest, conn)
    if not job:
        raise HTTPException(404, "Unknown import.")
    return job
