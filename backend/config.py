
import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = Path(
    os.environ.get(
        "DOCUMIND_DATA_DIR",
        str(PROJECT_ROOT / "data")
    )
)

UPLOAD_DIR = DATA_DIR / "uploads"
INDEX_DIR = DATA_DIR / "indexes"
DATABASE_PATH = DATA_DIR / "documents.sqlite3"

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
INDEX_DIR.mkdir(parents=True, exist_ok=True)
