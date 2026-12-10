"""Microsoft Update Catalog (catalog.update.microsoft.com).

Saytda rasmiy API yo'q, shuning uchun uning HTML sahifalari o'qiladi. Sayt o'zgarsa,
shu fayldagi parse_* funksiyalari yangilanadi.
"""

import base64
import hashlib
import html
import json
import re
import urllib.parse
import urllib.request
from dataclasses import dataclass

BASE = "https://www.catalog.update.microsoft.com/"
USER_AGENT = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}


@dataclass
class Package:
    update_id: str
    title: str
    products: str
    classification: str
    date: str
    version: str
    size: int


@dataclass
class Detail:
    architectures: set
    hardware_ids: set  # kichik harflarda
    version_date: str  # drayverning o'z sanasi (paket e'lon qilingan sana emas)


@dataclass
class Link:
    url: str
    sha256: str  # base64


def _text(fragment):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", fragment)).split())


def parse_search(page):
    packages = []
    for row in re.finditer(r'<tr id="([0-9a-fA-F-]{36})_R\d+".*?</tr>', page, re.S):
        update_id, body = row.group(1), row.group(0)
        cells = {
            int(c.group(1)): c.group(2)
            for c in re.finditer(rf'<td[^>]*id="{update_id}_C(\d)_R\d+"[^>]*>(.*?)</td>', body, re.S)
        }
        if len(cells) < 6:
            continue
        size = re.search(r'_originalSize">(\d+)<', body)
        packages.append(Package(
            update_id=update_id, title=_text(cells[1]), products=_text(cells[2]),
            classification=_text(cells[3]), date=_text(cells[4]), version=_text(cells[5]),
            size=int(size.group(1)) if size else 0,
        ))
    return packages


def parse_detail(page):
    architectures = set()
    if arch := re.search(r'<div id="archDiv">(.*?)</div>', page, re.S):
        value = _text(arch.group(1)).partition(":")[2]
        architectures = {a.strip().upper() for a in value.split(",") if a.strip()}

    hardware_ids = set()
    if box := re.search(r'id="driverhwIDs"[^>]*>', page):
        item = re.compile(r"\s*<div[^>]*>\s*([^<]*?)\s*</div>")
        position = box.end()
        while entry := item.match(page, position):
            hardware_ids.add(html.unescape(entry.group(1)).lower())
            position = entry.end()
    date = re.search(r'id="ScopedViewHandler_versionDate"[^>]*>([^<]*)<', page)
    return Detail(architectures, hardware_ids, date.group(1).strip() if date else "")


def parse_download(page):
    def values(name):
        return dict(re.findall(rf"files\[(\d+)\]\.{name}\s*=\s*'([^']*)'", page))

    hashes = values("sha256")
    return [Link(url, hashes.get(index, "")) for index, url in values("url").items()]


def is_microsoft_url(url):
    parts = urllib.parse.urlsplit(url)
    return parts.scheme == "https" and (parts.hostname or "").endswith((".windowsupdate.com", ".microsoft.com"))


def _fetch(url, data=None):
    body = urllib.parse.urlencode(data).encode() if data else None
    with urllib.request.urlopen(urllib.request.Request(url, body, USER_AGENT), timeout=40) as response:
        return response.read().decode("utf-8", "replace")


def _open(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=USER_AGENT), timeout=60)


class Catalog:
    def __init__(self, fetch=_fetch, opener=_open):
        self._fetch = fetch
        self._open = opener

    def search(self, query):
        return parse_search(self._fetch(BASE + "Search.aspx?q=" + urllib.parse.quote(query)))

    def detail(self, update_id):
        return parse_detail(self._fetch(BASE + "ScopedViewInline.aspx?updateid=" + update_id))

    def links(self, update_id):
        payload = json.dumps([{"size": 0, "languages": "", "uidInfo": update_id, "updateID": update_id}])
        return parse_download(self._fetch(BASE + "DownloadDialog.aspx", {"updateIDs": payload}))

    def download(self, link, target):
        """Faylni yuklaydi va SHA-256 ni tekshiradi; mos kelmasa fayl qolmaydi."""
        if not is_microsoft_url(link.url):
            raise ValueError(f"Havola Microsoft serveriga olib bormaydi: {link.url}")
        if not link.sha256:
            raise ValueError("Katalog fayl uchun nazorat yig'indisi bermadi.")
        partial = target.with_suffix(".part")
        digest = hashlib.sha256()
        try:
            with self._open(link.url) as source, open(partial, "wb") as out:
                while chunk := source.read(65536):
                    digest.update(chunk)
                    out.write(chunk)
            if base64.b64encode(digest.digest()).decode() != link.sha256:
                raise ValueError("Yuklangan faylning nazorat yig'indisi mos kelmadi.")
            partial.replace(target)
        finally:
            partial.unlink(missing_ok=True)
