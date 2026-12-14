from urllib.parse import quote

from nicegui import ui

from backend import images
from pages.shared import header, save_order_on_drag

def album_url(name: str):
    return f"/albums/{quote(name, safe='')}"

# an album exists once it has images, so a new one is just an empty page
def create_album(name: str):
    if name.strip():
        ui.navigate.to(album_url(name.strip()))

def album_card(album: dict):
    with ui.card().tight():
        with ui.link(target=album_url(album["album"])).classes("w-full"):
            ui.image(f"/raw/{album['cover']}").props("ratio=1 position=top")
        with ui.column().classes("p-4 gap-0"):
            ui.label(album["album"]).classes("text-lg")
            ui.label(f"{album['count']} images, {album['local_count']} saved locally").classes("text-gray-400")

@ui.page("/")
def albums_page():
    header()
    with ui.row().classes("w-full items-center"):
        ui.label("Albums").classes("text-2xl mr-auto")
        name = ui.input("New album")
        ui.button("Create", on_click=lambda: create_album(name.value))

    albums = images.list_albums()
    with ui.grid().classes("w-full grid-cols-2 md:grid-cols-4 xl:grid-cols-5") as grid:
        for album in albums:
            album_card(album)
    save_order_on_drag(grid, [album["album"] for album in albums], images.reorder_albums)
