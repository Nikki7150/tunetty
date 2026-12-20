from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.widgets import Label, RichLog
from textual import events

class MyApp(App):
    BINDINGS = [
        Binding("q", "quit", "Quit", show=False, priority=True)
    ]
    def compose(self) -> ComposeResult:
        yield Label("Hello World") # adds one widget
        yield Label("How are you?")

MyApp().run()