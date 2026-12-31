"""Shared, append-only corpus. The broker carries a digest, never PDF bytes."""

from functools import lru_cache
from hashlib import sha256
from io import BytesIO

from pypdf import PdfReader
from sqlalchemy import create_engine, text

from veriscope.config import required, setting
from veriscope.retrieval.index import model
from veriscope.tables.index import extract
from veriscope.tables.measurements import read_cells
from veriscope.verification import claims

SCHEMA = (
    "CREATE EXTENSION IF NOT EXISTS vector",
    """CREATE TABLE IF NOT EXISTS imports (
        digest text PRIMARY KEY, filename text UNIQUE NOT NULL,
        state text NOT NULL CHECK (state IN ('queued','ready','invalid','failed')),
        payload bytea, created_at timestamptz NOT NULL DEFAULT now())""",
    """CREATE TABLE IF NOT EXISTS passages (
        digest text REFERENCES imports ON DELETE CASCADE,
        page integer, part integer, body text NOT NULL, embedding vector,
        PRIMARY KEY (digest, page, part))""",
    """CREATE INDEX IF NOT EXISTS passage_terms ON passages
       USING gin(to_tsvector('simple', body))""",
)


@lru_cache(maxsize=1)
def database():
    return create_engine(required("DATABASE_URL"), pool_pre_ping=True)


def initialize():
    with database().begin() as conn:
        for stmt in SCHEMA:
            conn.execute(text(stmt))


def stage(filename, payload):
    digest = sha256(payload).hexdigest()
    with database().begin() as conn:
        conn.execute(
            text("""INSERT INTO imports(digest,filename,state,payload)
            VALUES (:digest,:name,'queued',:data) ON CONFLICT (digest) DO NOTHING"""),
            dict(digest=digest, name=filename, data=payload),
        )
        conn.execute(
            text(
                "UPDATE imports SET state='queued' WHERE digest=:d AND state='failed'"
            ),
            dict(d=digest),
        )
        return status(digest, conn)


def status(digest, conn):
    row = (
        conn.execute(
            text("SELECT digest, filename, state FROM imports WHERE digest=:d"),
            dict(d=digest),
        )
        .mappings()
        .first()
    )
    return dict(row) if row else None


def chunks(payload):
    reader = PdfReader(BytesIO(payload))
    if reader.is_encrypted or not 1 <= len(reader.pages) <= 300:
        raise ValueError("Unreadable document")
    for page, source in enumerate(reader.pages, 1):
        body = source.extract_text().replace("\0", "").strip()
        # Keep line breaks so the table reader can reconstruct rows.
        for start in range(0, len(body), 1200):
            yield dict(page=page, part=start // 1200, body=body[start : start + 1200])


def encode(texts):
    root = setting("MODELS")
    if not root:
        return [None] * len(texts)
    vectors = model(root, "sentence-transformers").embed(texts)
    return [str(v.tolist()) for v in vectors]


def index_document(digest):
    # A duplicate delivery waits for this document only. Readers never see half an import.
    with database().begin() as conn:
        data = conn.scalar(
            text("""SELECT payload FROM imports
            WHERE digest=:d AND state='queued' FOR UPDATE"""),
            dict(d=digest),
        )
        if data is None:
            return
        try:
            rows = list(chunks(data))
        except Exception:
            # Parser errors can include document contents. Don't send them to Redis.
            rows = []
        if rows:
            for row, vector in zip(
                rows, encode([r["body"] for r in rows]), strict=True
            ):
                row.update(digest=digest, vector=vector)
            conn.execute(
                text("""INSERT INTO passages(digest,page,part,body,embedding)
                VALUES (:digest,:page,:part,:body,CAST(:vector AS vector))"""),
                rows,
            )
        conn.execute(
            text("UPDATE imports SET state=:s, payload=NULL WHERE digest=:d"),
            dict(d=digest, s="ready" if rows else "invalid"),
        )


def mark_failed(digest):
    with database().begin() as conn:
        conn.execute(
            text(
                "UPDATE imports SET state='failed' WHERE digest=:d AND state='queued'"
            ),
            dict(d=digest),
        )


def search(query, dense=False, k=3):
    if dense:
        rank = "embedding <=> CAST(:q AS vector)"
        where = "embedding IS NOT NULL"
        query = encode([query])[0]
        if query is None:
            raise ValueError("Dense search requires VERISCOPE_MODELS")
    else:
        terms = "to_tsvector('simple',body)"
        q = "websearch_to_tsquery('simple',:q)"
        rank = f"-ts_rank({terms},{q})"
        where = f"{terms} @@ {q}"
    with database().connect() as conn:
        rows = conn.execute(
            text(f"""SELECT filename AS file,page,body AS text
            FROM passages JOIN imports USING(digest)
            WHERE {where} ORDER BY {rank}, filename,page,part LIMIT :k"""),
            dict(q=query, k=k),
        )
        return [dict(row) for row in rows.mappings()]


def load_page(file, page):
    with database().connect() as conn:
        body = conn.scalar(
            text("""SELECT string_agg(body,'' ORDER BY part)
            FROM passages JOIN imports USING(digest) WHERE filename=:f AND page=:p"""),
            dict(f=file, p=page),
        )
    if body is None:
        raise KeyError(file)
    cells = [
        c
        for t, lines in extract({page: body}, with_lines=True)
        for c in read_cells(file, t, lines)
    ]
    return claims.Page(file, page, body, cells)


if __name__ == "__main__":
    initialize()
