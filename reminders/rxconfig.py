import reflex as rx

config = rx.Config(
    app_name="reminders",
    plugins=[
        rx.plugins.SitemapPlugin(),
        rx.plugins.TailwindV4Plugin(),
    ]
)