"""Local, page-aware PDF retrieval with optional Ollama synthesis."""
from io import BytesIO
from pathlib import Path
import re
from threading import BoundedSemaphore, Lock
from typing import Literal

from fastapi import FastAPI, HTTPException, Query, Request, Response
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
import httpx
from pydantic import BaseModel, ConfigDict, Field
from pypdf import PdfReader
from starlette.concurrency import run_in_threadpool
from starlette.middleware.trustedhost import TrustedHostMiddleware

from veriscope.agents import chat, inference, repair, research, reviewer
from veriscope.agents.telemetry import runs
from veriscope import documents
from veriscope.api import workspace
from veriscope.api.operations import Measure, metrics
from veriscope.config import setting
from veriscope.retrieval.index import Unavailable, configured
from veriscope.retrieval.library import Index, pages
from veriscope.verification import claims

ROOT = Path(__file__).resolve().parents[1] / "frontend"
app = FastAPI(title="Veriscope")
app.include_router(workspace.router)
app.add_middleware(Measure)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"])


@app.exception_handler(Unavailable)
async def unavailable(request: Request, exc: Unavailable):
    return JSONResponse({"detail": str(exc)}, status_code=503)


warnings = []
index = Index(pages(documents.folder, warnings))


@app.get("/")
def home():
    return FileResponse(ROOT / "index.html")


@app.get("/status")
def status():
    return dict(chunks=len(index.rows), warnings=warnings, models=configured())


@app.get("/metrics")
def counters():
    return dict(http=metrics.snapshot(), reviews=runs.snapshot(), search_cache=index.cached_search.cache_info()._asdict())


Mode = Literal["words", "chars", "fusion", "bm25", "dense", "hybrid", "rerank",
               "specter", "specter_hybrid", "specter_rerank"]


@app.get("/search")
def search(q: str = Query(min_length=2, max_length=500),
           mode: Mode = "fusion",
           k: int = Query(5, ge=1, le=10)):
    return index.search(q, mode, k)


@app.post("/answer")
def answer(q: str = Query(min_length=2, max_length=500), mode: Mode = "fusion"):
    hits = index.search(q, mode)
    if not hits:
        return dict(answer="No passages found.", hits=[])
    return dict(answer=inference.answer(q, hits), hits=hits)


@app.get("/reader.css", include_in_schema=False)
def stylesheet():
    return FileResponse(ROOT / "reader.css", media_type="text/css")


@app.get("/workspace.js", include_in_schema=False)
def script():
    return FileResponse(ROOT / "workspace.js", media_type="text/javascript")


import_lock = Lock()
import_slots = BoundedSemaphore(2)
MAX_BYTES = 24 * 1024 * 1024


def add_document(name, content):
    global index, warnings
    if not content.startswith(b"%PDF-"):
        raise HTTPException(422, "Expected a PDF file.")
    try:
        reader = PdfReader(BytesIO(content))
        if reader.is_encrypted or not 1 <= len(reader.pages) <= 300:
            raise ValueError()
        texts = [" ".join((page.extract_text() or "").split()) for page in reader.pages]
    except Exception as exc:
        raise HTTPException(422, "Unreadable, password-protected or longer than 300 pages.") from exc
    if not any(re.search(r"\w\w", text) for text in texts):
        raise HTTPException(422, "No readable text. Run OCR before importing.")
    with import_lock:
        try:
            documents.folder.mkdir(exist_ok=True, parents=True)
            for path in documents.files().values():
                if path.name.casefold() == name.casefold() or (
                    path.stat().st_size == len(content) and path.read_bytes() == content
                ):
                    raise HTTPException(409, f"File exists or name reserved by {path.name}.")
            notices = []
            rows = list(pages(documents.folder, notices))
            for number, text in enumerate(texts, 1):
                if text:
                    rows.append((name, number, text))
                else:
                    notices.append(f"{name} p.{number} — no text found, OCR required")
            rebuilt = Index(rows)
            target = documents.folder / name
            with target.open("xb") as stream:
                try:
                    stream.write(content)
                    stream.flush()
                except OSError:
                    target.unlink(missing_ok=True)
                    raise
            index, warnings = rebuilt, notices
        except FileExistsError as exc:
            raise HTTPException(409, "Filename already in use.") from exc
        except OSError as exc:
            raise HTTPException(503, "Cannot write to the library folder.") from exc
    return {"file": name, "pages": len(texts)}


@app.post("/library", status_code=201)
async def upload(request: Request, file: str = Query(max_length=150)):
    return await receive_pdf(request, file, add_document)


if setting("BROKER"):
    from veriscope.api import imports_api
    app.include_router(imports_api.router)

    @app.post("/imports", status_code=202)
    async def enqueue(request: Request, file: str = Query(max_length=150)):
        return await receive_pdf(request, file, imports_api.submit)


