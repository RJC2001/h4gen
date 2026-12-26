"""The mouse pointers of the game over the window, one for every thing to do:
a hand to click, a quill to write, an hourglass while a map is being made."""

from __future__ import annotations

import tempfile
import tkinter as tk
from pathlib import Path

from .pictures import POINTERS

# What the system offers where the game has not been found.
PLAIN = {"arrow": "", "hand": "hand2", "write": "xterm", "wait": "watch", "blocked": "",
         "ask": "", "slide": "sb_h_double_arrow"}
BUTTONS = ("Button", "TButton", "TCheckbutton", "TScrollbar")
FIELDS = ("Entry", "TEntry", "TSpinbox")


def clicks(widget) -> bool:
    """Whether a widget is there to be clicked: it was made with a hand."""
    if not hasattr(widget, "_clicks"):
        try:
            hand = str(widget.cget("cursor")) == "hand2"
        except tk.TclError:
            hand = False
        widget._clicks = hand or widget.winfo_class() in BUTTONS
    return widget._clicks


def _off(widget) -> bool:
    try:
        if hasattr(widget, "instate"):
            return widget.instate(["disabled"])
        return str(widget.cget("state")) == "disabled"
    except tk.TclError:
        return False


class Pointers:
    def __init__(self, app):
        self.app, self.looks, self.source = app, dict(PLAIN), None
        app.bind_all("<Enter>", lambda e: self.show(e.widget), add="+")
        # A click may switch off what was clicked.
        app.bind_all("<ButtonRelease>", lambda e: app.after(50, self.refresh), add="+")

    def load(self, source) -> None:
        """Take the pointers of the game folder of ``source``."""
        if source is self.source:
            return
        self.source, self.looks = source, dict(PLAIN)
        for name in POINTERS if source is not None else ():
            data = source.pointer(name)
            if data is None:
                continue
            try:
                folder = Path(tempfile.gettempdir()) / "h4gen_pointers"
                folder.mkdir(parents=True, exist_ok=True)
                path = folder / f"{name}.cur"
                if not path.exists() or path.read_bytes() != data:
                    path.write_bytes(data)
                look = ("@" + path.as_posix(),)
                self.app.configure(cursor=look)      # refused if it cannot be read
                self.looks[name] = look
            except (OSError, tk.TclError):
                pass
        try:                           # a number field sets its pointer by itself
            self.app.tk.call("set", "::ttk::Cursors(text)", self.looks["write"])
        except tk.TclError:
            pass
        self.refresh()

    def kind(self, widget) -> str:
        busy = bool(self.app.busy)
        if getattr(widget, "slides", False):
            return "slide"
        idle = widget.winfo_class() == "TScrollbar" and _off(widget)     # nothing to scroll
        if not idle and (clicks(widget) or widget.winfo_class() in FIELDS):
            if _off(widget):
                return "wait" if busy else "blocked"
            return "hand" if clicks(widget) else "write"
        if getattr(widget, "has_tip", False):
            return "ask"
        return "wait" if busy else "arrow"

    def show(self, widget) -> None:
        if isinstance(widget, str):
            return
        try:
            look = self.looks[self.kind(widget)]
            if widget.cget("cursor") != look:
                widget.configure(cursor=look)
        except tk.TclError:
            pass                       # gone in the meantime

    def refresh(self) -> None:
        """Anew for the window and what the mouse is over."""
        try:
            self.show(self.app)
            under = self.app.winfo_containing(*self.app.winfo_pointerxy())
        except (KeyError, tk.TclError):
            return
        if under is not None:
            self.show(under)
