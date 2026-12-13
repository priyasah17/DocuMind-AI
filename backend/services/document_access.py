
import sqlite3
import time
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATABASE_PATH = PROJECT_ROOT / "data" / "documents.sqlite3"

DOCUMENT_TTL_SECONDS = 2 * 60 * 60


def get_connection():
    """Create a database connection."""

    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(
        DATABASE_PATH,
        timeout=30,
    )
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA busy_timeout = 30000")

    return connection


def initialize_database():
    """Create the document ownership table."""

    with get_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS document_ownership (
                document_id TEXT PRIMARY KEY,
                session_id TEXT NOT NULL,
                filename TEXT NOT NULL,
                created_at INTEGER NOT NULL,
                expires_at INTEGER NOT NULL
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_document_session
            ON document_ownership(session_id)
        """)


def register_document(
    document_id: str,
    session_id: str,
    filename: str,
) -> None:
    """Register a document under its visitor's session."""

    now = int(time.time())

    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO document_ownership (
                document_id,
                session_id,
                filename,
                created_at,
                expires_at
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                document_id,
                session_id,
                filename,
                now,
                now + DOCUMENT_TTL_SECONDS,
            ),
        )


def verify_document_access(
    document_id: str,
    session_id: str,
) -> bool:
    """Verify ownership and document expiry."""

    now = int(time.time())

    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT 1
            FROM document_ownership
            WHERE document_id = ?
              AND session_id = ?
              AND expires_at > ?
            """,
            (document_id, session_id, now),
        ).fetchone()

    return row is not None


def get_session_documents(session_id: str) -> list[dict]:
    """List only active documents belonging to a visitor."""

    now = int(time.time())

    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT document_id, filename, expires_at
            FROM document_ownership
            WHERE session_id = ?
              AND expires_at > ?
            ORDER BY created_at DESC
            """,
            (session_id, now),
        ).fetchall()

    return [dict(row) for row in rows]


def remove_document_metadata(document_id: str) -> None:
    """Remove a document's ownership record."""

    with get_connection() as connection:
        connection.execute(
            """
            DELETE FROM document_ownership
            WHERE document_id = ?
            """,
            (document_id,),
        )


def get_expired_documents() -> list[str]:
    """Return document IDs whose retention period has ended."""

    now = int(time.time())

    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT document_id
            FROM document_ownership
            WHERE expires_at <= ?
            """,
            (now,),
        ).fetchall()

    return [row["document_id"] for row in rows]


initialize_database()
