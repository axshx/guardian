from backend.db import connect

def record_view(asset_id: str, domain: str):
    with connect() as db:
        db.execute(
            """INSERT INTO asset_views (asset_id, domain, count, first_seen, last_seen)
               VALUES (?, ?, 1, unixepoch(), unixepoch())
               ON CONFLICT(asset_id, domain) DO UPDATE SET
                   count = count + 1, last_seen = excluded.last_seen""",
            (asset_id, domain),
        )

def image_views(asset_id: str):
    with connect() as db:
        return db.execute(
            "SELECT * FROM asset_views WHERE asset_id = ? ORDER BY count DESC", (asset_id,)
        ).fetchall()

def domain_views(domain: str):
    with connect() as db:
        return db.execute(
            """SELECT v.asset_id, v.count, v.last_seen, a.album
               FROM asset_views v LEFT JOIN art_pieces a ON a.id = v.asset_id
               WHERE v.domain = ? ORDER BY v.count DESC""",
            (domain,),
        ).fetchall()
