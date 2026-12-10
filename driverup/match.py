"""Paket shu kompyuterga mos va o'rnatilganidan yangiroqmi: sof qoidalar."""

import re

_WIN11 = {"21h2": 22000, "22h2": 22621, "23h2": 22631, "24h2": 26100, "25h2": 26200, "26h1": 28000}
_WIN10 = {"1607": 14393, "1703": 15063, "1709": 16299, "1803": 17134, "1809": 17763, "1903": 18362,
          "1909": 18363, "2004": 19041, "vibranium": 19041, "21h2": 19044, "22h2": 19045}


def _min_build(product):
    """Bitta "Windows ..." yozuvi talab qiladigan eng kichik build; mos kelmaydigan bo'lsa None."""
    text = product.lower()
    if "server" in text.split(",")[0]:
        return None
    if text.startswith("windows 11"):
        base, versions = 22000, _WIN11
    elif text.startswith("windows 10"):
        base, versions = 10240, _WIN10
    elif text.startswith("windows - client"):
        base, versions = 19044, {"21h2": 19044, **{k: v for k, v in _WIN11.items() if k != "21h2"}}
    else:
        return None
    return next((build for name, build in versions.items() if re.search(rf"\b{name}\b", text)), base)


def compatible_build(products, build):
    """Mahsulotlar ro'yxatidan shu build'ga mos eng yangi talab; mos kelmasa None."""
    found = [_min_build(part) for part in re.split(r"(?=Windows [\d-])", products)]
    return max((b for b in found if b is not None and b <= build), default=None)


def date_key(text):
    """"11/16/2025" (katalog) yoki "2025-11-16" (Windows) -> (2025, 11, 16)."""
    if match := re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", text.strip()):
        month, day, year = map(int, match.groups())
        return year, month, day
    if match := re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", text.strip()):
        return tuple(map(int, match.groups()))
    return 0, 0, 0


def version_key(version):
    return tuple(int(n) for n in re.findall(r"\d+", version))


def is_newer(date, version, device):
    """Windows'ning umumiy drayveri o'rniga har qanday ishlab chiqaruvchi drayveri yaxshiroq."""
    if device.problem or device.driver_provider in ("", "Microsoft"):
        return True
    if version_key(version) == version_key(device.driver_version):
        return False
    return (date_key(date), version_key(version)) > (date_key(device.driver_date), version_key(device.driver_version))
