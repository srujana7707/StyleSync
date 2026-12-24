"""SQLite setup and short-lived, request-local transactions."""

import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path


SCHEMA = """
CREATE TABLE IF NOT EXISTS garments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    category TEXT NOT NULL,
    custom_category TEXT,
    ownership_status TEXT NOT NULL CHECK (ownership_status IN ('owned', 'considering_purchase')),
    entry_method TEXT NOT NULL CHECK (entry_method IN ('manual', 'photo', 'screenshot')),
    color TEXT, size TEXT, material TEXT, pattern TEXT, fit TEXT, sleeve TEXT, length TEXT,
    price_paise INTEGER CHECK (price_paise >= 0),
    occasion TEXT, comfort TEXT, season TEXT,
    image_path TEXT UNIQUE,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    CHECK ((category = 'Other' AND coalesce(length(trim(custom_category)), 0) > 0)
        OR (category <> 'Other' AND custom_category IS NULL))
)
"""


@contextmanager
def transaction(path: Path, *, write=False):
    # sqlite3's connection context commits or rolls back but does not close.
    with closing(sqlite3.connect(path)) as db, db:
        db.row_factory = sqlite3.Row
        if write:
            db.execute("BEGIN IMMEDIATE")
        yield db


def initialize(path: Path):
    with transaction(path, write=True) as db:
        db.execute(SCHEMA)
