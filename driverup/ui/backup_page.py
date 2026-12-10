"""Drayverlar zaxirasi va undan tiklash."""

import time
from tkinter import filedialog, messagebox

from .. import pnp, system
from .widgets import hint, toolbar


class BackupPage:
    def __init__(self, app, frame):
        self.app = app
        hint(frame, "Zaxiraga keyin o'rnatilgan (uchinchi tomon) drayverlar kiradi. Windows bilan keladiganlari "
                    "kirmaydi: ular tizimning o'zida bor.").pack(fill="x")
        bar = toolbar(frame)
        app.button(bar, "Zaxira olish", self.backup, fg_color="#D97706", hover_color="#B45309").pack(
            side="left", padx=(0, 8))
        app.button(bar, "Zaxiradan tiklash", self.restore).pack(side="left")

    def backup(self):
        if not self.app.need_admin():
            return
        target = system.desktop_dir() / "DriverBackup" / time.strftime("%Y-%m-%d_%H-%M")
        self.app.run_job(
            "Zaxira olinmoqda...", lambda: pnp.export_drivers(target),
            lambda count: self.app.log(f"{count} ta drayver zaxiralandi: {target}", "ok"),
        )

    def restore(self):
        folder = filedialog.askdirectory(
            title="Zaxira papkasini tanlang", initialdir=system.desktop_dir() / "DriverBackup")
        if not folder or not self.app.need_admin():
            return
        if messagebox.askyesno("Tiklash", f"Zaxiradagi drayverlar o'rnatiladi:\n{folder}\n\nDavom etilsinmi?"):
            self.app.run_job("Tiklanmoqda...", lambda: pnp.install_folder(folder), self.app.show_install)
