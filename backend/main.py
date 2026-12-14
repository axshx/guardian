import asyncio
import logging
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

from fastapi import BackgroundTasks, FastAPI, Header, HTTPException, Response
from fastapi.responses import PlainTextResponse

from backend.db import init_db, snapshot
from backend.images import IMAGES_DIR, fetch_image, find_image, load_image
from backend.referrers import extract_domain, get_redirect_image, is_banned
from backend.views import record_view

log = logging.getLogger("uvicorn.error")

async def snapshot_loop():
    while True:
        try:
            await asyncio.to_thread(snapshot)
        except Exception:
            log.exception("snapshot failed")
        await asyncio.sleep(3600)

@asynccontextmanager
async def lifespan(app: FastAPI):
    IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    init_db()
    task = asyncio.create_task(snapshot_loop())
    yield
    task.cancel()

app = FastAPI(lifespan=lifespan, openapi_url=None)

@app.get("/health")
def health():
    return "ok"

@app.get("/robots.txt", response_class=PlainTextResponse)
def robots():
    return "User-agent: *\nDisallow: /\n"

@app.get("/assets/{name}")
@app.get("/art/{name}")
def serve_image(name: str, background: BackgroundTasks, referer: Annotated[str, Header()] = ""):
    image = find_image(Path(name).stem)
    if image is None:
        raise HTTPException(404)

    domain = extract_domain(referer)
    if is_banned(domain):
        return serve_redirect_image()

    try:
        data, content_type = load_image(image)
    except Exception as e:
        log.warning("serve %s failed: %s", image["id"], e)
        raise HTTPException(502)
    background.add_task(record_view, image["id"], domain)
    return image_response(data, content_type)

def serve_redirect_image():
    url = get_redirect_image()
    if not url:
        raise HTTPException(403)
    try:
        data, content_type = fetch_image(url)
    except Exception as e:
        log.warning("redirect image failed: %s", e)
        raise HTTPException(403)
    return image_response(data, content_type)

def image_response(data: bytes, content_type: str):
    # bans and view counts only work if every request reaches us
    return Response(data, media_type=content_type, headers={"Cache-Control": "no-store"})
