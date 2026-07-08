import os
from pathlib import Path

DEFAULT_DB_PATH = Path(__file__).resolve().parents[2] / "data" / "csl.sqlite"


def get_db_path() -> Path:
    return Path(os.getenv("CSL_DB_PATH", DEFAULT_DB_PATH)).expanduser().resolve()
