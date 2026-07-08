import json
import sqlite3
from pathlib import Path
from typing import Any

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS papers (
  id TEXT PRIMARY KEY,
  title TEXT NOT NULL,
  abstract TEXT DEFAULT '',
  keywords TEXT DEFAULT '[]',
  category TEXT DEFAULT '',
  discipline TEXT DEFAULT '',
  source TEXT DEFAULT 'CSL'
);

CREATE VIRTUAL TABLE IF NOT EXISTS papers_fts USING fts5(
  title,
  abstract,
  keywords,
  category,
  discipline,
  content='papers',
  content_rowid='rowid'
);

CREATE TRIGGER IF NOT EXISTS papers_ai AFTER INSERT ON papers BEGIN
  INSERT INTO papers_fts(rowid, title, abstract, keywords, category, discipline)
  VALUES (new.rowid, new.title, new.abstract, new.keywords, new.category, new.discipline);
END;

CREATE TRIGGER IF NOT EXISTS papers_ad AFTER DELETE ON papers BEGIN
  INSERT INTO papers_fts(papers_fts, rowid, title, abstract, keywords, category, discipline)
  VALUES('delete', old.rowid, old.title, old.abstract, old.keywords, old.category, old.discipline);
END;

CREATE TRIGGER IF NOT EXISTS papers_au AFTER UPDATE ON papers BEGIN
  INSERT INTO papers_fts(papers_fts, rowid, title, abstract, keywords, category, discipline)
  VALUES('delete', old.rowid, old.title, old.abstract, old.keywords, old.category, old.discipline);
  INSERT INTO papers_fts(rowid, title, abstract, keywords, category, discipline)
  VALUES (new.rowid, new.title, new.abstract, new.keywords, new.category, new.discipline);
END;

CREATE INDEX IF NOT EXISTS idx_papers_category ON papers(category);
CREATE INDEX IF NOT EXISTS idx_papers_discipline ON papers(discipline);
"""


def connect(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA_SQL)
    conn.commit()


def parse_keywords(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    text = str(value).strip()
    if not text:
        return []
    for sep in ["_", "，", ",", "；", ";"]:
        if sep in text:
            return [item.strip() for item in text.split(sep) if item.strip()]
    return [text]


def row_to_paper(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "title": row["title"],
        "abstract": row["abstract"],
        "keywords": json.loads(row["keywords"] or "[]"),
        "category": row["category"],
        "discipline": row["discipline"],
        "source": row["source"],
    }
