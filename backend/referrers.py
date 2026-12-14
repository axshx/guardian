from urllib.parse import urlsplit

from backend.db import connect

def extract_domain(referer: str):
    try:
        host = urlsplit(referer.strip()).hostname or ""
    except ValueError:
        return "direct"
    # the header is attacker-controlled; real hostnames are at most 253 bytes
    if not host or len(host) > 253:
        return "direct"
    return host.removeprefix("www.")

def is_banned(domain: str):
    with connect() as db:
        row = db.execute("SELECT banned FROM domains WHERE domain = ?", (domain,)).fetchone()
    return row is not None and bool(row["banned"])

def set_banned(domain: str, banned: bool):
    with connect() as db:
        db.execute(
            """INSERT INTO domains (domain, banned) VALUES (?, ?)
               ON CONFLICT(domain) DO UPDATE SET banned = excluded.banned""",
            (domain, banned),
        )

def forget_domain(domain: str):
    with connect() as db:
        db.execute("DELETE FROM domains WHERE domain = ?", (domain,))

def list_referrers():
    with connect() as db:
        return db.execute(
            """SELECT domain, MAX(banned) AS banned, SUM(count) AS views, MAX(last_seen) AS last_seen
               FROM (
                   SELECT domain, banned, 0 AS count, 0 AS last_seen FROM domains
                   UNION ALL
                   SELECT domain, 0, count, last_seen FROM asset_views
               )
               GROUP BY domain ORDER BY last_seen DESC"""
        ).fetchall()

def get_redirect_image():
    with connect() as db:
        row = db.execute("SELECT value FROM settings WHERE key = 'redirect_image'").fetchone()
    return row["value"] if row else ""

def set_redirect_image(url: str):
    with connect() as db:
        db.execute(
            """INSERT INTO settings (key, value) VALUES ('redirect_image', ?)
               ON CONFLICT(key) DO UPDATE SET value = excluded.value""",
            (url,),
        )
