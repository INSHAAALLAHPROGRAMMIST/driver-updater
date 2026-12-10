"""Qurilmaga mos paketni topish, yuklash va ochish."""

import re

from .devices import search_queries
from .match import compatible_build, date_key, is_newer, version_key
from .pnp import extract_cab

MAX_CHECKED = 8  # bitta so'rov uchun sahifasi ochib tekshiriladigan paketlar soni

NOT_FOUND = "mos drayver topilmadi"
UP_TO_DATE = "o'rnatilgan drayver yangi yoki shu versiya"


def find_package(catalog, device, windows):
    """(paket, "") yoki (None, sabab). Paket Windows build, arxitektura va qurilma ID bo'yicha mos."""
    reason, checked = NOT_FOUND, set()
    for query in search_queries(device):
        candidates = []
        for package in search_packages(catalog, query, windows):
            build = compatible_build(package.products, windows["build"])
            if build is not None and package.classification.startswith("Drivers"):
                candidates.append((date_key(package.date), version_key(package.version), build, package))
        candidates.sort(key=lambda c: c[:3], reverse=True)

        for *_, package in candidates[:MAX_CHECKED]:
            if package.update_id in checked:
                continue
            checked.add(package.update_id)
            detail = catalog.detail(package.update_id)
            if windows["arch"] not in detail.architectures or not detail.hardware_ids & device.all_ids:
                continue
            if is_newer(detail.version_date or package.date, package.version, device):
                return package, ""
            reason = UP_TO_DATE
    return None, reason


def search_packages(catalog, query, windows):
    """Bitta so'rov natijalari, takrorsiz.

    Katalog faqat birinchi 25 tani beradi va ular boshqa Windows uchun bo'lib chiqishi mumkin,
    shuning uchun so'rov Windows nomi bilan ham yuboriladi.
    """
    name = "Windows 11" if windows["build"] >= 22000 else "Windows 10"
    found = {}
    for text in (f"{query} {name}", query):
        for package in catalog.search(text):
            found.setdefault(package.update_id, package)
    return found.values()


def folder_name(device, package):
    name = re.sub(r"[^\w.-]+", "_", device.name).strip("_.")[:50] or "qurilma"
    return f"{name}_{package.update_id[:8]}"


def download_package(catalog, device, package, base_dir, extract=extract_cab):
    """Paketni base_dir/CAB ga yuklab, base_dir/INF ga ochadi. INF papkasini qaytaradi."""
    links = catalog.links(package.update_id)
    if not links:
        raise ValueError("Katalog yuklab olish havolasini bermadi.")
    name = folder_name(device, package)
    cab_dir = base_dir / "CAB"
    inf_dir = base_dir / "INF" / name
    cab_dir.mkdir(parents=True, exist_ok=True)
    for index, link in enumerate(links, start=1):
        cab = cab_dir / f"{name}_{index}.cab"
        catalog.download(link, cab)
        extract(cab, inf_dir)
    return inf_dir
