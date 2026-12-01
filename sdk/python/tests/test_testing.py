"""Tests for the testing helper itself."""

import json

import pytest

from constellation_connector.testing import FakeResponse, fake_session, load_fixture


class TestLoadFixture:
    def test_loads_json_file(self, tmp_path):
        fixtures = tmp_path / "fixtures"
        fixtures.mkdir()
        (fixtures / "data.json").write_text(json.dumps({"x": 1}))
        # Simulate a test file in the parent of fixtures
        fake_test = tmp_path / "test_thing.py"
        fake_test.write_text("")
        assert load_fixture(str(fake_test), "data.json") == {"x": 1}

    def test_loads_text_file(self, tmp_path):
        fixtures = tmp_path / "fixtures"
        fixtures.mkdir()
        (fixtures / "data.txt").write_text("hello")
        fake_test = tmp_path / "test_thing.py"
        fake_test.write_text("")
        assert load_fixture(str(fake_test), "data.txt") == "hello"

    def test_nested_path(self, tmp_path):
        nested = tmp_path / "fixtures" / "subdir"
        nested.mkdir(parents=True)
        (nested / "x.json").write_text("[1,2,3]")
        fake_test = tmp_path / "t.py"
        fake_test.write_text("")
        assert load_fixture(str(fake_test), "subdir", "x.json") == [1, 2, 3]

    def test_missing_raises(self, tmp_path):
        fake_test = tmp_path / "t.py"
        fake_test.write_text("")
        with pytest.raises(FileNotFoundError):
            load_fixture(str(fake_test), "no.json")


class TestFakeResponse:
    def test_json_body_serialized(self):
        r = FakeResponse(200, json_body={"x": 1})
        assert r.json() == {"x": 1}
        assert r.text == '{"x": 1}'

    def test_text_only(self):
        r = FakeResponse(200, text="hello")
        assert r.text == "hello"
        assert r.content == b"hello"

    def test_headers_default_empty_dict(self):
        r = FakeResponse(200)
        assert r.headers == {}

    def test_status_propagated(self):
        r = FakeResponse(503, text="down")
        assert r.status_code == 503


class TestFakeSession:
    def test_sequence_returns_in_order(self):
        responses = [FakeResponse(200, json_body={"i": i}) for i in range(3)]
        session = fake_session(responses)
        for i in range(3):
            r = session.request("GET", "https://x.example.com/foo")
            assert r.json() == {"i": i}

    def test_sequence_overrun_raises(self):
        session = fake_session([FakeResponse(200, json_body={})])
        session.request("GET", "https://x.example.com/foo")
        with pytest.raises(AssertionError, match="more requests than fixtures"):
            session.request("GET", "https://x.example.com/foo")

    def test_routing_by_suffix(self):
        session = fake_session(
            {
                ("GET", "/users"): FakeResponse(200, json_body=["alice"]),
                ("POST", "/users"): FakeResponse(201, json_body={"created": True}),
            }
        )
        r = session.request("GET", "https://api.example.com/users")
        assert r.json() == ["alice"]
        r = session.request("POST", "https://api.example.com/users")
        assert r.json() == {"created": True}

    def test_routing_unknown_raises(self):
        session = fake_session({("GET", "/x"): FakeResponse(200, json_body={})})
        with pytest.raises(AssertionError, match="unexpected request"):
            session.request("GET", "https://api.example.com/y")