async def receive_pdf(request, file, handler):
    if request.headers.get("content-type") != "application/pdf":
        raise HTTPException(415, "PDF required.")
    if not re.fullmatch(r"[\w(][\w .()+,\-]*\.pdf", file):
        raise HTTPException(422, "Rename the file using a simple name such as paper.pdf.")
    if not import_slots.acquire(blocking=False):
        raise HTTPException(429, "Two imports are already running.", headers={"Retry-After":"3"})
    try:
        content = bytearray()
        async for part in request.stream():
            if len(content) + len(part) > MAX_BYTES:
                raise HTTPException(413, "Maximum size is 24 MiB.")
            content.extend(part)
        if not content.startswith(b"%PDF-"):
            raise HTTPException(422, "PDF required.")
        return await run_in_threadpool(handler, file, bytes(content))
    finally:
        import_slots.release()


@app.get("/page")
def page_image(file: str, page: int = Query(ge=1)):
    import pypdfium2 as pdfium
    path = documents.resolve(file)
    try:
        with documents.pdf_lock, pdfium.PdfDocument(path) as doc:
            if page > len(doc):
                raise HTTPException(404, "Page not found.")
            source = doc[page - 1]
            scale = 2000 / max(source.get_size())
            image = source.render(scale=scale).to_pil()
            buffer = BytesIO()
            image.save(buffer, format="PNG")
            return Response(buffer.getvalue(), media_type="image/png",
                            headers={"X-Pages": str(len(doc)), "Cache-Control": "no-store"})
    except (ValueError, RuntimeError, OSError, ZeroDivisionError, pdfium.PdfiumError) as exc:
        raise HTTPException(422, "Could not read page.") from exc


@app.get("/providers")
def available_providers():
    return chat.providers()


def selected_model(body):
    if body.provider in chat.REMOTE and not body.allow_external:
        raise HTTPException(403, "Confirm sharing excerpts with the provider.")
    model = chat.providers().get(body.provider)
    if not model:
        raise HTTPException(422, "Model not configured.")
    return model


@app.post("/chat")
def converse(body: chat.Request, mode: Mode = "fusion"):
    model = selected_model(body)
    query = body.question
    if body.history:
        query += " " + body.history[-1].question[:180]
    hits = index.search(query, mode, 3 if body.provider == "gguf" else 5)
    return StreamingResponse(chat.stream(body, model, hits), media_type="application/x-ndjson",
                             headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"})


@app.post("/research")
def investigate(body: chat.Request, mode: Mode = "bm25", budget: int = Query(5, ge=1, le=5),
                synthesize: bool = False, correct: bool = False):
    if correct and (not synthesize or body.provider in chat.REMOTE):
        raise HTTPException(422, "Retries require a local model.")
    model = selected_model(body) if synthesize else None
    limit = 3 if model and body.provider == "gguf" else 5
    snapshot = index
    state = research.run(snapshot, body.question, mode, budget, limit)
    stream = repair.events(snapshot, state, body, model) if correct else research.events(state, body, model)
    return StreamingResponse(stream, media_type="application/x-ndjson",
                             headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"})


class CheckClaim(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    text: str = Field(min_length=2,max_length=500)
    file: str = Field(min_length=1,max_length=255)
    page: int = Field(ge=1)
    table: str = Field(min_length=1,max_length=30)


@app.post("/verify")
def verify_statement(body: CheckClaim):
    try:
        page = claims.load_page(body.file,body.page,body.table)
    except (ValueError, OSError, RuntimeError, claims.pdfium.PdfiumError) as exc:
        raise HTTPException(422,"Unreadable PDF.") from exc
    if not page.cells:
        raise HTTPException(422,"No measurements found in this table.")
    if "[" in body.text or "]" in body.text:
        raise HTTPException(422,"The reference is added automatically.")
    statement = body.text.rstrip(".!?").strip()+" [1]"
    if len(list(claims.split(statement))) != 1:
        raise HTTPException(422,"Enter a single claim.")
    return claims.verify(statement, {1:page})[0]


class ReviewRequest(reviewer.Arguments):
    question: str = Field(min_length=2, max_length=500)


@app.post("/review")
def review_document(body: ReviewRequest, corpus: Literal["local", "imports"] = "local"):
    snapshot = index
    review = reviewer.Review(lambda q: snapshot.search(q,"bm25",3), claims.load_page)
    if corpus == "imports":
        if not setting("BROKER"):
            raise HTTPException(409, "Shared imports are disabled.")
        from veriscope.ingestion import catalog
        review = reviewer.Review(catalog.search, catalog.load_page)
    try:
        return reviewer.run(body.question, review)
    except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
        raise HTTPException(502, "Check the local Ollama server and tool-capable model.") from exc
