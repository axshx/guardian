from fastapi import HTTPException, Response
from nicegui import app

from backend import images

# the public route would count these as views
@app.get("/raw/{id}")
def raw_image(id: str):
    image = images.find_image(id)
    if image is None:
        raise HTTPException(404)
    try:
        data, content_type = images.load_image(image)
    except Exception as e:
        images.log.warning("load %s failed: %s", id, e)
        raise HTTPException(502)
    return Response(data, media_type=content_type, headers={"Cache-Control": "no-store"})
