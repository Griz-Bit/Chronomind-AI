# importing libraries
import reflex as rx

# importing functions and classes from other files
from .state import ChecklistState, ChatState
from reminders import style
from .aws_functions import init_db

# home page
@rx.page(route="/")
def index() -> rx.Component:
    return rx.center(
        rx.vstack(
            # Main Greeting Header
            rx.heading(
                "Hello!",
                size="9",
                style=style.text_style,
            ),
            # Glowing Input Bar (Text + Voice + Action)
            rx.hstack(
                rx.input(
                    placeholder="What's on your mind?",
                    value=ChatState.question,
                    on_change=ChatState.set_question,
                    on_key_down=lambda key: rx.cond(
                        key == "Enter",
                        ChatState.ask_txt_question,
                        rx.console_log(""),
                    ),
                    variant="soft",
                    size="3",
                    width="100%",
                    color="white",
                    placeholder_color="gray.500",
                    style={"background_color": "transparent"},
                ),
                rx.icon_button(
                    rx.icon("arrow-right", size=20),
                    color_scheme="amber",
                    variant="solid",
                    style=style.icon_style,
                    on_click=ChatState.ask_txt_question,
                ),
                width="100%",
                padding="0.75rem 1.25rem",
                border="2px solid #ffd000",
                border_radius="12px",
                background_color="#121316",
                box_shadow="0 0 15px #ffd000",
                align="center",
            ),
            # Two-Column Content Grid: Checklist (Left) & Calendar (Right)
            rx.hstack(
                # Checklist Column
                rx.vstack(
                    rx.heading(
                        "Checklist",
                        size="6",
                        style=style.text_style,
                    ),
                    
                    # Dynamic render of checklist items using rx.foreach
                    rx.foreach(
                        ChecklistState.tasks,
                        lambda item: rx.hstack(
                            rx.checkbox(
                                checked=item["is_completed"],
                                on_change=lambda _: ChecklistState.toggle_task(item["id"]),
                                color_scheme="cyan",  # Updated to match high-contrast cyan theme
                                size="3",
                            ),
                            rx.text(
                                item["title"],
                                color=rx.cond(
                                    item["is_missed_meeting"],
                                    "#FF453A",  # Highlight missed meetings distinctly
                                    "gray.200"
                                ),
                                size="4",
                            ),
                            align="center",
                            spacing="3",
                            width="100%",
                        )
                    ),
                    
                    # Translucent bottom input bar for quick task addition
                    rx.hstack(
                        rx.checkbox(
                            disabled=True, 
                            size="3", 
                            opacity=0.3
                        ),
                        rx.input(
                            placeholder="Add a new task...",
                            value=ChecklistState.new_task_title,
                            on_change=ChecklistState.set_new_task_title,
                            on_key_down=lambda key: rx.cond(
                                key == "Enter",
                                ChecklistState.add_new_task(),
                                rx.console_log("")
                            ),
                            variant="soft",  # Changed from "ghost" to "soft"
                            style=style.checklist_placeholder_style,
                        ),
                        align="center",
                        spacing="3",
                        width="100%",
                        mt="2",
                    ),
                    align_items="start",
                    spacing="3",
                    width="100%",
                    on_mount=ChecklistState.on_load,  # Load JSON state when component mounts
                ),
                # Calendar Card Container Column
                rx.box(
                    rx.input(
                        type="date",
                        value=ChecklistState.selected_date,
                        on_change=ChecklistState.set_date,
                        color_scheme="amber",
                        color="white",
                        bg="#0F0F0F",
                        border="1px solid #ffd000",
                        border_radius="md",
                        padding="2",
                        width="100%",
                    ),
                    width="100%",
                    border="1px solid #2B2D31",
                    border_radius="16px",
                    background_color="#121316",
                    padding="1rem",
                ),
                justify="between",
                align="start",
                width="100%",
                spacing="8",
                mt="4",
            ),
            width="100%",
            max_width="900px",
            padding="2rem 1rem",
            spacing="6",
            align="center",
        ),
        width="100vw",
        min_height="100vh",
        background_color="#0A0A0C",
    )

# chat functions
def qa(question: str, answer: str, is_latest: rx.Var[bool]) -> rx.Component:
    return rx.box(
        rx.box(rx.text(question, style=style.question_style), text_align="right"),

        rx.hstack(
            rx.cond(
                is_latest,
                rx.cond(
                    ChatState.is_generating_audio,
                    rx.spinner(size="2", color_scheme="amber", width="32px"),
                    rx.icon_button(
                        rx.icon("volume-2", size=18),
                        on_click=[
                            # Pre-unlock audio element inside immediate user click gesture
                            rx.call_script(
                                "const a = document.getElementById('chat-audio-player'); if(a) { a.play().catch(() => {}); }"
                            ),
                            ChatState.speak(answer),
                        ],
                        variant="ghost",
                        color_scheme="amber",
                        cursor="pointer",
                        size="2",
                        width="32px",
                    ),
                ),
                rx.box(width="32px", height="32px"),
            ),
            rx.text(answer, style=style.answer_style),
            align="center",
            text_align="left",
        ),
        margin_y="1em",
        margin_x="auto",
        width="80%",
    )

def chat() -> rx.Component:
    return rx.box(
        rx.foreach(
            ChatState.chat_history,
            lambda qa_pair, index: qa(
                qa_pair[0],
                qa_pair[1],
                index + 1 == ChatState.chat_history.length()
            )
        ),
        width="100%",
    )

def action_bar() -> rx.Component:
    return rx.hstack(
        rx.input(placeholder="Ask a question", style=style.input_style, on_change=ChatState.set_question),
        rx.button("Ask", style=style.button_style, on_click=ChatState.respond),
        rx.button("Clear Chat History", style=style.button_style, on_click=ChatState.clear),
        padding_bottom="2em",
    )

@rx.page(route="/chat")
def chat_page() -> rx.Component:
    return rx.center(
        rx.vstack(
            rx.heading("ChronoMind AI", size="8", margin_top="1em"),
            chat(),
            action_bar(),
            
            rx.audio(
                url=ChatState.audio_url,
                playing=ChatState.is_playing,
                on_ended=ChatState.reset_audio_state,
                height="0px",
                width="0px",
                style={"visibility": "hidden"},
            ),
            
            align="center",
            spacing="5",
            width="100%",
        ),
        width="100%",
    )

app = rx.App(
    theme=rx.theme(
        appearance="dark",  
        accent_color="amber",
        gray_color="slate",
        radius="medium",
    ),
    stylesheets=["theme.css"],
)
init_db()
app.add_page(index, route="/")