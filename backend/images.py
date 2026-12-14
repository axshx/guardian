import logging
import re
import secrets

import httpx

from backend.db import DATA_PATH, connect

IMAGES_DIR = DATA_PATH / "images"
log = logging.getLogger("uvicorn.error")
# imgchest answers 403 to httpx's default user agent
client = httpx.Client(timeout=30, follow_redirects=True, headers={"User-Agent": "image-proxy/1.0"})

def image_path(id: str):
    return IMAGES_DIR / id

def new_image_id(album: str):
    # ids end up in public URLs and file names
    prefix = re.sub(r"[^a-z0-9]", "-", album.lower())[:40]
    return f"{prefix}-{secrets.token_hex(6)}"

def find_image(id: str):
    with connect() as db:
        return db.execute("SELECT * FROM art_pieces WHERE id = ?", (id,)).fetchone()

def list_images(album: str):
    with connect() as db:
        rows = db.execute(
            """SELECT a.*, COALESCE(SUM(v.count), 0) AS views
               FROM art_pieces a LEFT JOIN asset_views v ON v.asset_id = a.id
               WHERE a.album = ?
               GROUP BY a.id ORDER BY a.position, a.created_at DESC""",
            (album,),
        ).fetchall()
    return [{**row, "local": image_path(row["id"]).exists()} for row in rows]

def list_albums():
    with connect() as db:
        rows = db.execute(
            """SELECT a.id, a.album
               FROM art_pieces a LEFT JOIN albums_meta m ON m.album = a.album
               ORDER BY COALESCE(m.position, 0), a.album, a.position, a.created_at DESC"""
        ).fetchall()
    albums = {}
    for row in rows:
        name = row["album"]
        if name not in albums:
            albums[name] = {"album": name, "cover": row["id"], "count": 0, "local_count": 0}
        albums[name]["count"] += 1
        if image_path(row["id"]).exists():
            albums[name]["local_count"] += 1
    return list(albums.values())

def add_image(id: str, album: str, url: str = "", content_type: str | None = None):
    with connect() as db:
        db.execute(
            """INSERT INTO art_pieces (id, imgchest_url, album, content_type, position)
               VALUES (?, ?, ?, ?, (SELECT COALESCE(MAX(position), 0) + 1 FROM art_pieces WHERE album = ?))""",
            (id, url, album, content_type, album),
        )

def import_images(album: str, urls: list[str]):
    for url in urls:
        add_image(new_image_id(album), album, url=url)

def upload_image(album: str, data: bytes, content_type: str):
    id = new_image_id(album)
    write_image(id, data)
    add_image(id, album, content_type=content_type)

def replace_image(id: str, data: bytes, content_type: str):
    write_image(id, data)
    set_content_type(id, content_type)

def write_image(id: str, data: bytes):
    # viewers must never get a half-written file
    tmp = image_path(id).with_suffix(".tmp")
    tmp.write_bytes(data)
    tmp.replace(image_path(id))

def set_content_type(id: str, content_type: str):
    with connect() as db:
        db.execute("UPDATE art_pieces SET content_type = ? WHERE id = ?", (content_type, id))

def fetch_image(url: str):
    res = client.get(url)
    content_type = res.headers.get("content-type", "")
    # a 200 can still be an html error or challenge page
    if res.status_code != 200 or not content_type.startswith("image/"):
        raise ValueError(f"{url} returned {res.status_code} {content_type!r}")
    return res.content, content_type

def load_image(image):
    path = image_path(image["id"])
    if path.exists():
        return path.read_bytes(), image["content_type"]
    data, content_type = fetch_image(image["imgchest_url"])
    if not image["content_type"]:
        set_content_type(image["id"], content_type)
    return data, content_type

def pull_album(album: str):
    failed = []
    for image in list_images(album):
        if image["local"]:
            continue
        try:
            data, content_type = fetch_image(image["imgchest_url"])
            replace_image(image["id"], data, content_type)
        except Exception as e:
            log.warning("pull %s failed: %s", image["id"], e)
            failed.append(image["id"])
    return failed

def delete_image(id: str):
    with connect() as db:
        db.execute("DELETE FROM asset_views WHERE asset_id = ?", (id,))
        db.execute("DELETE FROM art_pieces WHERE id = ?", (id,))
    image_path(id).unlink(missing_ok=True)

def delete_album(album: str):
    for image in list_images(album):
        delete_image(image["id"])
    with connect() as db:
        db.execute("DELETE FROM albums_meta WHERE album = ?", (album,))

def reorder_images(ids: list[str]):
    with connect() as db:
        db.executemany("UPDATE art_pieces SET position = ? WHERE id = ?", enumerate(ids))

def reorder_albums(albums: list[str]):
    with connect() as db:
        db.executemany(
            """INSERT INTO albums_meta (position, album) VALUES (?, ?)
               ON CONFLICT(album) DO UPDATE SET position = excluded.position""",
            enumerate(albums),
        )
