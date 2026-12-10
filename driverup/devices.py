"""Kompyuterdagi qurilmalar: yig'ish, faylga saqlash va katalog uchun qidiruv so'zlari."""

import json
import re
from dataclasses import asdict, dataclass, field

from .system import powershell, windows_info

REPORT_FORMAT = "driverup-devices"

# Haqiqiy apparat ulanadigan shinalar. ROOT\, SWD\, STORAGE\ kabi virtual qurilmalar olinmaydi.
BUSES = ("PCI\\", "USB\\", "HDAUDIO\\", "INTELAUDIO\\", "ACPI\\", "HID\\", "BTHENUM\\", "BTH\\", "SD\\")

PROBLEM_DISABLED = 22

_GENERIC = (
    r"^PCI\\VEN_[0-9A-F]{4}&DEV_[0-9A-F]{4}",
    r"^(?:USB|HID)\\VID_[0-9A-F]{4}&PID_[0-9A-F]{4}(?:&MI_[0-9A-F]{2})?",
    r"^(?:HDAUDIO|INTELAUDIO)\\FUNC_[0-9A-F]{2}&VEN_[0-9A-F]{4}&DEV_[0-9A-F]{4}",
)

_SCRIPT = (
    "$drivers = @{}; "
    "Get-CimInstance Win32_PnPSignedDriver | ForEach-Object { if ($_.DeviceID) { $drivers[$_.DeviceID] = $_ } }; "
    "$list = Get-CimInstance Win32_PnPEntity | Where-Object { $_.HardwareID } | ForEach-Object { "
    "  $d = $drivers[$_.DeviceID]; "
    "  $date = ''; if ($d.DriverDate) { $date = $d.DriverDate.ToString('yyyy-MM-dd') }; "
    "  [pscustomobject]@{ name = $_.Name; device_class = $_.PNPClass; problem = $_.ConfigManagerErrorCode; "
    "    hardware_ids = @($_.HardwareID); compatible_ids = @($_.CompatibleID); "
    "    driver_version = $d.DriverVersion; driver_date = $date; driver_provider = $d.DriverProviderName } }; "
    "ConvertTo-Json -InputObject @($list) -Depth 4 -Compress"
)


@dataclass
class Device:
    name: str
    hardware_ids: list = field(default_factory=list)
    compatible_ids: list = field(default_factory=list)
    device_class: str = ""
    problem: int = 0
    driver_version: str = ""
    driver_date: str = ""  # yyyy-mm-dd
    driver_provider: str = ""

    @property
    def all_ids(self):
        return {i.lower() for i in self.hardware_ids + self.compatible_ids}

    @property
    def is_hardware(self):
        return any(i.upper().startswith(BUSES) for i in self.hardware_ids)

    @property
    def needs_driver(self):
        """Muammoli qurilma yoki video/ovoz uchun Windows'ning umumiy drayveri turibdi."""
        if self.problem not in (0, PROBLEM_DISABLED):
            return True
        return (
            self.driver_provider == "Microsoft"
            and self.device_class.lower() in ("display", "media")
            and any(i.upper().startswith(("PCI\\", "HDAUDIO\\")) for i in self.hardware_ids)
        )


def _text(value):
    return str(value) if value is not None else ""


def device_from_dict(raw):
    return Device(
        name=_text(raw.get("name")) or "Noma'lum qurilma",
        hardware_ids=[str(i) for i in raw.get("hardware_ids") or [] if i],
        compatible_ids=[str(i) for i in raw.get("compatible_ids") or [] if i],
        device_class=_text(raw.get("device_class")),
        problem=int(raw.get("problem") or 0),
        driver_version=_text(raw.get("driver_version")),
        driver_date=_text(raw.get("driver_date")),
        driver_provider=_text(raw.get("driver_provider")),
    )


def tidy(devices):
    """Apparat qurilmalar, takrorsiz (12 ta protsessor yadrosi bitta qator).

    Tartib: drayver kerak bo'lganlari, keyin ishlab chiqaruvchi drayveri borlari, keyin qolganlari.
    """
    unique = {}
    for d in devices:
        if d.is_hardware:
            unique.setdefault((d.name, tuple(search_queries(d)), d.driver_version, d.problem), d)
    return sorted(unique.values(), key=lambda d: (not d.needs_driver, d.driver_provider == "Microsoft", d.name.lower()))


def collect():
    """Shu kompyuterning qurilmalari."""
    return tidy([device_from_dict(raw) for raw in json.loads(powershell(_SCRIPT))])


def save_report(path, devices, windows=None):
    report = {
        "format": REPORT_FORMAT,
        "windows": windows or windows_info(),
        "devices": [asdict(d) for d in devices],
    }
    with open(path, "w", encoding="utf-8") as out:
        json.dump(report, out, ensure_ascii=False, indent=1)


def load_report(path):
    """Saqlangan ro'yxatdan (windows, devices) qaytaradi."""
    try:
        with open(path, "r", encoding="utf-8-sig") as source:
            report = json.load(source)
        if report["format"] != REPORT_FORMAT:
            raise KeyError("format")
        windows = {"build": int(report["windows"]["build"]), "arch": str(report["windows"]["arch"]).upper()}
        return windows, [device_from_dict(raw) for raw in report["devices"]]
    except (ValueError, KeyError, TypeError, AttributeError) as error:
        raise ValueError("Bu Driver Updater saqlagan qurilmalar ro'yxati emas.") from error


def search_queries(device):
    """Katalogga yuboriladigan so'rovlar: avval aniq ID, keyin umumiyrog'i."""
    ids = [i.upper() for i in device.hardware_ids if i.upper().startswith(BUSES)]
    if not ids:
        return []
    queries = [re.sub(r"&REV_[0-9A-F]+", "", ids[0])]
    for pattern in _GENERIC:
        match = re.match(pattern, ids[0])
        if match and match.group(0) not in queries:
            queries.append(match.group(0))
    return queries
