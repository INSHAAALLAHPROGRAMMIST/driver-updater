from driverup.pnp import install_folder, interpret_install


def test_exit_codes():
    assert interpret_install(0, "").ok
    assert interpret_install(3010, "").reboot
    assert interpret_install(259, "").ok
    assert "administrator" in interpret_install(5, "").message
    failed = interpret_install(87, "Parametr noto'g'ri")
    assert not failed.ok and "87" in failed.message


def test_folder_without_inf_is_not_sent_to_pnputil(tmp_path):
    result = install_folder(tmp_path)
    assert not result.ok and ".inf" in result.message
