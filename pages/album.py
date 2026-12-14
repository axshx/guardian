from nicegui import events, run, ui

from backend import images
from pages.image import open_image
from pages.shared import confirm, header, save_order_on_drag, upload_button

async def upload(album: str, e: events.MultiUploadEventArguments):
    for file in e.files:
        await run.io_bound(images.upload_image, album, await file.read(), file.content_type)
    image_grid.refresh()

def import_urls(album: str, urls: str):
    images.import_images(album, urls.split())
    image_grid.refresh()

def open_import(album: str):
    with ui.dialog(value=True) as dialog, ui.card().classes("w-full"):
        ui.label("Import images").classes("text-lg")
        urls = ui.textarea("Image URLs, one per line").classes("w-full")
        with ui.row():
            ui.button("Cancel", on_click=dialog.close)
            ui.button("Import", on_click=lambda: import_urls(album, urls.value)).on_click(dialog.close)

async def pull(album: str):
    progress = ui.notification("Pulling", spinner=True, timeout=None)
    failed = await run.io_bound(images.pull_album, album)
    progress.dismiss()
    ui.notify(f"{len(failed)} failed" if failed else "Everything is saved locally")
    image_grid.refresh()

async def delete(album: str):
    if await confirm(f"Delete {album} with all its images and stats?"):
        await run.io_bound(images.delete_album, album)
        ui.navigate.to("/")

def image_card(image: dict):
    with ui.card().tight().classes("cursor-pointer").on("click", lambda: open_image(image["id"])):
        ui.image(f"/raw/{image['id']}").props("ratio=1 position=top")
        ui.label(f"{image['views']} views{', saved locally' if image['local'] else ''}").classes("p-4 text-gray-400")

@ui.refreshable
def image_grid(album: str):
    rows = images.list_images(album)
    with ui.grid().classes("w-full grid-cols-2 md:grid-cols-4 xl:grid-cols-5") as grid:
        for image in rows:
            image_card(image)
    save_order_on_drag(grid, [image["id"] for image in rows], images.reorder_images)

@ui.page("/albums/{album:path}")
def album_page(album: str):
    header()
    with ui.row().classes("w-full items-center"):
        ui.label(album).classes("text-2xl mr-auto")
        upload_button("Upload", lambda e: upload(album, e), multiple=True)
        ui.button("Import URLs", on_click=lambda: open_import(album))
        ui.button("Pull", on_click=lambda: pull(album))
        ui.button("Delete album", color="negative", on_click=lambda: delete(album))
    image_grid(album)
