"""Windows Update COM API. Hamma funksiya bitta fon oqimidan chaqiriladi."""

from dataclasses import dataclass

from .system import powershell

SUCCEEDED = 2
SUCCEEDED_WITH_ERRORS = 3


@dataclass
class Update:
    title: str
    size: int
    com: object


def _dispatch(name):
    import win32com.client

    return win32com.client.Dispatch(name)


def search():
    searcher = _dispatch("Microsoft.Update.Session").CreateUpdateSearcher()
    found = searcher.Search("IsInstalled=0 and Type='Driver' and IsHidden=0").Updates
    updates = [found.Item(i) for i in range(found.Count)]
    return [Update(u.Title, int(u.MaxDownloadSize), u) for u in updates]


def install(updates, log):
    """Tanlangan drayverlarni yuklab o'rnatadi. ([(nom, muvaffaqiyatli)], qayta_yuklash_kerak)."""
    collection = _dispatch("Microsoft.Update.UpdateColl")
    for update in updates:
        if not update.com.EulaAccepted:
            update.com.AcceptEula()  # foydalanuvchi tasdiqlash oynasida rozilik bergan
        collection.Add(update.com)
    session = _dispatch("Microsoft.Update.Session")

    log(f"{len(updates)} ta drayver yuklanmoqda...")
    downloader = session.CreateUpdateDownloader()
    downloader.Updates = collection
    code = downloader.Download().ResultCode
    if code not in (SUCCEEDED, SUCCEEDED_WITH_ERRORS):
        raise RuntimeError(f"Yuklab olinmadi (kod {code}).")

    log("O'rnatilmoqda. Ekran miltillashi mumkin...")
    installer = session.CreateUpdateInstaller()
    installer.Updates = collection
    result = installer.Install()
    results = [(u.title, result.GetUpdateResult(i).ResultCode == SUCCEEDED) for i, u in enumerate(updates)]
    return results, bool(result.RebootRequired)


def restore_point():
    """Tiklash nuqtasi. Windows 24 soatda bittadan ortiq tuzmaydi; u holda ogohlantirish qaytadi."""
    return powershell(
        "Checkpoint-Computer -Description 'DriverUpdater' -RestorePointType DEVICE_DRIVER_INSTALL "
        "-WarningVariable warn -WarningAction SilentlyContinue; if ($warn) { $warn.Message }"
    ).strip()
