"""Windows bilan aloqa: buyruqlar, yo'llar, administrator huquqi, jurnal."""

import ctypes
import os
import subprocess
import sys
import time
from pathlib import Path

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
CSIDL_DESKTOP = 0x10
SYSTEM32 = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32"
TOOLS = {
    "expand": SYSTEM32 / "expand.exe",
    "pnputil": SYSTEM32 / "pnputil.exe",
    "powershell": SYSTEM32 / "WindowsPowerShell" / "v1.0" / "powershell.exe",
}


class CommandError(RuntimeError):
    pass


def run(args, timeout=None, encoding="oem"):
    """Windows vositasini oynasiz bajaradi. "oem" - konsol dasturlari yozadigan kodlash.

    To'liq yo'l ishlatiladi: aks holda EXE yonidagi soxta pnputil.exe administrator huquqida ishga tushardi.
    """
    return subprocess.run(
        [str(TOOLS[args[0]]), *args[1:]], capture_output=True, encoding=encoding, errors="replace",
        creationflags=NO_WINDOW, timeout=timeout,
    )


def powershell(script, timeout=300):
    prefix = "[Console]::OutputEncoding=[Text.Encoding]::UTF8; $ErrorActionPreference='Stop'; "
    result = run(
        ["powershell", "-NoProfile", "-NonInteractive", "-Command", prefix + script],
        timeout=timeout, encoding="utf-8",
    )
    if result.returncode != 0:
        raise CommandError((result.stderr or result.stdout).strip()[:500])
    return result.stdout


def is_admin():
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except (AttributeError, OSError):
        return False


def relaunch_as_admin():
    """Dasturni administrator sifatida qayta ochadi. Foydalanuvchi rad etsa, False."""
    if getattr(sys, "frozen", False):
        args, cwd = "", None
    else:
        args, cwd = "-m driverup", str(Path(__file__).resolve().parent.parent)
    return ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, args, cwd, 1) > 32


def desktop_dir():
    """Haqiqiy ish stoli (OneDrive'ga ko'chirilgan bo'lsa ham)."""
    buffer = ctypes.create_unicode_buffer(260)
    if ctypes.windll.shell32.SHGetFolderPathW(None, CSIDL_DESKTOP, None, 0, buffer) == 0:
        return Path(buffer.value)
    return Path.home() / "Desktop"


def data_dir():
    path = Path(os.environ.get("APPDATA") or Path.home()) / "DriverUpdater"
    path.mkdir(parents=True, exist_ok=True)
    return path


def journal(message):
    try:
        with open(data_dir() / "driverup.log", "a", encoding="utf-8") as log:
            log.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')}  {message}\n")
    except OSError:
        pass


def windows_info():
    arch = os.environ.get("PROCESSOR_ARCHITEW6432") or os.environ.get("PROCESSOR_ARCHITECTURE", "AMD64")
    return {"build": sys.getwindowsversion().build, "arch": arch.upper()}
