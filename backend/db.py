import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

DATA_PATH = Path(os.getenv("DATA_PATH", "/app/data"))
DB_PATH = os.getenv("DB_PATH", "/app/data/assets.db")
SCHEMA = """
CREATE TABLE IF NOT EXISTS art_pieces (
	id TEXT PRIMARY KEY,
	imgchest_url TEXT NOT NULL,
	album TEXT,
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
	position INTEGER DEFAULT 0,
	content_type TEXT
);

CREATE TABLE IF NOT EXISTS albums_meta (
	album TEXT PRIMARY KEY,
	position INTEGER NOT NULL DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_art_pieces_album ON art_pieces(album);

CREATE TABLE IF NOT EXISTS asset_views (
	asset_id TEXT NOT NULL,
	domain TEXT NOT NULL,
	count INTEGER NOT NULL DEFAULT 0,
	first_seen INTEGER NOT NULL,
	last_seen INTEGER NOT NULL,
	PRIMARY KEY (asset_id, domain)
);

CREATE INDEX IF NOT EXISTS idx_views_asset ON asset_views(asset_id);

CREATE TABLE IF NOT EXISTS domains (
	domain TEXT PRIMARY KEY,
	banned INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS settings (
	key TEXT PRIMARY KEY,
	value TEXT
);

-- referrers are looked up without "www.", so stored domains must not have it
INSERT INTO domains (domain, banned)
	SELECT substr(domain, 5), banned FROM domains WHERE domain LIKE 'www.%'
	ON CONFLICT(domain) DO UPDATE SET banned = max(banned, excluded.banned);
DELETE FROM domains WHERE domain LIKE 'www.%';
"""

@contextmanager
def connect():
    conn = sqlite3.connect(DB_PATH, timeout=5, isolation_level="IMMEDIATE")
    conn.row_factory = sqlite3.Row
    try:
        with conn:
            yield conn
    finally:
        conn.close()

def init_db():
    with connect() as db:
        db.execute("PRAGMA journal_mode=WAL")
        db.executescript(SCHEMA)

def snapshot():
    path = DATA_PATH / "backup" / "assets.db"
    tmp = path.with_suffix(".tmp")
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp.unlink(missing_ok=True)
    with connect() as db:
        db.execute("VACUUM INTO ?", (str(tmp),))
    tmp.replace(path)
