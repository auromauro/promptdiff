"""SQLite backed history for prompt revisions and comparisons."""

import hashlib
import sqlite3
from datetime import datetime, timezone

SCHEMA = """
CREATE TABLE IF NOT EXISTS revisions (
    sha TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    body TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS comparisons (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    base_sha TEXT NOT NULL,
    head_sha TEXT NOT NULL,
    added INTEGER NOT NULL,
    removed INTEGER NOT NULL,
    dropped INTEGER NOT NULL,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS revisions_name ON revisions (name, created_at);
"""


def connect(path):
    """Open a connection with row access by column name."""
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    return conn


def init_db(conn):
    """Create tables when missing."""
    conn.executescript(SCHEMA)
    conn.commit()


def digest(body):
    """Stable content hash used as the revision key."""
    return hashlib.sha256(body.encode("utf-8")).hexdigest()[:16]


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def save_revision(conn, name, body):
    """Insert a revision once and return its sha."""
    sha = digest(body)
    conn.execute(
        "INSERT OR IGNORE INTO revisions (sha, name, body, created_at)"
        " VALUES (?, ?, ?, ?)",
        (sha, name, body, _now()),
    )
    conn.commit()
    return sha


def get_revision(conn, sha):
    """Fetch one stored revision by sha."""
    row = conn.execute(
        "SELECT sha, name, body FROM revisions WHERE sha = ?", (sha,)
    ).fetchone()
    return dict(row) if row else None


def latest_revision(conn, name):
    """Most recent revision saved under a prompt name."""
    row = conn.execute(
        "SELECT sha, name, body FROM revisions WHERE name = ?"
        " ORDER BY created_at DESC, sha LIMIT 1",
        (name,),
    ).fetchone()
    return dict(row) if row else None


def record_comparison(conn, base_sha, head_sha, report):
    """Persist a comparison summary next to the revision history."""
    conn.execute(
        "INSERT INTO comparisons"
        " (base_sha, head_sha, added, removed, dropped, created_at)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        (
            base_sha,
            head_sha,
            len(report.added),
            len(report.removed),
            len(report.dropped_constraints),
            _now(),
        ),
    )
    conn.commit()


def history(conn, limit=20):
    """Newest comparisons first."""
    rows = conn.execute(
        "SELECT id, base_sha, head_sha, added, removed, dropped, created_at"
        " FROM comparisons ORDER BY id DESC LIMIT ?",
        (limit,),
    ).fetchall()
    return [dict(row) for row in rows]
