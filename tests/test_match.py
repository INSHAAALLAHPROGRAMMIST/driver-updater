from driverup.devices import Device
from driverup.match import compatible_build, is_newer

WIN10 = "Windows 10, Vibranium and later, Servicing Drivers, Windows 10, Vibranium and later, Upgrade & Servicing Drivers"
WIN11 = "Windows 11 Client, version 24H2 and later, Servicing Drivers"
CLIENT = "Windows - Client, version 21H2 and later, Servicing Drivers"


def test_windows_11_package_is_not_for_windows_10():
    assert compatible_build(WIN11, 19045) is None
    assert compatible_build(WIN11, 26100) == 26100


def test_windows_10_and_client_packages():
    assert compatible_build(WIN10, 19045) == 19041
    assert compatible_build(WIN10, 18363) is None
    assert compatible_build(CLIENT, 19045) == 19044
    assert compatible_build("Windows 10", 10240) == 10240


def test_old_and_server_products_are_skipped():
    assert compatible_build("Windows 7, Windows 8.1 Drivers", 19045) is None
    assert compatible_build("Windows Server 2019 and later", 19045) is None


def device(**kwargs):
    base = {"driver_provider": "Realtek", "driver_version": "10.50.1.0", "driver_date": "2024-05-01"}
    return Device("x", **{**base, **kwargs})


def test_only_newer_vendor_driver_replaces_installed():
    assert is_newer("11/16/2025", "10.79.0.0", device())
    assert not is_newer("1/10/2023", "10.40.0.0", device())
    assert not is_newer("11/16/2025", "10.50.1.0", device())  # shu versiyaning o'zi


def test_generic_or_broken_driver_is_always_replaced():
    assert is_newer("1/1/2019", "1.0", device(driver_provider="Microsoft"))
    assert is_newer("1/1/2019", "1.0", device(problem=28))
