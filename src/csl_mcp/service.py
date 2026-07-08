import json
import sqlite3
from pathlib import Path
from typing import Any

from .database import connect, init_db, row_to_paper


def ok(data: Any) -> dict[str, Any]:
    return {"ok": True, "data": data, "error": None}


def fail(code: str, message: str) -> dict[str, Any]:
    return {"ok": False, "data": None, "error": {"code": code, "message": message}}


class PaperService:
    def __init__(self, db_path: Path):
        self.db_path = db_path

    def _connect(self) -> sqlite3.Connection:
        conn = connect(self.db_path)
        init_db(conn)
        return conn

    def get_paper(self, paper_id: str) -> dict[str, Any]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM papers WHERE id = ?", (paper_id,)).fetchone()
        if row is None:
            return fail("PAPER_NOT_FOUND", f"Paper not found: {paper_id}")
        return ok(row_to_paper(row))

    def list_categories(self) -> dict[str, Any]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT category AS name, COUNT(*) AS count
                FROM papers
                WHERE category != ''
                GROUP BY category
                ORDER BY count DESC, category ASC
                """
            ).fetchall()
        return ok([dict(row) for row in rows])

    def list_disciplines(self, category: str | None = None) -> dict[str, Any]:
        params: list[Any] = []
        where = "discipline != ''"
        if category:
            where += " AND category = ?"
            params.append(category)

        with self._connect() as conn:
            rows = conn.execute(
                f"""
                SELECT discipline AS name, COUNT(*) AS count
                FROM papers
                WHERE {where}
                GROUP BY discipline
                ORDER BY count DESC, discipline ASC
                """,
                params,
            ).fetchall()
        return ok([dict(row) for row in rows])

    def search_papers(
        self,
        query: str,
        limit: int = 10,
        category: str | None = None,
        discipline: str | None = None,
    ) -> dict[str, Any]:
        limit = max(1, min(limit, 50))
        params: list[Any] = []
        where_parts: list[str] = []

        if query.strip():
            where_parts.append("papers_fts MATCH ?")
            params.append(query.strip())
        if category:
            where_parts.append("papers.category = ?")
            params.append(category)
        if discipline:
            where_parts.append("papers.discipline = ?")
            params.append(discipline)

        where = " AND ".join(where_parts) if where_parts else "1 = 1"
        params.append(limit)

        sql = f"""
            SELECT papers.*
            FROM papers_fts
            JOIN papers ON papers.rowid = papers_fts.rowid
            WHERE {where}
            LIMIT ?
        """

        try:
            with self._connect() as conn:
                rows = conn.execute(sql, params).fetchall()
        except sqlite3.OperationalError:
            return self._fallback_search(query, limit, category, discipline)

        return ok({"total": len(rows), "papers": [row_to_paper(row) for row in rows]})

    def _fallback_search(
        self,
        query: str,
        limit: int,
        category: str | None,
        discipline: str | None,
    ) -> dict[str, Any]:
        params: list[Any] = []
        where_parts = ["(title LIKE ? OR abstract LIKE ? OR keywords LIKE ?)"]
        like = f"%{query}%"
        params.extend([like, like, like])
        if category:
            where_parts.append("category = ?")
            params.append(category)
        if discipline:
            where_parts.append("discipline = ?")
            params.append(discipline)
        params.append(limit)

        with self._connect() as conn:
            rows = conn.execute(
                f"SELECT * FROM papers WHERE {' AND '.join(where_parts)} LIMIT ?",
                params,
            ).fetchall()
        return ok({"total": len(rows), "papers": [row_to_paper(row) for row in rows]})

    def dataset_statistics(self) -> dict[str, Any]:
        with self._connect() as conn:
            total = conn.execute("SELECT COUNT(*) AS count FROM papers").fetchone()["count"]
            categories = conn.execute("SELECT COUNT(DISTINCT category) AS count FROM papers WHERE category != ''").fetchone()["count"]
            disciplines = conn.execute("SELECT COUNT(DISTINCT discipline) AS count FROM papers WHERE discipline != ''").fetchone()["count"]
        return ok({"papers": total, "categories": categories, "disciplines": disciplines})
