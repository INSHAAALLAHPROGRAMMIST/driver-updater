import pytest

from driverup.devices import Device, load_report, save_report, search_queries, tidy


def pci(**kwargs):
    return Device("Tarmoq", [r"PCI\VEN_10EC&DEV_8168&SUBSYS_86771043&REV_15", r"PCI\VEN_10EC&DEV_8168"], **kwargs)


def test_queries_go_from_specific_to_generic():
    assert search_queries(pci()) == [r"PCI\VEN_10EC&DEV_8168&SUBSYS_86771043", r"PCI\VEN_10EC&DEV_8168"]


def test_audio_devices_are_searched():
    audio = Device("Ovoz", [r"HDAUDIO\FUNC_01&VEN_10EC&DEV_0887&SUBSYS_10438797&REV_1003"])
    assert audio.is_hardware
    assert search_queries(audio)[-1] == r"HDAUDIO\FUNC_01&VEN_10EC&DEV_0887"


def test_virtual_devices_are_ignored():
    virtual = Device("Virtual", [r"ROOT\VOLMGR"])
    assert not virtual.is_hardware
    assert search_queries(virtual) == []


def test_needs_driver():
    assert pci(problem=28).needs_driver
    assert not pci(problem=22).needs_driver  # foydalanuvchi o'zi o'chirib qo'ygan
    assert not pci(driver_provider="Realtek").needs_driver
    basic = Device("Basic Display", [r"PCI\VEN_8086&DEV_46A6"], device_class="Display", driver_provider="Microsoft")
    assert basic.needs_driver


def test_report_round_trip(tmp_path):
    path = tmp_path / "q.json"
    save_report(path, [pci(problem=28)], {"build": 19045, "arch": "AMD64"})
    windows, devices = load_report(path)
    assert windows == {"build": 19045, "arch": "AMD64"}
    assert devices == [pci(problem=28)]


@pytest.mark.parametrize("content", ["salom", "[]", '{"format": "boshqa"}'])
def test_foreign_file_is_rejected(tmp_path, content):
    path = tmp_path / "q.json"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(ValueError, match="qurilmalar ro'yxati emas"):
        load_report(path)


def test_tidy_removes_repeats_and_virtual_devices():
    inbox = Device("A protsessor", [r"ACPI\GENUINEINTEL"], driver_provider="Microsoft")
    vendor = pci(driver_provider="Realtek")
    broken = Device("Z noma'lum", [r"PCI\VEN_8086&DEV_51A3"], problem=28)
    result = tidy([inbox, inbox, vendor, Device("Virtual", [r"ROOT\VOLMGR"]), broken])
    assert result == [broken, vendor, inbox]
