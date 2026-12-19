"""Load typed PostgreSQL facts and export repeatable analytical views."""

import os
from io import BytesIO
from pathlib import Path
import psycopg
import pandas as pd

OUT = Path("data/reporting")
FACTS = ["supply", "market", "national", "operations", "versions", "hourly"]
VIEWS = [
    "history",
    "audit",
    "exceptions",
    "dispatch",
    "comparison",
    "monthly",
    "western",
    "grid",
]


def build():
    """Scope every object to a single session, using local PostgreSQL by default."""
    uri = os.getenv("DATABASE_URL")
    if not uri:
        import pgserver

        path = Path("data/raw/pg")
        path.parent.mkdir(parents=True, exist_ok=True)
        server = pgserver.get_server(path)
        uri = server.get_uri()
    OUT.mkdir(parents=True, exist_ok=True)
    with psycopg.connect(uri) as conn:
        print(conn.execute("SHOW server_version").fetchone()[0])
        conn.execute(Path("sql/model.sql").read_text())
        for table in FACTS:
            # Stream typed CSV directly to the server over the client session.
            with conn.cursor().copy(
                f"COPY {table} FROM STDIN WITH (FORMAT CSV, HEADER MATCH)"
            ) as stream:
                stream.write(Path(f"data/processed/{table}.csv").read_bytes())
        conn.execute(Path("sql/analysis.sql").read_text())
        holds = conn.execute(
            "SELECT * FROM exceptions WHERE disposition='hold'"
        ).fetchall()
        if holds:
            raise ValueError(holds[:8])
        outputs = {}
        for table in VIEWS:
            # Use a stable ordering for transparent snapshot comparisons.
            order = {"history": "1,2,4", "exceptions": "1,2,3", "dispatch": "1,2"}.get(
                table, "1,2"
            )
            with conn.cursor().copy(
                f"COPY (SELECT * FROM {table} ORDER BY {order}) TO STDOUT WITH CSV HEADER"
            ) as stream:
                outputs[table] = b"".join(bytes(chunk) for chunk in stream)
        # Check independently computed state totals against SQL before publishing.
        facts = pd.read_csv("data/processed/operations.csv")
        computed = facts.groupby("state").net_p.sum().sort_index()
        reported = (
            pd.read_csv(BytesIO(outputs["comparison"]))
            .set_index("state")
            .net.sort_index()
        )
        if not computed.eq((reported * 100).round()).all():
            raise ValueError("Python / SQL variance")
        # Publish only after the independent financial control has passed.
        for table, payload in outputs.items():
            (OUT / f"{table}.csv").write_bytes(payload)


if __name__ == "__main__":
    build()
