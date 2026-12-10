"""Internet bor kompyuter: Windows Update'dan drayver qidirish va o'rnatish."""

from tkinter import messagebox

import customtkinter as ctk

from .. import winupdate
from .widgets import CheckList, hint, toolbar


class UpdatePage:
    def __init__(self, app, frame):
        self.app = app
        hint(frame, "Shu kompyuter uchun Windows Update'dagi yangi drayverlar.").pack(fill="x")
        bar = toolbar(frame)
        app.button(bar, "Drayverlarni qidirish", self.search).pack(side="left", padx=(0, 8))
        self.install_button = app.button(
            bar, "Tanlanganlarni o'rnatish", self.install,
            enabled=lambda: bool(self.items.selected()), fg_color="#16A34A", hover_color="#15803D",
        )
        self.install_button.pack(side="left")
        self.restore = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(bar, text="Avval tiklash nuqtasi", variable=self.restore).pack(side="right")
        self.items = CheckList(frame, on_change=app.refresh_buttons)
        self.items.pack(fill="both", expand=True)

    def search(self):
        self.items.set_items([], "Qidirilmoqda (bir necha daqiqa ketishi mumkin)...")
        self.app.run_job("Windows Update'dan qidirilmoqda...", winupdate.search, self._found)

    def _found(self, updates):
        self.items.set_items(
            [(u, f"{u.title}  [{u.size / 1048576:.1f} MB]", True) for u in updates],
            "Windows Update'da yangi drayver yo'q.",
        )
        self.app.log(f"{len(updates)} ta yangi drayver topildi.", "ok")

    def install(self):
        chosen = self.items.selected()
        if not self.app.need_admin() or not messagebox.askyesno(
            "O'rnatish",
            f"{len(chosen)} ta drayver o'rnatiladi. Davom etsangiz, ularning litsenziya shartlariga "
            "ham rozilik bildirgan bo'lasiz. Davom etilsinmi?",
        ):
            return
        restore = self.restore.get()

        def job():
            if restore:
                self.app.log("Tiklash nuqtasi tayyorlanmoqda...")
                try:
                    if warning := winupdate.restore_point():
                        self.app.log(warning, "warn")
                except Exception as error:
                    raise RuntimeError(
                        "Tiklash nuqtasi tuzilmadi, hech narsa o'rnatilmadi. Windows'da \"Tizim himoyasi\"ni "
                        f"yoqing yoki belgini olib tashlab qayta urining. ({error})"
                    ) from error
            return winupdate.install(chosen, self.app.log)

        self.app.run_job("O'rnatilmoqda...", job, self._installed)

    def _installed(self, outcome):
        results, reboot = outcome
        for title, ok in results:
            self.app.log(("O'rnatildi: " if ok else "O'rnatilmadi: ") + title, "ok" if ok else "error")
        if reboot:
            self.app.log("Kompyuterni qayta yuklang.", "warn")
        self.items.set_items([], "O'rnatildi. Holatni ko'rish uchun qayta qidiring.")
