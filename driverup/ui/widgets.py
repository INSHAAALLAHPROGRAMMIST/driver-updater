"""Umumiy vidjetlar."""

import customtkinter as ctk

MUTED = "#94A3B8"


class CheckList(ctk.CTkScrollableFrame):
    """Belgilanadigan elementlar ro'yxati."""

    def __init__(self, master, on_change=None, **kwargs):
        super().__init__(master, **kwargs)
        self._rows = []
        self._on_change = on_change or (lambda: None)

    def set_items(self, items, empty_text="Ro'yxat bo'sh."):
        """items: [(qiymat, matn, belgilanganmi)]."""
        for child in self.winfo_children():
            child.destroy()
        self._rows = []
        if not items:
            ctk.CTkLabel(self, text=empty_text, text_color=MUTED).pack(anchor="w", padx=8, pady=8)
        for value, text, checked in items:
            variable = ctk.BooleanVar(value=checked)
            ctk.CTkCheckBox(self, text=text, variable=variable, command=self._on_change).pack(anchor="w", padx=8, pady=4)
            self._rows.append((value, variable))
        self._on_change()

    def selected(self):
        return [value for value, variable in self._rows if variable.get()]


def hint(master, text):
    return ctk.CTkLabel(master, text=text, text_color=MUTED, justify="left", anchor="w", wraplength=820)


def toolbar(master):
    frame = ctk.CTkFrame(master, fg_color="transparent")
    frame.pack(fill="x", pady=4)
    return frame
