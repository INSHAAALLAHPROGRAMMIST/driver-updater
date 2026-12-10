"""Namunalar katalog sahifalarining 2026-yil dekabrdagi tuzilishini takrorlaydi (qisqartirilgan)."""

import base64
import hashlib
import io

import pytest

from driverup import fetcher
from driverup.catalog import Catalog, Link, parse_detail, parse_download, parse_search
from driverup.devices import Device

NEW11 = "11111111-1111-1111-1111-111111111111"
OK10 = "22222222-2222-2222-2222-222222222222"
ARM = "33333333-3333-3333-3333-333333333333"


def row(uid, products, date, version):
    cells = [" ", f"<a id='{uid}_link'> Realtek Driver ({version}) </a>", products, "Drivers (Networking)", date, version,
             f'<span id="{uid}_size">279 KB</span> <span class="noDisplay" id="{uid}_originalSize">286663</span>']
    body = "".join(f'<td class="r" id="{uid}_C{i}_R0"> {c} </td>' for i, c in enumerate(cells))
    return f'<tr id="{uid}_R0" style="x"> {body} </tr>'


SEARCH = "<table>" + "".join([
    row(NEW11, "Windows 11 Client, version 24H2 and later, Servicing Drivers", "12/1/2025", "3.0.0.0"),
    row(ARM, "Windows 10, Vibranium and later, Servicing Drivers", "11/20/2025", "2.5.0.0"),
    row(OK10, "Windows 10, Vibranium and later, Servicing Drivers", "11/15/2025", "2.0.0.0"),
]) + "</table>"


def detail(arch, hwid, version_date="11/15/2025"):
    return (f'<span id="ScopedViewHandler_versionDate">{version_date}</span>'
            f'<div id="archDiv"> <span class="labelTitle">Architecture:</span> {arch} </div>'
            f'<div class="box" id="driverhwIDs" TABINDEX="1"> <div style="x"> {hwid} </div> '
            f'<div style="x"> pci\\ven_10ec&amp;dev_9999 </div> </div> <div> boshqa </div>')


CAB = b"MSCF sinov"
SHA = base64.b64encode(hashlib.sha256(CAB).digest()).decode()
DIALOG = f"""downloadInformation[0].files[0].url = 'https://catalog.s.download.windowsupdate.com/c/a.cab';
downloadInformation[0].files[0].digest = 'x=';
downloadInformation[0].files[0].sha256 = '{SHA}';"""

HWID = "pci\\ven_10ec&amp;dev_8168"
WINDOWS = {"build": 19045, "arch": "AMD64"}


def fake_catalog(content=CAB):
    def fetch(url, data=None):
        if "Search.aspx" in url:
            return SEARCH
        if "DownloadDialog" in url:
            return DIALOG
        return detail("ARM64" if ARM in url else "AMD64", HWID)

    return Catalog(fetch, lambda url: io.BytesIO(content))


def nic(**kwargs):
    return Device("Realtek PCIe GbE", [r"PCI\VEN_10EC&DEV_8168&REV_15", r"PCI\VEN_10EC&DEV_8168"], **kwargs)


def test_parsers():
    packages = parse_search(SEARCH)
    assert [p.update_id for p in packages] == [NEW11, ARM, OK10]
    assert (packages[0].version, packages[0].date, packages[0].size) == ("3.0.0.0", "12/1/2025", 286663)
    page = parse_detail(detail("AMD64", HWID))
    assert page.architectures == {"AMD64"}
    assert page.version_date == "11/15/2025"
    assert page.hardware_ids == {r"pci\ven_10ec&dev_8168", r"pci\ven_10ec&dev_9999"}
    assert parse_download(DIALOG) == [Link("https://catalog.s.download.windowsupdate.com/c/a.cab", SHA)]


def test_picks_package_matching_windows_and_architecture():
    # Eng yangisi Windows 11 uchun, keyingisi ARM64: Windows 10 x64 uchun uchinchisi tanlanadi.
    package, reason = fetcher.find_package(fake_catalog(), nic(), WINDOWS)
    assert (package.update_id, reason) == (OK10, "")


def test_installed_newer_driver_is_kept():
    device = nic(driver_provider="Realtek", driver_version="9.0.0.0", driver_date="2026-01-01")
    assert fetcher.find_package(fake_catalog(), device, WINDOWS) == (None, fetcher.UP_TO_DATE)


def test_unsupported_hardware_is_not_downloaded():
    other = Device("Boshqa", [r"PCI\VEN_8086&DEV_15B8"])
    assert fetcher.find_package(fake_catalog(), other, WINDOWS) == (None, fetcher.NOT_FOUND)


def test_download_verifies_checksum_and_extracts(tmp_path):
    catalog = fake_catalog()
    package, _ = fetcher.find_package(catalog, nic(), WINDOWS)
    extracted = []
    folder = fetcher.download_package(catalog, nic(), package, tmp_path, extract=lambda c, t: extracted.append((c, t)))
    cab = extracted[0][0]
    assert cab.read_bytes() == CAB
    assert folder == tmp_path / "INF" / "Realtek_PCIe_GbE_22222222"


def test_wrong_checksum_leaves_no_file(tmp_path):
    with pytest.raises(ValueError, match="nazorat"):
        fake_catalog(b"buzilgan").download(Link("https://catalog.s.download.windowsupdate.com/a.cab", SHA), tmp_path / "a.cab")
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("url", ["http://download.windowsupdate.com/a.cab", "https://windowsupdate.com.evil.example/a.cab"])
def test_only_microsoft_https_links(tmp_path, url):
    with pytest.raises(ValueError, match="Microsoft"):
        fake_catalog().download(Link(url, SHA), tmp_path / "a.cab")


def test_driver_date_wins_over_publish_date():
    # Paket 11/15/2025 da e'lon qilingan, lekin ichidagi drayver 2022-yilniki: o'rnatilgani (2024) qoladi.
    def fetch(url, data=None):
        return SEARCH if "Search.aspx" in url else detail("AMD64", HWID, "3/1/2022")

    device = nic(driver_provider="Realtek", driver_version="9.0.0.0", driver_date="2024-05-01")
    assert fetcher.find_package(Catalog(fetch), device, WINDOWS) == (None, fetcher.UP_TO_DATE)


def test_search_also_asks_for_this_windows():
    # Oddiy so'rovning birinchi sahifasi faqat Windows 11 paketlari bilan to'lgan holat.
    only11 = "<table>" + row(NEW11, "Windows 11 Client, version 24H2 and later", "12/1/2025", "3.0.0.0") + "</table>"

    def fetch(url, data=None):
        if "Search.aspx" in url:
            return SEARCH if url.endswith("Windows%2010") else only11
        return detail("AMD64", HWID)

    package, _ = fetcher.find_package(Catalog(fetch), nic(), WINDOWS)
    assert package.update_id in (ARM, OK10)
