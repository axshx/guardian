from collections.abc import Callable
from datetime import datetime

from nicegui import events, ui

def header():
    ui.query(".nicegui-content").classes("max-w-screen-2xl mx-auto p-8 gap-6")
    with ui.header().classes("bg-dark px-8 gap-6"):
        ui.label("Guardian").classes("font-bold")
        ui.link("Albums", "/")
        ui.link("Referrers", "/referrers")

def format_time(unix: int):
    return datetime.fromtimestamp(unix).strftime("%Y-%m-%d %H:%M") if unix else ""

async def confirm(question: str):
    with ui.dialog() as dialog, ui.card():
        ui.label(question)
        with ui.row():
            ui.button("Cancel", on_click=lambda: dialog.submit(False))
            ui.button("Yes", color="negative", on_click=lambda: dialog.submit(True))
    return await dialog

def upload_button(text: str, on_upload: Callable, multiple: bool = False):
    # the upload box is ugly, so it stays hidden and the button opens its file picker
    box = ui.upload(multiple=multiple, auto_upload=True, on_multi_upload=on_upload)
    box.props("accept=image/*").classes("hidden")
    ui.button(text, on_click=lambda: box.run_method("pickFiles"))

def save_order_on_drag(grid: ui.grid, order: list[str], save: Callable[[list[str]], None]):
    def move(e: events.SortableEventArguments):
        order.insert(e.new_index, order.pop(e.old_index))
        save(order)

    grid.make_sortable(on_end=move)
