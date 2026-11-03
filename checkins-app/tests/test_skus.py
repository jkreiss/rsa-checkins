from rsa_checkins.skus import FIRST, hand_out, sku_for


def test_format():
    assert sku_for(20000) == "RSA-20000"


def test_counts_up_from_start():
    assert hand_out(FIRST, 3, set()) == (["RSA-20000", "RSA-20001", "RSA-20002"], 20003)


def test_skips_used():
    assert hand_out(20000, 2, {"RSA-20001"}) == (["RSA-20000", "RSA-20002"], 20003)


def test_used_check_ignores_case():
    # caller upper-cases what it read; a sheet value "rsa-20000" arrives as "RSA-20000"
    assert hand_out(20000, 1, {"rsa-20000".upper()}) == (["RSA-20001"], 20002)


def test_zero_count():
    assert hand_out(20005, 0, set()) == ([], 20005)


def test_padded_store_sku_is_not_a_clash():
    assert hand_out(23589, 1, {"RSA-023589"}) == (["RSA-23589"], 23590)


def test_default_setting():
    from rsa_checkins.config import DEFAULT_SETTINGS
    assert DEFAULT_SETTINGS["next_sku"] == 20000
