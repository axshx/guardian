import os

import uvicorn
from nicegui import app, ui

import theme
from backend.main import app as public_app
from pages import album, albums, raw, referrers

in_docker = "IN_DOCKER" in os.environ
# outside docker only this machine may connect
host = "0.0.0.0" if in_docker else "127.0.0.1"

# the dashboard has no login, so the public images get their own port
async def serve_public():
    await uvicorn.Server(uvicorn.Config(public_app, host=host, port=8082)).serve()

app.on_startup(serve_public)
ui.run(host=host, port=8083, title="Guardian", dark=True, reload=not in_docker, show=not in_docker)
