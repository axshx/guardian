from nicegui import ui

from backend import referrers, views
from pages.shared import confirm, format_time, header

def domain_rows():
    return [
        {
            "domain": row["domain"],
            "views": row["views"],
            "last seen": format_time(row["last_seen"]),
            "banned": "Banned" if row["banned"] else "",
        }
        for row in referrers.list_referrers()
    ]

def view_rows(domain: str):
    return [
        {"album": view["album"] or "Deleted", "image": view["asset_id"], "views": view["count"]}
        for view in views.domain_views(domain)
    ]

def selected_domains(table: ui.table):
    # direct views have no site to ban
    return [row["domain"] for row in table.selected if row["domain"] != "direct"]

async def set_banned(table: ui.table, banned: bool):
    domains = selected_domains(table)
    if domains and await confirm(f"{'Ban' if banned else 'Unban'} {', '.join(domains)}?"):
        for domain in domains:
            referrers.set_banned(domain, banned)
        reload(table)

async def forget(table: ui.table):
    domains = selected_domains(table)
    if domains and await confirm(f"Forget {', '.join(domains)}? This unbans them, but keeps their views."):
        for domain in domains:
            referrers.forget_domain(domain)
        reload(table)

def reload(table: ui.table):
    table.rows = domain_rows()
    table.selected = []

def open_views(domain: str):
    with ui.dialog(value=True), ui.card().classes("w-full max-w-3xl p-6"):
        ui.label(domain).classes("text-lg")
        ui.table(rows=view_rows(domain), row_key="image", column_defaults={"align": "left"})

def save_redirect(url: str, preview: ui.image):
    referrers.set_redirect_image(url.strip())
    preview.set_source(url.strip())
    ui.notify("Saved")

def redirect_section():
    url = referrers.get_redirect_image()
    with ui.card().classes("w-full p-6 flex-row gap-6"):
        preview = ui.image(url).classes("w-64").props("fit=contain")
        with ui.column().classes("flex-1"):
            ui.label("Redirect image").classes("text-lg")
            ui.label("Banned sites get this image instead of yours. If empty, they get an error.").classes("text-gray-400")
            redirect = ui.input("Image URL", value=url).classes("w-full")
            ui.button("Save", on_click=lambda: save_redirect(redirect.value, preview))

def domain_section():
    with ui.card().classes("w-full p-6 gap-6"):
        with ui.row().classes("w-full items-center"):
            ui.label("Domains").classes("text-lg mr-auto")
            search = ui.input("Search")
            ui.button("Ban", on_click=lambda: set_banned(table, True))
            ui.button("Unban", on_click=lambda: set_banned(table, False))
            ui.button("Forget", on_click=lambda: forget(table))
        ui.label("Tick domains to ban or forget them. Click one to see its views.").classes("text-gray-400")
        table = ui.table(
            rows=domain_rows(),
            row_key="domain",
            column_defaults={"align": "left"},
            selection="multiple",
            pagination=20,
        )
        # domain gets the remaining space, so sorting does not move the columns
        table.columns[0]["headerStyle"] = "width: 100%"
        table.bind_filter_from(search, "value")
        # sends only the clicked row's domain, not the mouse event
        table.on("rowClick", lambda e: open_views(e.args[1]["domain"]), [[], ["domain"], None])

@ui.page("/referrers")
def referrers_page():
    header()
    ui.label("Referrers").classes("text-2xl")
    redirect_section()
    domain_section()
