"""Internetsiz kompyuter uchun uch qadam: ro'yxat olish, drayver yuklash, o'rnatish."""

from tkinter import filedialog, messagebox

from .. import devices, fetcher, pnp, system
from ..catalog import Catalog
from .widgets import CheckList, hint, toolbar


def _label(device):
    installed = ", ".join(filter(None, [device.driver_version, device.driver_date]))
    text = f"{device.name}  —  {installed}" if installed else device.name
    return text + ("  (drayver kerak)" if device.needs_driver else "")


class OfflinePage:
    def __init__(self, app, frame):
        self.app = app
        self.windows = None
        hint(frame, "1) Internetsiz kompyuterda ro'yxatni saqlang. 2) Faylni internetli kompyuterda ochib, "
                    "drayverlarni yuklang. 3) Papkani fleshkada qaytarib, o'rnating.").pack(fill="x")
        bar = toolbar(frame)
        app.button(bar, "1. Ro'yxatni saqlash", self.export).pack(side="left", padx=(0, 8))
        app.button(bar, "2. Ro'yxatni ochish", self.open_report).pack(side="left", padx=(0, 8))
        self.download_button = app.button(
            bar, "Tanlanganlarni yuklash", self.download,
            enabled=lambda: bool(self.items.selected()), fg_color="#0F766E", hover_color="#115E59",
        )
        self.download_button.pack(side="left")
        app.button(bar, "3. Papkadan o'rnatish", self.install).pack(side="right")
        app.button(bar, ".cab ochish", self.extract, fg_color="#4B5563", hover_color="#374151", width=110).pack(
            side="right", padx=8)
        self.items = CheckList(frame, on_change=app.refresh_buttons)
        self.items.pack(fill="both", expand=True)
        self.items.set_items([], "Ro'yxat hali ochilmagan.")

    def export(self):
        path = system.desktop_dir() / "qurilmalar.json"

        def job():
            found = devices.collect()
            devices.save_report(path, found)
            return found

        def done(found):
            problems = sum(d.needs_driver for d in found)
            self.app.log(f"{len(found)} ta qurilma saqlandi ({problems} tasiga drayver kerak): {path}", "ok")

        self.app.run_job("Qurilmalar o'qilmoqda...", job, done)

    def open_report(self):
        path = filedialog.askopenfilename(
            title="qurilmalar.json faylini tanlang", initialdir=system.desktop_dir(),
            filetypes=[("Qurilmalar ro'yxati", "*.json")],
        )
        if not path:
            return
        try:
            self.windows, found = devices.load_report(path)
        except (OSError, ValueError) as error:
            self.app.log(str(error), "error")
            return
        found = devices.tidy(found)
        self.items.set_items(
            [(d, _label(d), d.needs_driver) for d in found],
            "Faylda apparat qurilma yo'q.",
        )
        self.app.log(
            f"Ro'yxat ochildi: Windows build {self.windows['build']}, {self.windows['arch']}. "
            "Muammoli qurilmalar belgilab qo'yildi.")

    def download(self):
        chosen, windows = self.items.selected(), self.windows
        base = system.desktop_dir() / "Drayverlar"

        def job():
            catalog = Catalog()
            count = 0
            for number, device in enumerate(chosen, start=1):
                self.app.log(f"[{number}/{len(chosen)}] {device.name}")
                try:
                    package, reason = fetcher.find_package(catalog, device, windows)
                    if package is None:
                        self.app.log(f"    {reason}", "warn")
                        continue
                    self.app.log(f"    {package.title} ({package.size / 1048576:.1f} MB)")
                    fetcher.download_package(catalog, device, package, base)
                    count += 1
                except Exception as error:  # bitta qurilmadagi xato qolganlarini to'xtatmaydi
                    self.app.log(f"    xato: {error}", "error")
            return count

        def done(count):
            self.app.log(f"{count} ta drayver tayyor: {base / 'INF'}", "ok" if count else "warn")

        self.app.run_job("Microsoft Update Catalog'dan yuklanmoqda...", job, done)

    def extract(self):
        folder = filedialog.askdirectory(title=".cab fayllar papkasi", initialdir=system.desktop_dir())
        if not folder:
            return

        def done(results):
            for name, error in results:
                self.app.log(f"{name}: {error or 'ochildi'}", "error" if error else "ok")
            if not results:
                self.app.log("Papkada .cab fayl yo'q.", "warn")

        self.app.run_job(".cab fayllar ochilmoqda...", lambda: pnp.extract_folder(folder), done)

    def install(self):
        folder = filedialog.askdirectory(title="Drayverlar (.inf) papkasi", initialdir=system.desktop_dir())
        if not folder or not self.app.need_admin():
            return
        if messagebox.askyesno("O'rnatish", f"Shu papkadagi barcha drayverlar o'rnatiladi:\n{folder}\n\nDavom etilsinmi?"):
            self.app.run_job("O'rnatilmoqda...", lambda: pnp.install_folder(folder), self.app.show_install)
