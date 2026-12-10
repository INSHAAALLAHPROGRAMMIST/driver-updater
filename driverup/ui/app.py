"""Asosiy oyna: sahifalar, jurnal va bitta vaqtda bitta amal."""

import queue
from tkinter import messagebox

import customtkinter as ctk

from .. import __version__, system
from .backup_page import BackupPage
from .offline_page import OfflinePage
from .update_page import UpdatePage
from .widgets import MUTED
from .worker import Worker

COLORS = {"info": "#E2E8F0", "ok": "#34D399", "warn": "#FBBF24", "error": "#F87171"}


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title(f"Driver Updater {__version__}")
        self.geometry("920x660")
        self.minsize(860, 560)
        self.busy = False
        self._buttons = []  # (tugma, qo'shimcha shart)
        self._events = queue.Queue()  # boshqa oqimlardan oynaga
        self._worker = Worker(self._events.put)

        self._build_header()
        tabs = ctk.CTkTabview(self)
        tabs.pack(fill="both", expand=True, padx=16)
        self.pages = [
            page(self, tabs.add(name)) for name, page in (
                ("Yangilash", UpdatePage), ("Offline kompyuter", OfflinePage), ("Zaxira", BackupPage))
        ]

        self.status = ctk.CTkLabel(self, text="Tayyor.", text_color=MUTED, anchor="w")
        self.status.pack(fill="x", padx=18, pady=(6, 0))
        self.progress = ctk.CTkProgressBar(self, mode="determinate", height=6)
        self.progress.set(0)
        self.progress.pack(fill="x", padx=18, pady=4)
        self.journal = ctk.CTkTextbox(self, height=130, state="disabled", font=("Consolas", 12))
        self.journal.pack(fill="x", padx=16, pady=(0, 12))
        for level, color in COLORS.items():
            self.journal.tag_config(level, foreground=color)

        self.protocol("WM_DELETE_WINDOW", self._close)
        self.refresh_buttons()
        self._pump()

    def _build_header(self):
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=18, pady=(12, 4))
        ctk.CTkLabel(header, text="Driver Updater", font=("Segoe UI", 22, "bold")).pack(side="left")
        if not system.is_admin():
            ctk.CTkButton(header, text="Administrator sifatida ochish", command=self._elevate,
                          fg_color="#B45309", hover_color="#92400E").pack(side="right")
            ctk.CTkLabel(header, text="O'rnatish va zaxira uchun huquq kerak", text_color=MUTED).pack(
                side="right", padx=10)

    def _elevate(self):
        if system.relaunch_as_admin():
            self.destroy()

    def need_admin(self):
        if system.is_admin():
            return True
        messagebox.showinfo("Administrator kerak", "Bu amal uchun dasturni administrator sifatida oching "
                                                   "(yuqoridagi tugma).")
        return False

    def button(self, parent, text, command, enabled=None, **kwargs):
        """Amal tugmasi: biror ish bajarilayotganda o'chiq turadi."""
        widget = ctk.CTkButton(parent, text=text, command=command, **kwargs)
        self._buttons.append((widget, enabled))
        return widget

    def refresh_buttons(self):
        for widget, enabled in self._buttons:
            try:
                ready = not self.busy and (enabled is None or enabled())
            except AttributeError:  # sahifa hali qurilmoqda
                ready = False
            widget.configure(state="normal" if ready else "disabled")

    def log(self, message, level="info"):
        """Istalgan oqimdan chaqirish mumkin."""
        system.journal(message)
        self._events.put(lambda: self._append(message, level))

    def _append(self, message, level):
        self.journal.configure(state="normal")
        self.journal.insert("end", message + "\n", level)
        self.journal.see("end")
        self.journal.configure(state="disabled")

    def show_install(self, result):
        self.log(result.message, "ok" if result.ok else "error")

    def run_job(self, title, job, on_success):
        if self.busy:
            return
        self.busy = True
        self.refresh_buttons()
        self.status.configure(text=title)
        self.progress.configure(mode="indeterminate")
        self.progress.start()
        self.log(title)

        def done(result, error):
            self.busy = False
            self.progress.stop()
            self.progress.configure(mode="determinate")
            self.progress.set(0)
            self.status.configure(text="Tayyor.")
            if error is not None:
                self.log(f"Xato: {error}", "error")
            else:
                on_success(result)
            self.refresh_buttons()

        self._worker.submit(job, done)

    def _pump(self):
        try:
            while True:
                self._events.get_nowait()()
        except queue.Empty:
            pass
        finally:
            self.after(100, self._pump)

    def _close(self):
        if not self.busy or messagebox.askyesno(
            "Amal tugamadi", "Ish hali bajarilmoqda. Yopsangiz, u yarmida qolishi mumkin. Yopilsinmi?",
        ):
            self.destroy()


def main():
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")
    App().mainloop()
