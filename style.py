import reflex as rx

### homepage styling ###

text_style = dict(
    color="#ffffff",
    weight="bold",
    align="center",
)

icon_style = dict(
    color="#ffd000",
    cursor="pointer",
    radius="full",
)

checklist_placeholder_style = dict(
    color="white",
    placeholder_color="rgba(255, 255, 255, 0.4)",
    bg="rgba(255, 255, 255, 0.05)",
    border="1px solid #ffd000",
    border_radius="md",
    width="100%",
)

### chat page styling ###

shadow = "rgba(0, 0, 0, 0.15) 0px 2px 8px"
chat_margin = "20%"
message_style = dict(
    padding="1em",
    border_radius="5px",
    margin_y="1em",
    box_shadow=shadow,
    max_width="60%",
    display="inline-block",
    width="fit-content",
)

# question box styling
question_style = message_style | dict(
    background_color=rx.color("gray", 4)
)

# answer box styling
answer_style = message_style | dict(
    background_color=rx.color("accent", 8)
)

# action bar styling
input_style = dict(border_width="1px", padding="0.5em", box_shadow=shadow, width="350px")
button_style = dict(background_color=rx.color("accent", 10), box_shadow=shadow)