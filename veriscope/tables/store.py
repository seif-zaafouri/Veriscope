from sqlalchemy import JSON, Column, MetaData, Numeric, String, Table, select

from veriscope.tables.qm9 import Measurement

metadata = MetaData()
results = Table("papertrace_measurements", metadata,
                Column("digest", String(64), primary_key=True),
                Column("location", String, primary_key=True),
                Column("architecture", String, primary_key=True),
                Column("target", String, primary_key=True),
                Column("mae_mev", Numeric, nullable=False),
                Column("evidence", JSON, nullable=False))


def save(engine, measurements):
    if engine.dialect.name == "postgresql":
        from sqlalchemy.dialects.postgresql import insert
    elif engine.dialect.name == "sqlite":
        from sqlalchemy.dialects.sqlite import insert
    else:
        raise ValueError("Use PostgreSQL or SQLite")
    metadata.create_all(engine)
    with engine.begin() as conn:
        for m in measurements:
            stmt = insert(results).values(
                digest=m.source.digest, location=f"{m.source.page}/{m.source.table}",
                architecture=m.architecture, target=m.target, mae_mev=m.mev,
                evidence=m.model_dump(mode="json"))
            conn.execute(stmt.on_conflict_do_update(
                index_elements=list(results.primary_key),
                set_={"mae_mev": stmt.excluded.mae_mev, "evidence": stmt.excluded.evidence}))


def load(engine, digests):
    query = select(results.c.evidence).where(results.c.digest.in_(digests))
    with engine.connect() as conn:
        return [Measurement.model_validate(row) for row in conn.scalars(query)]
