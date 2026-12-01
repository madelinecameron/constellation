from constellation_connector import scrub


def test_drop_removes_named_keys():
    out = scrub.drop({"id": 1, "api_token": "abc", "name": "x"}, ["api_token"])
    assert out == {"id": 1, "name": "x"}


def test_drop_handles_missing_keys():
    out = scrub.drop({"id": 1}, ["api_token", "secret"])
    assert out == {"id": 1}


def test_drop_passes_through_non_mapping():
    assert scrub.drop(None, ["x"]) is None
    assert scrub.drop([1, 2], ["x"]) == [1, 2]


def test_drop_does_not_mutate_input():
    src = {"id": 1, "api_token": "abc"}
    scrub.drop(src, ["api_token"])
    assert "api_token" in src


def test_mask_shows_suffix():
    out = scrub.mask({"secret_key": "sk_live_AbCdEf12345"}, "secret_key")
    assert out == {"secret_key": "***2345"}


def test_mask_short_value_fully_hidden():
    out = scrub.mask({"k": "abc"}, "k", show_last=4)
    assert out == {"k": "***"}


def test_mask_missing_key_noop():
    out = scrub.mask({"a": 1}, "secret")
    assert out == {"a": 1}


def test_mask_non_string_replaced_with_stars():
    out = scrub.mask({"secret": 12345}, "secret")
    assert out == {"secret": "***"}
