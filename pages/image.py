import os

from nicegui import events, run, ui

from backend import images, views
from pages.shared import confirm, format_time, upload_button

PUBLIC_URL = (os.getenv("PUBLIC_URL") or "http://localhost:8082").rstrip("/")

async def replace(id: str, e: events.MultiUploadEventArguments):
    file = e.files[0]
    await run.io_bound(images.replace_image, id, await file.read(), file.content_type)
    ui.navigate.reload()

async def delete(id: str):
    if await confirm("Delete this image and its stats?"):
        images.delete_image(id)
        ui.navigate.reload()

def copy(link: str):
    ui.clipboard.write(link)
    ui.notify("Copied")

def view_rows(id: str):
    return [
        {"domain": view["domain"], "views": view["count"], "last seen": format_time(view["last_seen"])}
        for view in views.image_views(id)
    ]

# image on the left and info on the right, or stacked in a narrow window
def open_image(id: str):
    link = f"{PUBLIC_URL}/assets/{id}"
    with ui.dialog(value=True) as dialog, ui.card().classes("w-full max-w-6xl flex-nowrap md:flex-row"):
        ui.image(f"/raw/{id}").classes("w-full md:w-1/2 shrink-0")
        with ui.column().classes("w-full md:w-1/2"):
            ui.link(link, link, new_tab=True).classes("break-all")
            with ui.row():
                ui.button("Copy link", on_click=lambda: copy(link))
                upload_button("Replace", lambda e: replace(id, e))
                ui.button("Delete", color="negative", on_click=lambda: delete(id))
                ui.button("Close", on_click=dialog.close)
            ui.table(rows=view_rows(id), row_key="domain", column_defaults={"align": "left"})
