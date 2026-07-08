import json
import sqlite3
from pathlib import Path
from typing import Any

from .database import init_db, parse_keywords

TITLE_KEYS = ("title", "标题")
ABSTRACT_KEYS = ("abstract", "摘要", "text_a")
KEYWORDS_KEYS = ("keywords", "keyword", "关键词")
CATEGORY_KEYS = ("category", "门类")
DISCIPLINE_KEYS = ("discipline", "学科")


def first_value(record: dict[str, Any], keys: tuple[str, ...], default: str = "") -> Any:
    for key in keys:
        if key in record and record[key] is not None:
            return record[key]
    return default


def normalize_record(record: dict[str, Any], index: int) -> dict[str, Any] | None:
    prompt = str(record.get("prompt", "")).strip()
    text_a = str(record.get("text_a", "")).strip()
    text_b = str(record.get("text_b", "")).strip()

    title = str(first_value(record, TITLE_KEYS)).strip()
    abstract = str(first_value(record, ABSTRACT_KEYS)).strip()
    keywords = parse_keywords(first_value(record, KEYWORDS_KEYS, []))
    category = str(first_value(record, CATEGORY_KEYS)).strip()
    discipline = str(first_value(record, DISCIPLINE_KEYS)).strip()

    if prompt == "to title" and text_a and text_b:
        abstract = text_a
        title = text_b
    elif prompt == "to keywords" and text_a and text_b:
        abstract = text_a
        keywords = parse_keywords(text_b)
    elif prompt == "to category" and text_a and text_b:
        title = text_a
        category = text_b
    elif prompt == "to discipline" and text_a and text_b:
        abstract = text_a
        discipline = text_b

    if not title and not abstract:
        return None
    if not title:
        title = abstract[:80]

    paper_id = str(record.get("id") or record.get("paper_id") or f"csl_{index:08d}")
    return {
        "id": paper_id,
        "title": title,
        "abstract": abstract,
        "keywords": json.dumps(keywords, ensure_ascii=False),
        "category": category,
        "discipline": discipline,
        "source": "CSL",
    }


def iter_jsonl(path: Path):
    with path.open("r", encoding="utf-8") as file:
        for line in file:
            line = line.strip()
            if line:
                yield json.loads(line)


def iter_tsv(path: Path):
    with path.open("r", encoding="utf-8") as file:
        for line in file:
            parts = line.rstrip("\n").split("\t")
            if len(parts) >= 3:
                yield {"prompt": parts[0], "text_a": parts[1], "text_b": parts[2]}
            elif len(parts) == 2:
                yield {"text_a": parts[0], "text_b": parts[1]}


def iter_records(input_path: Path):
    if input_path.is_dir():
        for pattern in ("*.jsonl", "*.json", "*.tsv"):
            for child in sorted(input_path.rglob(pattern)):
                yield from iter_records(child)
        return

    suffix = input_path.suffix.lower()
    if suffix == ".jsonl":
        yield from iter_jsonl(input_path)
    elif suffix == ".json":
        data = json.loads(input_path.read_text(encoding="utf-8"))
        if isinstance(data, list):
            yield from data
        else:
            yield data
    elif suffix == ".tsv":
        yield from iter_tsv(input_path)
    else:
        raise ValueError(f"Unsupported input file: {input_path}")


def ingest(input_path: Path, db_path: Path) -> int:
    conn = sqlite3.connect(db_path)
    try:
        init_db(conn)
        count = 0
        for index, record in enumerate(iter_records(input_path), start=1):
            normalized = normalize_record(record, index)
            if not normalized:
                continue
            conn.execute(
                """
                INSERT OR REPLACE INTO papers(id, title, abstract, keywords, category, discipline, source)
                VALUES(:id, :title, :abstract, :keywords, :category, :discipline, :source)
                """,
                normalized,
            )
            count += 1
        conn.commit()
        return count
    finally:
        conn.close()


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description="Import CSL data into SQLite.")
    parser.add_argument("input", help="CSL json/jsonl/tsv file or directory")
    parser.add_argument("--db", default="data/csl.sqlite", help="SQLite database path")
    args = parser.parse_args()

    count = ingest(Path(args.input), Path(args.db))
    print(f"Imported {count} records into {args.db}")


if __name__ == "__main__":
    main()
