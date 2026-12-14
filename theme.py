from nicegui import app, ui

app.colors(
    primary="#e8a15a",
    negative="#ef6b5b",
    positive="#9cc47a",
    dark="#1a1714",
    dark_page="#12100e",
)

ui.button.default_props("outline no-caps")
ui.card.default_props("flat bordered")
ui.card.default_classes("rounded-xl")
ui.table.default_props("flat bordered")
ui.table.default_classes("w-full")
ui.input.default_props("outlined dense")
ui.textarea.default_props("outlined")
ui.link.default_classes("text-primary no-underline")
