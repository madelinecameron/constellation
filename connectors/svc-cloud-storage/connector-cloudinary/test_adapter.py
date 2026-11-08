"""Tests for the Cloudinary adapter.

We pin a ``fake_session`` per test that covers both the Admin API and Upload
API clients (the adapter shares a session factory). Tests assert (a) the URL
the adapter targeted, (b) the auth shape (HTTP Basic vs signed form), and
(c) the param translation from snake_case schema -> Cloudinary wire shape.
"""

from __future__ import annotations

import hashlib
import json
from urllib.parse import parse_qs, urlparse

import pytest
from clawband_connector import (
    BAD_REQUEST,
    ExecutionError,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
)
from clawband_connector.testing import FakeResponse, fake_session

from adapter import API_BASE, API_V2_BASE, DELIVERY_BASE, CloudinaryAdapter


CREDS = {
    "cloud_name": "demo",
    "api_key": "123456789",
    "api_secret": "sekret-shh",
}


def _adapter(session) -> CloudinaryAdapter:
    adapter = CloudinaryAdapter()
    adapter._session_factory = lambda: session
    # Defang HTTPClient retry backoff so error-mapping tests don't sleep.
    original = adapter._http

    def _patched(base_url: str):
        client = original(base_url)
        client.backoff_base = 0
        client.backoff_max = 0
        return client

    adapter._http = _patched
    return adapter


class TestCredentials:
    def test_missing_credentials(self):
        adapter = _adapter(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("cloudinary.ping", {}, {})
        assert exc.value.code == BAD_REQUEST

    def test_missing_one_field(self):
        adapter = _adapter(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "cloudinary.ping",
                {},
                {"cloud_name": "demo", "api_key": "k"},
            )
        assert exc.value.code == BAD_REQUEST

    def test_unknown_capability(self):
        adapter = _adapter(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("cloudinary.nope", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestPingAdminAuth:
    def test_ping_uses_basic_auth(self):
        session = fake_session([FakeResponse(200, json_body={"status": "ok"})])
        adapter = _adapter(session)
        result = adapter.execute("cloudinary.ping", {}, CREDS)
        assert result["status"] == "ok"
        call = session.request.call_args
        assert call.args[1].endswith(f"{API_BASE}/demo/ping")
        assert call.kwargs["auth"] == (CREDS["api_key"], CREDS["api_secret"])


class TestUploadSignature:
    def test_upload_signs_and_excludes_file(self):
        # The signature must be computed over sorted non-excluded params with
        # api_secret appended. Asserting bit-for-bit makes regressions obvious.
        session = fake_session(
            [FakeResponse(200, json_body={"public_id": "demo/x", "bytes": 42})]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "cloudinary.upload",
            {
                "file": "https://example.com/cat.jpg",
                "public_id": "demo/cat",
                "tags": ["hero", "feline"],
                "overwrite": True,
            },
            CREDS,
        )
        assert result["public_id"] == "demo/x"

        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/auto/upload")
        form = call.kwargs["data"]
        assert form["api_key"] == CREDS["api_key"]
        assert form["file"] == "https://example.com/cat.jpg"
        # Tags must be comma-joined on the wire.
        assert form["tags"] == "hero,feline"
        assert form["overwrite"] == "true"

        # Reconstruct what the signature should be: excluded keys
        # (file, resource_type, cloud_name, api_key, signature) are stripped.
        signed = {
            k: form[k]
            for k in form
            if k not in {"file", "resource_type", "cloud_name", "api_key", "signature"}
        }
        to_sign = (
            "&".join(f"{k}={signed[k]}" for k in sorted(signed)) + CREDS["api_secret"]
        )
        expected = hashlib.sha1(to_sign.encode()).hexdigest()
        assert form["signature"] == expected

    def test_upload_targets_resource_type_path(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter(session)
        adapter.execute(
            "cloudinary.upload",
            {"file": "https://x/y.mp4", "resource_type": "video"},
            CREDS,
        )
        assert session.request.call_args.args[1].endswith("/video/upload")

    def test_upload_scrubs_defensive_credentials(self):
        # Cloudinary doesn't echo api_secret today, but the adapter drops it
        # defensively so a future regression can't leak credentials.
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "public_id": "x",
                        "api_secret": "LEAKED",
                        "api_key": "LEAKED",
                    },
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "cloudinary.upload", {"file": "https://x/y.jpg"}, CREDS
        )
        assert "api_secret" not in result
        assert "api_key" not in result
        assert result["public_id"] == "x"


class TestGetAsset:
    def test_get_asset_admin_path(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "public_id": "folder/cat",
                        "bytes": 100,
                    },
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "cloudinary.get_asset",
            {
                "public_id": "folder/cat",
                "include_colors": True,
                "include_image_metadata": True,
            },
            CREDS,
        )
        assert result["bytes"] == 100
        call = session.request.call_args
        assert call.args[1].endswith(
            f"{API_BASE}/demo/resources/image/upload/folder/cat"
        )
        assert call.kwargs["params"]["colors"] == "true"
        assert call.kwargs["params"]["image_metadata"] == "true"
        assert call.kwargs["auth"] == (CREDS["api_key"], CREDS["api_secret"])

    def test_get_asset_scrubs(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"public_id": "x", "api_secret": "LEAKED"},
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute("cloudinary.get_asset", {"public_id": "x"}, CREDS)
        assert "api_secret" not in result

    @pytest.mark.parametrize(
        "params",
        [
            {"public_id": "../../../triggers"},
            {"public_id": "a/../../config"},
            {"public_id": "x", "resource_type": "../config?settings=true#"},
            {"public_id": "x", "type": "../.."},
        ],
    )
    def test_get_asset_rejects_traversal(self, params):
        _bad_request("cloudinary.get_asset", params)


class TestV1PathValidation:
    @pytest.mark.parametrize(
        "capability,params",
        [
            ("cloudinary.list_resources", {"resource_type": "../config"}),
            ("cloudinary.list_tags", {"resource_type": "../triggers"}),
            ("cloudinary.delete_asset", {"public_ids": ["a"], "resource_type": ".."}),
            ("cloudinary.delete_by_tag", {"tag": ".."}),
            (
                "cloudinary.rename",
                {"from_public_id": "a", "to_public_id": "b", "resource_type": ".."},
            ),
            (
                "cloudinary.update_tags",
                {"public_ids": ["a"], "command": "add", "resource_type": "x/y"},
            ),
            (
                "cloudinary.update_context",
                {"public_ids": ["a"], "command": "add", "resource_type": "x/y"},
            ),
            ("cloudinary.generate_archive", {"tags": ["a"], "resource_type": ".."}),
            ("cloudinary.upload", {"file": "https://x/y.jpg", "resource_type": ".."}),
            ("cloudinary.transform_url", {"public_id": "a", "resource_type": ".."}),
        ],
    )
    def test_rejects_bad_resource_type_or_segment(self, capability, params):
        _bad_request(capability, params)


class TestListResources:
    def test_list_clamps_and_passes_filters(self):
        session = fake_session(
            [FakeResponse(200, json_body={"resources": [], "next_cursor": ""})]
        )
        adapter = _adapter(session)
        adapter.execute(
            "cloudinary.list_resources",
            {
                "prefix": "avatars/",
                "max_results": 9_999,
                "tags": True,
                "context": True,
                "next_cursor": "nc1",
            },
            CREDS,
        )
        params = session.request.call_args.kwargs["params"]
        assert params["prefix"] == "avatars/"
        assert params["max_results"] == 500
        assert params["tags"] == "true"
        assert params["next_cursor"] == "nc1"


class TestSearch:
    def test_search_posts_expression(self):
        session = fake_session(
            [FakeResponse(200, json_body={"total_count": 1, "resources": []})]
        )
        adapter = _adapter(session)
        adapter.execute(
            "cloudinary.search",
            {
                "expression": "tags:hero",
                "max_results": 999,
                "with_field": ["context", "tags"],
                "aggregate": ["format"],
            },
            CREDS,
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/resources/search")
        body = call.kwargs["json"]
        assert body["expression"] == "tags:hero"
        assert body["max_results"] == 500
        assert body["with_field"] == ["context", "tags"]
        assert body["aggregate"] == ["format"]
        assert call.kwargs["auth"] == (CREDS["api_key"], CREDS["api_secret"])

    def test_search_allows_empty_expression(self):
        session = fake_session(
            [FakeResponse(200, json_body={"total_count": 0, "resources": []})]
        )
        adapter = _adapter(session)
        adapter.execute("cloudinary.search", {"expression": ""}, CREDS)
        # Empty string is valid (match-all); _required would reject it.
        body = session.request.call_args.kwargs["json"]
        assert body["expression"] == ""

    def test_search_missing_expression(self):
        adapter = _adapter(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("cloudinary.search", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestDelete:
    def test_delete_asset(self):
        session = fake_session(
            [FakeResponse(200, json_body={"deleted": {"x": "deleted"}})]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "cloudinary.delete_asset",
            {"public_ids": ["x", "y"], "invalidate": True},
            CREDS,
        )
        assert result["deleted"]["x"] == "deleted"
        call = session.request.call_args
        assert call.args[0] == "DELETE"
        assert call.args[1].endswith("/resources/image/upload")
        assert call.kwargs["params"]["public_ids[]"] == ["x", "y"]
        assert call.kwargs["params"]["invalidate"] == "true"
        assert call.kwargs["auth"] == (CREDS["api_key"], CREDS["api_secret"])

    def test_delete_by_tag(self):
        session = fake_session([FakeResponse(200, json_body={"deleted_counts": {}})])
        adapter = _adapter(session)
        adapter.execute(
            "cloudinary.delete_by_tag",
            {"tag": "promo/spring"},
            CREDS,
        )
        # Tag with slash must be percent-encoded.
        url = session.request.call_args.args[1]
        assert "/resources/image/tags/promo%2Fspring" in url


class TestRenameAndTags:
    def test_rename_uses_upload_endpoint(self):
        session = fake_session([FakeResponse(200, json_body={"public_id": "new"})])
        adapter = _adapter(session)
        adapter.execute(
            "cloudinary.rename",
            {
                "from_public_id": "old",
                "to_public_id": "new",
                "overwrite": True,
                "invalidate": True,
            },
            CREDS,
        )
        call = session.request.call_args
        assert call.args[1].endswith("/image/rename")
        form = call.kwargs["data"]
        assert form["from_public_id"] == "old"
        assert form["to_public_id"] == "new"
        assert form["overwrite"] == "true"
        assert form["invalidate"] == "true"
        # Signature exists.
        assert "signature" in form
        assert form["api_key"] == CREDS["api_key"]

    def test_update_tags_joins_with_comma(self):
        session = fake_session([FakeResponse(200, json_body={"public_ids": ["a"]})])
        adapter = _adapter(session)
        adapter.execute(
            "cloudinary.update_tags",
            {
                "public_ids": ["a", "b"],
                "command": "add",
                "tags": ["hero", "feature"],
            },
            CREDS,
        )
        form = session.request.call_args.kwargs["data"]
        # ``tag`` is the wire field; multiple are comma-joined.
        assert form["tag"] == "hero,feature"
        assert form["public_ids[]"] == ["a", "b"]
        assert "public_ids" not in form
        assert form["command"] == "add"
        _assert_form_signature(form)

    def test_update_context_pipe_joins(self):
        session = fake_session([FakeResponse(200, json_body={"public_ids": ["a"]})])
        adapter = _adapter(session)
        adapter.execute(
            "cloudinary.update_context",
            {
                "public_ids": ["a"],
                "command": "add",
                "context": {"k1": "v1", "k2": "v2"},
            },
            CREDS,
        )
        form = session.request.call_args.kwargs["data"]
        # dict -> ``k=v|k=v`` with deterministic sort.
        assert form["context"] == "k1=v1|k2=v2"
        assert form["public_ids[]"] == ["a"]


class TestFolders:
    def test_list_folders_root(self):
        session = fake_session(
            [FakeResponse(200, json_body={"folders": [{"name": "a", "path": "a"}]})]
        )
        adapter = _adapter(session)
        adapter.execute("cloudinary.list_folders", {}, CREDS)
        call = session.request.call_args
        assert call.args[1].endswith("/folders")

    def test_list_folders_path(self):
        session = fake_session([FakeResponse(200, json_body={"folders": []})])
        adapter = _adapter(session)
        adapter.execute("cloudinary.list_folders", {"path": "avatars/users"}, CREDS)
        assert session.request.call_args.args[1].endswith("/folders/avatars/users")

    @pytest.mark.parametrize(
        "path", ["../folder_operations/invite/abc", "a/../../config", "a//b"]
    )
    def test_list_folders_rejects_traversal(self, path):
        _bad_request("cloudinary.list_folders", {"path": path})

    def test_create_folder_rejects_traversal(self):
        _bad_request("cloudinary.create_folder", {"path": "../triggers"})

    def test_create_folder(self):
        session = fake_session(
            [FakeResponse(200, json_body={"success": True, "path": "x"})]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "cloudinary.create_folder", {"path": "campaigns/2026"}, CREDS
        )
        assert result["success"] is True
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/folders/campaigns/2026")


class TestTransformURL:
    def test_basic_url(self):
        adapter = _adapter(fake_session([]))
        result = adapter.execute(
            "cloudinary.transform_url",
            {"public_id": "demo/cat", "transformation": "c_fill,w_500,h_500"},
            CREDS,
        )
        expected = f"{DELIVERY_BASE}/demo/image/upload/c_fill,w_500,h_500/demo/cat"
        assert result["secure_url"] == expected
        assert result["url"].startswith("http://")
        assert result["url"].endswith("c_fill,w_500,h_500/demo/cat")

    def test_versioned_with_format(self):
        adapter = _adapter(fake_session([]))
        result = adapter.execute(
            "cloudinary.transform_url",
            {
                "public_id": "demo/cat",
                "transformation": "f_auto,q_auto",
                "version": 12345,
                "format": "webp",
            },
            CREDS,
        )
        assert "/v12345/" in result["secure_url"]
        assert result["secure_url"].endswith("/demo/cat.webp")

    def test_signed_url_contains_sig(self):
        adapter = _adapter(fake_session([]))
        result = adapter.execute(
            "cloudinary.transform_url",
            {
                "public_id": "secret/asset",
                "transformation": "w_300",
                "sign_url": True,
            },
            CREDS,
        )
        # s--XXXXXXXX-- appears between /upload/ and the transformation.
        assert "/upload/s--" in result["secure_url"]


class TestArchive:
    def test_generate_archive_signs_and_routes(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "url": "https://res.cloudinary.com/demo/.../archive.zip",
                        "expires_at": 1700000000,
                    },
                )
            ]
        )
        adapter = _adapter(session)
        adapter.execute(
            "cloudinary.generate_archive",
            {
                "mode": "download",
                "tags": ["hero"],
                "expires_at": 1700000000,
                "target_format": "zip",
            },
            CREDS,
        )
        call = session.request.call_args
        assert call.args[1].endswith("/image/generate_archive")
        form = call.kwargs["data"]
        assert form["mode"] == "download"
        assert form["target_format"] == "zip"
        assert form["tags[]"] == ["hero"]
        _assert_form_signature(form)


class TestUsage:
    def test_usage(self):
        session = fake_session(
            [FakeResponse(200, json_body={"credits": {"usage": 1, "limit": 25}})]
        )
        adapter = _adapter(session)
        result = adapter.execute("cloudinary.get_usage", {}, CREDS)
        assert result["credits"]["limit"] == 25
        assert session.request.call_args.args[1].endswith("/usage")


class TestErrorMapping:
    def test_401_invalid_token(self):
        session = fake_session([FakeResponse(401, json_body={"error": "bad sig"})])
        adapter = _adapter(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("cloudinary.ping", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    def test_404_not_found(self):
        session = fake_session(
            [FakeResponse(404, json_body={"error": {"message": "not found"}})]
        )
        adapter = _adapter(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("cloudinary.get_asset", {"public_id": "ghost"}, CREDS)
        assert exc.value.code == NOT_FOUND

    def test_429_rate_limited(self):
        # HTTPClient retries 429 up to 3 times then surfaces.
        session = fake_session([FakeResponse(429) for _ in range(4)])
        adapter = _adapter(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("cloudinary.ping", {}, CREDS)
        assert exc.value.code == RATE_LIMITED


LEAK = "LEAKED"


def _run(capability: str, params: dict, body=None):
    session = fake_session([FakeResponse(200, json_body=body or {"ok": True})])
    result = _adapter(session).execute(capability, params, CREDS)
    call = session.request.call_args
    assert call.args[1].startswith(f"{API_BASE}/demo/")
    return call, result


def _bad_request(capability: str, params: dict) -> None:
    adapter = _adapter(fake_session([]))
    with pytest.raises(ExecutionError) as exc:
        adapter.execute(capability, params, CREDS)
    assert exc.value.code == BAD_REQUEST


def _admin(call) -> None:
    assert call.kwargs["auth"] == (CREDS["api_key"], CREDS["api_secret"])


def _signed(call) -> dict:
    form = call.kwargs["data"]
    assert form["api_key"] == CREDS["api_key"]
    assert "signature" in form and "timestamp" in form
    return form


def _assert_form_signature(form: dict) -> None:
    signed = {
        k[:-2] if k.endswith("[]") else k: ",".join(v) if isinstance(v, list) else v
        for k, v in form.items()
        if k not in ("file", "api_key", "signature")
    }
    to_sign = "&".join(f"{k}={signed[k]}" for k in sorted(signed))
    expected = hashlib.sha1((to_sign + CREDS["api_secret"]).encode()).hexdigest()
    assert form["signature"] == expected


class TestConfig:
    def test_get_config(self):
        call, result = _run(
            "cloudinary.get_config",
            {"include_settings": True},
            {"cloud_name": "demo", "settings": {"folder_mode": "dynamic"}},
        )
        assert call.args[0] == "GET"
        assert call.args[1].endswith("/demo/config")
        assert call.kwargs["params"]["settings"] == "true"
        assert result["settings"]["folder_mode"] == "dynamic"
        _admin(call)


class TestResourceListings:
    def test_by_asset_folder(self):
        call, result = _run(
            "cloudinary.list_resources_by_asset_folder",
            {
                "asset_folder": "shoes",
                "tags": True,
                "fields": ["secure_url", "bytes"],
                "direction": "asc",
                "max_results": 900,
            },
            {"resources": [{"public_id": "a"}]},
        )
        assert call.args[1].endswith("/resources/by_asset_folder")
        params = call.kwargs["params"]
        assert params["asset_folder"] == "shoes"
        assert params["tags"] == "true"
        assert params["fields"] == "secure_url,bytes"
        assert params["direction"] == "asc"
        assert params["max_results"] == 500
        assert result["resources"][0]["public_id"] == "a"
        _admin(call)

    def test_by_asset_ids(self):
        call, _ = _run(
            "cloudinary.list_resources_by_asset_ids",
            {"asset_ids": ["a1", "a2"], "context": True},
        )
        assert call.args[1].endswith("/resources/by_asset_ids")
        assert call.kwargs["params"]["asset_ids[]"] == ["a1", "a2"]
        assert call.kwargs["params"]["context"] == "true"

    def test_by_asset_ids_rejects_empty(self):
        _bad_request("cloudinary.list_resources_by_asset_ids", {"asset_ids": []})

    def test_by_tag_encodes(self):
        call, _ = _run(
            "cloudinary.list_resources_by_tag",
            {"tag": "promo/spring", "resource_type": "video", "next_cursor": "c1"},
        )
        assert call.args[1].endswith("/resources/video/tags/promo%2Fspring")
        assert call.kwargs["params"]["next_cursor"] == "c1"

    def test_by_tag_rejects_bad_resource_type(self):
        _bad_request(
            "cloudinary.list_resources_by_tag",
            {"tag": "x", "resource_type": "../usage"},
        )

    def test_by_context(self):
        call, _ = _run(
            "cloudinary.list_resources_by_context",
            {"key": "alt", "value": "hero"},
        )
        assert call.args[1].endswith("/resources/image/context")
        assert call.kwargs["params"]["key"] == "alt"
        assert call.kwargs["params"]["value"] == "hero"

    def test_in_moderation(self):
        call, _ = _run(
            "cloudinary.list_resources_in_moderation",
            {"moderation_kind": "manual", "status": "pending"},
        )
        assert call.args[1].endswith("/resources/image/moderations/manual/pending")

    def test_in_moderation_rejects_unknown_kind(self):
        _bad_request(
            "cloudinary.list_resources_in_moderation",
            {"moderation_kind": "evil", "status": "pending"},
        )

    def test_get_asset_by_asset_id_scrubs(self):
        call, result = _run(
            "cloudinary.get_asset_by_asset_id",
            {"asset_id": "abc123", "include_versions": True},
            {"asset_id": "abc123", "api_secret": LEAK},
        )
        assert call.args[1].endswith("/resources/abc123")
        assert call.kwargs["params"]["versions"] == "true"
        assert "api_secret" not in result
        assert result["asset_id"] == "abc123"

    def test_get_asset_by_asset_id_detail_flags(self):
        call, _ = _run(
            "cloudinary.get_asset_by_asset_id",
            {
                "asset_id": "abc123",
                "include_phash": True,
                "include_quality_analysis": True,
                "include_coordinates": False,
                "max_derived": 500,
                "derived_next_cursor": "cur",
            },
            {"asset_id": "abc123"},
        )
        query = call.kwargs["params"]
        assert query["phash"] == "true"
        assert query["quality_analysis"] == "true"
        assert query["coordinates"] == "false"
        assert query["max_results"] == 100
        assert query["derived_next_cursor"] == "cur"
        assert "related" not in query

    def test_get_asset_by_asset_id_rejects_dot_segment(self):
        _bad_request("cloudinary.get_asset_by_asset_id", {"asset_id": ".."})

    def test_visual_search(self):
        call, _ = _run("cloudinary.visual_search", {"text": "red shoes"})
        assert call.args[1].endswith("/resources/visual_search")
        assert call.kwargs["params"] == {"text": "red shoes"}

    def test_visual_search_requires_one_source(self):
        _bad_request(
            "cloudinary.visual_search",
            {"text": "a", "image_url": "https://x/y.jpg"},
        )


class TestResourceUpdates:
    def test_update_asset(self):
        call, result = _run(
            "cloudinary.update_asset",
            {
                "public_id": "folder/cat",
                "type": "private",
                "tags": ["a", "b"],
                "context": {"alt": "Cat"},
                "metadata": {"color_id": ["red", "green"], "sku": "a=b"},
                "moderation_status": "approved",
            },
            {"public_id": "folder/cat", "api_key": LEAK},
        )
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/resources/image/private/folder/cat")
        body = call.kwargs["json"]
        assert body["tags"] == "a,b"
        assert body["context"] == "alt=Cat"
        assert body["metadata"] == 'color_id=["red", "green"]|sku=a\\=b'
        assert body["moderation_status"] == "approved"
        assert "api_key" not in result
        _admin(call)

    def test_update_asset_requires_a_field(self):
        _bad_request("cloudinary.update_asset", {"public_id": "x"})

    def test_update_asset_rejects_traversal(self):
        _bad_request(
            "cloudinary.update_asset",
            {"public_id": "../../usage", "display_name": "x"},
        )

    def test_update_asset_by_asset_id(self):
        call, _ = _run(
            "cloudinary.update_asset_by_asset_id",
            {"asset_id": "abc", "display_name": "Hero", "asset_folder": "heroes"},
        )
        assert call.args[0] == "PUT"
        assert call.args[1].endswith("/resources/abc")
        assert call.kwargs["json"] == {
            "display_name": "Hero",
            "asset_folder": "heroes",
        }

    def test_restore_assets(self):
        call, _ = _run(
            "cloudinary.restore_assets",
            {"public_ids": ["a", "b"], "versions": ["v1", "v2"]},
        )
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/resources/image/upload/restore")
        assert call.kwargs["json"] == {
            "public_ids": ["a", "b"],
            "versions": ["v1", "v2"],
        }

    def test_restore_assets_by_asset_id(self):
        call, _ = _run("cloudinary.restore_assets_by_asset_id", {"asset_ids": ["a1"]})
        assert call.args[1].endswith("/resources/restore")
        assert call.kwargs["json"] == {"asset_ids": ["a1"]}

    def test_add_related_assets(self):
        call, _ = _run(
            "cloudinary.add_related_assets",
            {"public_id": "dog", "assets_to_relate": ["raw/upload/dog.srt"]},
        )
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/resources/related_assets/image/upload/dog")
        assert call.kwargs["json"] == {"assets_to_relate": ["raw/upload/dog.srt"]}

    def test_delete_related_assets(self):
        call, _ = _run(
            "cloudinary.delete_related_assets",
            {"public_id": "dog", "assets_to_unrelate": ["image/upload/cat"]},
        )
        assert call.args[0] == "DELETE"
        assert call.args[1].endswith("/resources/related_assets/image/upload/dog")
        assert call.kwargs["json"] == {"assets_to_unrelate": ["image/upload/cat"]}

    def test_add_related_assets_by_asset_id(self):
        call, _ = _run(
            "cloudinary.add_related_assets_by_asset_id",
            {"asset_id": "a1", "assets_to_relate": ["a2"]},
        )
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/resources/related_assets/a1")
        assert call.kwargs["json"] == {"assets_to_relate": ["a2"]}

    def test_delete_related_assets_by_asset_id(self):
        call, _ = _run(
            "cloudinary.delete_related_assets_by_asset_id",
            {"asset_id": "a1", "assets_to_unrelate": ["a2"]},
        )
        assert call.args[0] == "DELETE"
        assert call.args[1].endswith("/resources/related_assets/a1")
        assert call.kwargs["json"] == {"assets_to_unrelate": ["a2"]}


class TestResourceDeletes:
    def test_delete_assets_by_asset_id(self):
        call, _ = _run(
            "cloudinary.delete_assets_by_asset_id",
            {"asset_ids": ["a1", "a2"], "invalidate": True, "keep_original": True},
        )
        assert call.args[0] == "DELETE"
        assert call.args[1].endswith("/demo/resources")
        params = call.kwargs["params"]
        assert params["asset_ids[]"] == ["a1", "a2"]
        assert params["invalidate"] == "true"
        assert params["keep_original"] == "true"
        _admin(call)

    def test_delete_by_prefix(self):
        call, _ = _run(
            "cloudinary.delete_by_prefix",
            {"prefix": "campaigns/2024/", "resource_type": "raw"},
        )
        assert call.args[0] == "DELETE"
        assert call.args[1].endswith("/resources/raw/upload")
        assert call.kwargs["params"]["prefix"] == "campaigns/2024/"

    def test_delete_derived_resources(self):
        call, _ = _run(
            "cloudinary.delete_derived_resources",
            {"derived_resource_ids": ["d1", "d2"]},
        )
        assert call.args[1].endswith("/derived_resources")
        assert call.kwargs["params"]["derived_resource_ids[]"] == ["d1", "d2"]

    def test_delete_backed_up_versions(self):
        call, _ = _run(
            "cloudinary.delete_backed_up_versions",
            {"asset_id": "a1", "version_ids": ["v1"]},
        )
        assert call.args[0] == "DELETE"
        assert call.args[1].endswith("/resources/backup/a1")
        assert call.kwargs["params"]["version_ids[]"] == ["v1"]


class TestFolderOps:
    def test_search_folders(self):
        call, _ = _run(
            "cloudinary.search_folders",
            {"expression": "name:sample", "sort_by": [{"created_at": "desc"}]},
            {"folders": [], "total_count": 0},
        )
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/folders/search")
        body = call.kwargs["json"]
        assert body["expression"] == "name:sample"
        assert body["sort_by"] == [{"created_at": "desc"}]
        assert body["max_results"] == 50

    def test_rename_folder(self):
        call, _ = _run(
            "cloudinary.rename_folder",
            {"path": "old/path", "to_folder": "new/path"},
        )
        assert call.args[0] == "PUT"
        assert call.args[1].endswith("/folders/old/path")
        assert call.kwargs["json"] == {"to_folder": "new/path"}

    def test_delete_folder(self):
        call, _ = _run("cloudinary.delete_folder", {"path": "old", "skip_backup": True})
        assert call.args[0] == "DELETE"
        assert call.args[1].endswith("/folders/old")
        assert call.kwargs["params"]["skip_backup"] == "true"

    def test_delete_folder_rejects_traversal(self):
        _bad_request("cloudinary.delete_folder", {"path": "a/../b"})


class TestMetadataFields:
    def test_list(self):
        call, result = _run(
            "cloudinary.list_metadata_fields",
            {},
            {"metadata_fields": [{"external_id": "sku"}]},
        )
        assert call.args[1].endswith("/metadata_fields")
        assert result["metadata_fields"][0]["external_id"] == "sku"

    def test_get(self):
        call, _ = _run("cloudinary.get_metadata_field", {"external_id": "sku"})
        assert call.args[1].endswith("/metadata_fields/sku")

    def test_create(self):
        call, _ = _run(
            "cloudinary.create_metadata_field",
            {
                "type": "enum",
                "label": "Color",
                "external_id": "color",
                "mandatory": True,
                "datasource_values": [{"value": "Red", "external_id": "red"}],
            },
        )
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/metadata_fields")
        assert call.kwargs["json"] == {
            "type": "enum",
            "label": "Color",
            "external_id": "color",
            "mandatory": True,
            "datasource": {"values": [{"value": "Red", "external_id": "red"}]},
        }

    def test_create_rejects_bad_type(self):
        _bad_request("cloudinary.create_metadata_field", {"type": "blob", "label": "x"})

    def test_update(self):
        call, _ = _run(
            "cloudinary.update_metadata_field",
            {"external_id": "color", "label": "Colour"},
        )
        assert call.args[0] == "PUT"
        assert call.args[1].endswith("/metadata_fields/color")
        assert call.kwargs["json"] == {"label": "Colour"}

    def test_delete(self):
        call, _ = _run("cloudinary.delete_metadata_field", {"external_id": "color"})
        assert call.args[0] == "DELETE"
        assert call.args[1].endswith("/metadata_fields/color")

    def test_update_datasource(self):
        call, _ = _run(
            "cloudinary.update_metadata_datasource",
            {"external_id": "color", "values": [{"value": "Blue"}]},
        )
        assert call.args[0] == "PUT"
        assert call.args[1].endswith("/metadata_fields/color/datasource")
        assert call.kwargs["json"] == {"values": [{"value": "Blue"}]}

    def test_update_datasource_rejects_entry_without_value(self):
        _bad_request(
            "cloudinary.update_metadata_datasource",
            {"external_id": "color", "values": [{"external_id": "x"}]},
        )

    def test_delete_datasource_entries(self):
        call, _ = _run(
            "cloudinary.delete_metadata_datasource_entries",
            {"external_id": "color", "entry_external_ids": ["red"]},
        )
        assert call.args[0] == "DELETE"
        assert call.args[1].endswith("/metadata_fields/color/datasource")
        assert call.kwargs["json"] == {"external_ids": ["red"]}

    def test_restore_datasource_entries(self):
        call, _ = _run(
            "cloudinary.restore_metadata_datasource_entries",
            {"external_id": "color", "entry_external_ids": ["red"]},
        )
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/metadata_fields/color/datasource_restore")
        assert call.kwargs["json"] == {"external_ids": ["red"]}

    def test_reorder_datasource(self):
        call, _ = _run(
            "cloudinary.reorder_metadata_datasource",
            {"external_id": "color", "direction": "desc"},
        )
        assert call.args[1].endswith("/metadata_fields/color/datasource/order")
        assert call.kwargs["json"] == {"order_by": "value", "direction": "desc"}

    def test_search_datasource(self):
        call, _ = _run("cloudinary.search_metadata_datasource", {"term": "re"})
        assert call.args[1].endswith("/metadata_fields/datasource/search")
        assert call.kwargs["json"] == {"term": "re", "max_results": 100}


class TestMetadataRules:
    def test_list(self):
        call, _ = _run("cloudinary.list_metadata_rules", {})
        assert call.args[0] == "GET"
        assert call.args[1].endswith("/metadata_rules")

    def test_create(self):
        call, _ = _run(
            "cloudinary.create_metadata_rule",
            {
                "metadata_field_id": "size",
                "condition": {"metadata_field_id": "category", "equals": "shoes"},
                "result": {"enable": True},
                "name": "shoe sizes",
            },
        )
        assert call.args[0] == "POST"
        body = call.kwargs["json"]
        assert body["metadata_field_id"] == "size"
        assert body["condition"]["equals"] == "shoes"
        assert body["name"] == "shoe sizes"

    def test_update(self):
        call, _ = _run(
            "cloudinary.update_metadata_rule",
            {"external_id": "r1", "state": "inactive"},
        )
        assert call.args[0] == "PUT"
        assert call.args[1].endswith("/metadata_rules/r1")
        assert call.kwargs["json"] == {"state": "inactive"}

    def test_delete(self):
        call, _ = _run("cloudinary.delete_metadata_rule", {"external_id": "r1"})
        assert call.args[0] == "DELETE"
        assert call.args[1].endswith("/metadata_rules/r1")


class TestUploadPresets:
    def test_list(self):
        call, _ = _run(
            "cloudinary.list_upload_presets", {"max_results": 20}, {"presets": []}
        )
        assert call.args[1].endswith("/upload_presets")
        assert call.kwargs["params"]["max_results"] == 20

    def test_get(self):
        call, _ = _run("cloudinary.get_upload_preset", {"name": "avatars"})
        assert call.args[1].endswith("/upload_presets/avatars")

    def test_create(self):
        call, _ = _run(
            "cloudinary.create_upload_preset",
            {
                "name": "avatars",
                "unsigned": True,
                "folder": "avatars",
                "tags": ["user", "avatar"],
                "allowed_formats": ["jpg", "png"],
                "eager": ["w_100,c_fill", "w_400"],
            },
        )
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/upload_presets")
        body = call.kwargs["json"]
        assert body["name"] == "avatars"
        assert body["unsigned"] is True
        assert body["tags"] == "user,avatar"
        assert body["allowed_formats"] == "jpg,png"
        assert body["eager"] == "w_100,c_fill|w_400"

    def test_update(self):
        call, _ = _run(
            "cloudinary.update_upload_preset", {"name": "avatars", "overwrite": False}
        )
        assert call.args[0] == "PUT"
        assert call.args[1].endswith("/upload_presets/avatars")
        assert call.kwargs["json"] == {"overwrite": False}

    def test_delete(self):
        call, _ = _run("cloudinary.delete_upload_preset", {"name": "a b"})
        assert call.args[0] == "DELETE"
        assert call.args[1].endswith("/upload_presets/a%20b")


class TestUploadMappings:
    def test_list(self):
        call, _ = _run("cloudinary.list_upload_mappings", {}, {"mappings": []})
        assert call.args[1].endswith("/upload_mappings")

    def test_get(self):
        call, _ = _run("cloudinary.get_upload_mapping", {"folder": "remote"})
        assert call.args[1].endswith("/upload_mappings")
        assert call.kwargs["params"] == {"folder": "remote"}

    def test_create(self):
        call, _ = _run(
            "cloudinary.create_upload_mapping",
            {"folder": "remote", "template": "https://example.com/img/"},
        )
        assert call.args[0] == "POST"
        assert call.kwargs["json"] == {
            "folder": "remote",
            "template": "https://example.com/img/",
        }

    def test_create_rejects_non_https(self):
        _bad_request(
            "cloudinary.create_upload_mapping",
            {"folder": "remote", "template": "file:///etc/"},
        )

    def test_update(self):
        call, _ = _run(
            "cloudinary.update_upload_mapping",
            {"folder": "remote", "template": "https://cdn.example.com/"},
        )
        assert call.args[0] == "PUT"
        assert call.args[1].endswith("/upload_mappings")

    def test_delete(self):
        call, _ = _run("cloudinary.delete_upload_mapping", {"folder": "remote"})
        assert call.args[0] == "DELETE"
        assert call.kwargs["params"] == {"folder": "remote"}


class TestTransformations:
    def test_list(self):
        call, _ = _run(
            "cloudinary.list_transformations",
            {"named": True},
            {"transformations": []},
        )
        assert call.args[1].endswith("/transformations")
        assert call.kwargs["params"]["named"] == "true"
        assert call.kwargs["params"]["max_results"] == 100

    def test_get_sends_transformation_as_query(self):
        call, _ = _run(
            "cloudinary.get_transformation",
            {"transformation": "c_fill,w_100/e_sepia", "max_results": 5},
        )
        assert call.args[0] == "GET"
        assert call.args[1].endswith("/demo/transformations")
        assert call.kwargs["params"]["transformation"] == "c_fill,w_100/e_sepia"
        assert call.kwargs["params"]["max_results"] == 5

    def test_get_does_not_put_value_in_path(self):
        call, _ = _run("cloudinary.get_transformation", {"transformation": "../usage"})
        assert call.args[1].endswith("/demo/transformations")
        assert call.kwargs["params"]["transformation"] == "../usage"

    def test_get_requires_transformation(self):
        _bad_request("cloudinary.get_transformation", {})

    def test_create(self):
        call, _ = _run(
            "cloudinary.create_transformation",
            {
                "name": "thumb",
                "definition": "c_fill,w_150",
                "allowed_for_strict": False,
            },
        )
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/transformations/thumb")
        assert call.kwargs["json"] == {
            "transformation": "c_fill,w_150",
            "allowed_for_strict": False,
        }

    def test_update(self):
        call, _ = _run(
            "cloudinary.update_transformation",
            {"transformation": "t_thumb", "definition": "c_fill,w_200"},
        )
        assert call.args[0] == "PUT"
        assert call.args[1].endswith("/demo/transformations")
        assert call.kwargs["json"] == {
            "transformation": "t_thumb",
            "unsafe_update": "c_fill,w_200",
        }

    def test_update_requires_change(self):
        _bad_request("cloudinary.update_transformation", {"transformation": "t"})

    def test_delete(self):
        call, _ = _run(
            "cloudinary.delete_transformation", {"transformation": "w_1/e_sepia"}
        )
        assert call.args[0] == "DELETE"
        assert call.args[1].endswith("/demo/transformations")
        assert call.kwargs["params"] == {"transformation": "w_1/e_sepia"}


class TestStreamingProfiles:
    def test_list(self):
        call, _ = _run("cloudinary.list_streaming_profiles", {}, {"data": []})
        assert call.args[1].endswith("/streaming_profiles")

    def test_get(self):
        call, _ = _run("cloudinary.get_streaming_profile", {"name": "hd"})
        assert call.args[1].endswith("/streaming_profiles/hd")

    def test_create(self):
        call, _ = _run(
            "cloudinary.create_streaming_profile",
            {
                "name": "custom",
                "display_name": "Custom",
                "representations": ["c_limit,w_1280,h_720,br_3500k"],
            },
        )
        assert call.args[0] == "POST"
        body = call.kwargs["json"]
        assert body["name"] == "custom"
        assert body["display_name"] == "Custom"
        assert json.loads(body["representations"]) == [
            {"transformation": "c_limit,w_1280,h_720,br_3500k"}
        ]

    def test_update(self):
        call, _ = _run(
            "cloudinary.update_streaming_profile",
            {"name": "hd", "representations": ["w_640"]},
        )
        assert call.args[0] == "PUT"
        assert call.args[1].endswith("/streaming_profiles/hd")

    def test_delete(self):
        call, _ = _run("cloudinary.delete_streaming_profile", {"name": "custom"})
        assert call.args[0] == "DELETE"
        assert call.args[1].endswith("/streaming_profiles/custom")


class TestTriggers:
    def test_list(self):
        call, _ = _run("cloudinary.list_triggers", {"event_type": "upload"})
        assert call.args[1].endswith("/triggers")
        assert call.kwargs["params"] == {"event_type": "upload"}

    def test_create(self):
        call, _ = _run(
            "cloudinary.create_trigger",
            {
                "uri": "https://hooks.example.com/c",
                "event_type": "upload",
                "filter": {"resource_type": "image"},
            },
        )
        assert call.args[0] == "POST"
        assert call.kwargs["json"] == {
            "uri": "https://hooks.example.com/c",
            "event_type": "upload",
            "filter": {"resource_type": "image"},
        }

    def test_create_rejects_http(self):
        _bad_request(
            "cloudinary.create_trigger",
            {"uri": "http://hooks.example.com", "event_type": "upload"},
        )

    def test_update(self):
        call, _ = _run(
            "cloudinary.update_trigger",
            {"trigger_id": "t1", "new_uri": "https://new.example.com"},
        )
        assert call.args[0] == "PUT"
        assert call.args[1].endswith("/triggers/t1")
        assert call.kwargs["json"] == {"new_uri": "https://new.example.com"}

    def test_delete(self):
        call, _ = _run("cloudinary.delete_trigger", {"trigger_id": "t1"})
        assert call.args[0] == "DELETE"
        assert call.args[1].endswith("/triggers/t1")

    def test_test_trigger(self):
        call, _ = _run(
            "cloudinary.test_trigger",
            {"trigger_id": "t1", "sample_data": {"public_id": "sample"}},
        )
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/triggers/t1/test")
        assert call.kwargs["json"] == {"sample_data": {"public_id": "sample"}}

    def test_test_trigger_requires_sample_data(self):
        _bad_request("cloudinary.test_trigger", {"trigger_id": "t1"})
        _bad_request("cloudinary.test_trigger", {"trigger_id": "t1", "sample_data": {}})


class TestUploadApiOps:
    def test_destroy_asset(self):
        call, result = _run(
            "cloudinary.destroy_asset",
            {"public_id": "cat", "invalidate": True},
            {"result": "ok"},
        )
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/image/destroy")
        form = _signed(call)
        assert form["public_id"] == "cat"
        assert form["type"] == "upload"
        assert form["invalidate"] == "true"
        assert result["result"] == "ok"

    def test_explicit(self):
        call, result = _run(
            "cloudinary.explicit",
            {
                "public_id": "cat",
                "eager": ["w_400,c_scale", "w_100"],
                "eager_async": True,
                "tags": ["x"],
                "metadata": {"sku": "1"},
            },
            {"public_id": "cat", "api_secret": LEAK},
        )
        assert call.args[1].endswith("/image/explicit")
        form = _signed(call)
        assert form["eager"] == "w_400,c_scale|w_100"
        assert form["eager_async"] == "true"
        assert form["tags"] == "x"
        assert form["metadata"] == "sku=1"
        assert "api_secret" not in result

    def test_explicit_renders_metadata_like_update_metadata(self):
        call, _ = _run(
            "cloudinary.explicit",
            {
                "public_id": "cat",
                "metadata": {"colors": ["red", "blue"], "note": "a|b"},
            },
        )
        form = _signed(call)
        assert form["metadata"] == 'colors=["red", "blue"]|note=a\\|b'
        _assert_form_signature(form)

    def test_explode(self):
        call, _ = _run(
            "cloudinary.explode",
            {"public_id": "doc", "transformation": "pg_all,w_800", "format": "png"},
        )
        assert call.args[1].endswith("/image/explode")
        form = _signed(call)
        assert form["transformation"] == "pg_all,w_800"
        assert form["format"] == "png"

    def test_explode_requires_pg_all(self):
        _bad_request(
            "cloudinary.explode", {"public_id": "doc", "transformation": "w_800"}
        )

    def test_create_multi(self):
        call, _ = _run(
            "cloudinary.create_multi",
            {"tag": "frames", "format": "mp4", "async": True},
        )
        assert call.args[1].endswith("/image/multi")
        form = _signed(call)
        assert form["tag"] == "frames"
        assert form["format"] == "mp4"
        assert form["async"] == "true"
        assert "urls" not in form

    def test_create_multi_sends_each_url_as_array_field(self):
        urls = [
            "https://res.cloudinary.com/d/image/upload/w_100,h_100/a.jpg",
            "https://x/b.jpg",
        ]
        call, _ = _run("cloudinary.create_multi", {"urls": urls})
        assert call.args[1].endswith("/image/multi")
        form = _signed(call)
        assert form["urls[]"] == urls
        assert "urls" not in form
        assert "tag" not in form
        _assert_form_signature(form)

    def test_create_multi_requires_one_source(self):
        _bad_request("cloudinary.create_multi", {})

    def test_create_text_image(self):
        call, _ = _run(
            "cloudinary.create_text_image",
            {"text": "Hello", "font_family": "Arial", "font_size": 24},
        )
        assert call.args[1].endswith("/image/text")
        form = _signed(call)
        assert form["text"] == "Hello"
        assert form["font_size"] == "24"

    def test_update_metadata(self):
        call, _ = _run(
            "cloudinary.update_metadata",
            {"public_ids": ["a", "b"], "metadata": {"sku": "1|2"}},
        )
        assert call.args[1].endswith("/image/metadata")
        form = _signed(call)
        assert form["public_ids[]"] == ["a", "b"]
        assert "public_ids" not in form
        assert form["metadata"] == "sku=1\\|2"
        _assert_form_signature(form)


def _run_v2(product: str, capability: str, params: dict, body=None):
    session = fake_session([FakeResponse(200, json_body=body or {"ok": True})])
    result = _adapter(session).execute(capability, params, CREDS)
    call = session.request.call_args
    assert call.args[1].startswith(f"{API_V2_BASE}/{product}/demo/")
    _admin(call)
    return call, result


def _url_query(capability: str, params: dict) -> tuple:
    session = fake_session([])
    result = _adapter(session).execute(capability, params, CREDS)
    session.request.assert_not_called()
    parsed = urlparse(result["url"])
    query = parse_qs(parsed.query)
    assert query["api_key"] == [CREDS["api_key"]]
    signed = {
        k[:-2] if k.endswith("[]") else k: ",".join(v)
        for k, v in query.items()
        if k not in ("api_key", "signature")
    }
    to_sign = "&".join(f"{k}={signed[k]}" for k in sorted(signed))
    expected = hashlib.sha1((to_sign + CREDS["api_secret"]).encode()).hexdigest()
    assert query["signature"] == [expected]
    return parsed, query


class TestAssetDetails:
    def test_get_asset_detail_flags(self):
        call, _ = _run(
            "cloudinary.get_asset",
            {
                "public_id": "cat",
                "type": "private",
                "include_versions": True,
                "include_media_metadata": True,
                "max_derived": 500,
                "derived_next_cursor": "d1",
            },
        )
        assert call.args[1].endswith("/resources/image/private/cat")
        q = call.kwargs["params"]
        assert q["versions"] == "true"
        assert q["media_metadata"] == "true"
        assert q["max_results"] == 100
        assert q["derived_next_cursor"] == "d1"

    def test_get_asset_rejects_unknown_type(self):
        _bad_request("cloudinary.get_asset", {"public_id": "cat", "type": "fetch"})


class TestLastAccessReports:
    def test_create(self):
        call, result = _run(
            "cloudinary.create_last_access_report",
            {
                "from_date": "2026-01-01",
                "to_date": "2026-06-30",
                "resource_type": "video",
                "type": "upload",
                "exclude_folders": ["archive", "tmp"],
                "sort_by": "created_at",
                "direction": "desc",
            },
            {"message": "Request accepted", "id": "r1"},
        )
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/demo/resources_last_access_reports")
        _admin(call)
        assert call.kwargs["json"] == {
            "from_date": "2026-01-01",
            "to_date": "2026-06-30",
            "resource_type": "video",
            "type": "upload",
            "exclude_folders": ["archive", "tmp"],
            "sort_by": "created_at",
            "direction": "desc",
        }
        assert result["id"] == "r1"

    def test_create_with_one_date(self):
        call, _ = _run(
            "cloudinary.create_last_access_report", {"to_date": "2026-01-01"}
        )
        assert call.kwargs["json"] == {"to_date": "2026-01-01"}

    @pytest.mark.parametrize(
        "params",
        [
            {},
            {"from_date": "01/02/2026"},
            {"to_date": "2026-01-01", "resource_type": "auto"},
            {"to_date": "2026-01-01", "sort_by": "bytes"},
            {"to_date": "2026-01-01", "exclude_folders": [f"f{i}" for i in range(51)]},
        ],
    )
    def test_create_validation(self, params):
        _bad_request("cloudinary.create_last_access_report", params)

    def test_list(self):
        call, result = _run(
            "cloudinary.list_last_access_reports",
            {"next_cursor": "c1"},
            {"reports": [{"id": "r1", "status": "done"}]},
        )
        assert call.args[0] == "GET"
        assert call.args[1].endswith("/demo/resources_last_access_reports")
        assert call.kwargs["params"] == {"max_results": 10, "next_cursor": "c1"}
        assert result["reports"][0]["id"] == "r1"

    def test_get(self):
        call, result = _run(
            "cloudinary.get_last_access_report",
            {"report_id": "r1"},
            {"id": "r1", "status": "done"},
        )
        assert call.args[0] == "GET"
        assert call.args[1].endswith("/demo/resources_last_access_reports/r1")
        assert result["status"] == "done"

    def test_list_resources(self):
        call, result = _run(
            "cloudinary.list_last_access_report_resources",
            {"report_id": "r1", "max_results": 900},
            {"resources": [{"public_id": "a", "last_access": "2026-01-02"}]},
        )
        assert call.args[1].endswith("/demo/resources/last_access_report/r1")
        assert call.kwargs["params"]["max_results"] == 500
        assert result["resources"][0]["last_access"] == "2026-01-02"

    def test_report_id_rejects_dot_segment(self):
        _bad_request("cloudinary.get_last_access_report", {"report_id": ".."})
        _bad_request(
            "cloudinary.list_last_access_report_resources", {"report_id": ".."}
        )


class TestDeleteAll:
    def test_delete_all_resources(self):
        call, result = _run(
            "cloudinary.delete_all_resources",
            {
                "resource_type": "video",
                "keep_original": True,
                "transformations": ["w_100", "w_200"],
                "next_cursor": "c",
            },
            {"deleted": {"a": "deleted"}, "partial": True, "next_cursor": "c2"},
        )
        assert call.args[0] == "DELETE"
        assert call.args[1].endswith("/resources/video/upload")
        assert call.kwargs["params"] == {
            "all": "true",
            "keep_original": "true",
            "transformations": "w_100|w_200",
            "next_cursor": "c",
        }
        assert result["next_cursor"] == "c2"
        _admin(call)


class TestUploadApiByAssetId:
    def test_destroy_by_asset_id(self):
        call, result = _run(
            "cloudinary.destroy_asset_by_asset_id",
            {"asset_id": "abc123", "resource_type": "video"},
            {"result": "ok"},
        )
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/video/destroy")
        form = _signed(call)
        assert form["asset_id"] == "abc123"
        assert "public_id" not in form
        assert result["result"] == "ok"

    def test_create_slideshow_json(self):
        manifest = {"w": 848, "h": 480, "slides": [{"media": "i:cat"}]}
        call, _ = _run(
            "cloudinary.create_slideshow",
            {"manifest_json": manifest, "public_id": "show", "tags": ["a", "b"]},
        )
        assert call.args[1].endswith("/video/create_slideshow")
        form = _signed(call)
        assert json.loads(form["manifest_json"]) == manifest
        assert form["public_id"] == "show"
        assert form["tags"] == "a,b"
        assert "manifest_transformation" not in form

    def test_create_slideshow_needs_one_manifest(self):
        _bad_request("cloudinary.create_slideshow", {})
        _bad_request(
            "cloudinary.create_slideshow",
            {"manifest_transformation": "fn_render", "manifest_json": {"w": 1}},
        )


class TestSignedDownloadUrls:
    def test_private_download_url(self):
        parsed, q = _url_query(
            "cloudinary.private_download_url",
            {"public_id": "docs/a", "format": "pdf", "attachment": True},
        )
        assert f"{parsed.scheme}://{parsed.netloc}{parsed.path}" == (
            f"{API_BASE}/demo/image/download"
        )
        assert q["public_id"] == ["docs/a"]
        assert q["type"] == ["private"]
        assert q["attachment"] == ["true"]

    def test_download_by_asset_id_url(self):
        parsed, q = _url_query(
            "cloudinary.download_by_asset_id_url",
            {"asset_id": "abc", "transformation": "w_100", "expires_at": 1900000000},
        )
        assert parsed.path == "/v1_1/demo/asset/download"
        assert q["asset_id"] == ["abc"]
        assert q["transformation"] == ["w_100"]
        assert q["expires_at"] == ["1900000000"]
        assert "attachment" not in q

    def test_download_backup_url(self):
        parsed, q = _url_query(
            "cloudinary.download_backup_url", {"asset_id": "abc", "version_id": "v1"}
        )
        assert parsed.path == "/v1_1/demo/download_backup"
        assert q["version_id"] == ["v1"]

    def test_download_archive_url(self):
        parsed, q = _url_query(
            "cloudinary.download_archive_url",
            {"public_ids": ["a", "b"], "flatten_folders": True},
        )
        assert parsed.path == "/v1_1/demo/image/generate_archive"
        assert q["public_ids[]"] == ["a", "b"]
        assert q["mode"] == ["download"]
        assert q["target_format"] == ["zip"]
        assert q["flatten_folders"] == ["true"]

    def test_download_archive_url_needs_source(self):
        _bad_request("cloudinary.download_archive_url", {})


class TestPeople:
    def test_list_people(self):
        call, result = _run(
            "cloudinary.list_people",
            {"name_prefix": "jo", "name_status": "named"},
            {"people": [{"id": "p1"}], "total_count": 1},
        )
        assert call.args[0] == "GET"
        assert call.args[1].endswith("/demo/people")
        assert call.kwargs["params"] == {"name_prefix": "jo", "name_status": "named"}
        assert result["people"][0]["id"] == "p1"

    def test_list_people_rejects_status(self):
        _bad_request("cloudinary.list_people", {"name_status": "maybe"})

    def test_get_person(self):
        call, _ = _run("cloudinary.get_person", {"person_id": "p/1"})
        assert call.args[1].endswith("/people/p%2F1")

    def test_list_person_assets(self):
        call, _ = _run(
            "cloudinary.list_person_assets",
            {"person_id": "p1", "expression": "folder:events"},
        )
        assert call.args[1].endswith("/people/p1/assets")
        assert call.kwargs["params"] == {"expression": "folder:events"}

    def test_update_person(self):
        call, _ = _run(
            "cloudinary.update_person",
            {"person_id": "p1", "name": "Jo", "status": "hidden"},
        )
        assert call.args[0] == "PUT"
        assert call.args[1].endswith("/people/p1")
        assert call.kwargs["json"] == {"name": "Jo", "status": "hidden"}

    def test_update_person_requires_change(self):
        _bad_request("cloudinary.update_person", {"person_id": "p1"})


class TestFolderRoles:
    def test_list(self):
        call, result = _run(
            "cloudinary.list_folder_roles",
            {"folder_external_id": "f1"},
            {"shared_with": []},
        )
        assert call.args[0] == "GET"
        assert call.args[1].endswith("/folder_operations/invite/f1")
        assert result == {"shared_with": []}

    def test_update(self):
        call, _ = _run(
            "cloudinary.update_folder_roles",
            {
                "folder_external_id": "f1",
                "principal_type": "group",
                "principal_id": "g1",
                "operation": "add",
                "roles": ["cld::role::folder::editor"],
            },
        )
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/folder_operations/invite/f1")
        assert call.kwargs["json"] == {
            "principal": {"id": "g1", "type": "group"},
            "operation": "add",
            "roles": ["cld::role::folder::editor"],
        }

    def test_update_rejects_operation(self):
        _bad_request(
            "cloudinary.update_folder_roles",
            {
                "folder_external_id": "f1",
                "principal_type": "user",
                "principal_id": "u1",
                "operation": "replace",
                "roles": ["r"],
            },
        )


class TestAnalyze:
    def test_analyze_asset_id(self):
        call, result = _run_v2(
            "analysis",
            "cloudinary.analyze_asset",
            {
                "analysis_type": "ai_vision_general",
                "asset_id": "abc",
                "prompts": ["Is there a dog?"],
            },
            {"data": {"analysis": {}}, "request_id": "r"},
        )
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API_V2_BASE}/analysis/demo/analyze/ai_vision_general"
        assert call.kwargs["json"] == {
            "source": {"asset_id": "abc"},
            "prompts": ["Is there a dog?"],
        }
        assert result["request_id"] == "r"

    def test_analyze_tagging_uri(self):
        call, _ = _run_v2(
            "analysis",
            "cloudinary.analyze_asset",
            {
                "analysis_type": "ai_vision_tagging",
                "uri": "https://example.com/a.jpg",
                "tag_definitions": [{"name": "cat", "description": "has a cat"}],
                "async": True,
            },
        )
        assert call.kwargs["json"] == {
            "source": {"uri": "https://example.com/a.jpg"},
            "tag_definitions": [{"name": "cat", "description": "has a cat"}],
            "async": True,
        }

    def test_analyze_validation(self):
        _bad_request("cloudinary.analyze_asset", {"analysis_type": "coco"})
        _bad_request(
            "cloudinary.analyze_asset",
            {"analysis_type": "coco", "uri": "http://example.com/a.jpg"},
        )
        _bad_request(
            "cloudinary.analyze_asset",
            {"analysis_type": "coco", "asset_id": "a", "prompts": ["x"]},
        )
        _bad_request(
            "cloudinary.analyze_asset",
            {"analysis_type": "ai_vision_tagging", "asset_id": "a"},
        )
        _bad_request(
            "cloudinary.analyze_asset", {"analysis_type": "nope", "asset_id": "a"}
        )

    def test_get_analysis_task(self):
        call, _ = _run_v2("analysis", "cloudinary.get_analysis_task", {"task_id": "t1"})
        assert call.args[0] == "GET"
        assert call.args[1] == f"{API_V2_BASE}/analysis/demo/tasks/t1"


class TestImageGeneration:
    def test_generate_image(self):
        call, result = _run_v2(
            "generate",
            "cloudinary.generate_image",
            {
                "prompt": "a red fox",
                "model_family": "flux",
                "model_tier": "premium",
                "aspect_ratio": "16:9",
                "resolution": "1K",
                "public_id": "gen/fox",
                "seed": 7,
            },
            {"data": {"assets": [{"storage": {"public_id": "gen/fox"}}]}},
        )
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API_V2_BASE}/generate/demo/text_to_image"
        assert call.kwargs["json"] == {
            "prompt": "a red fox",
            "model": {"family": "flux", "tier": "premium"},
            "image_size": {"aspect_ratio": "16:9", "resolution": "1K"},
            "target": {"public_id": "gen/fox"},
            "seed": 7,
        }
        assert result["data"]["assets"][0]["storage"]["public_id"] == "gen/fox"

    def test_generate_image_auto_model(self):
        call, _ = _run_v2(
            "generate",
            "cloudinary.generate_image",
            {
                "prompt": "x",
                "auto_model": True,
                "model_preference": "economy",
                "width": 512,
                "height": 512,
                "target_type": "temporary",
            },
        )
        body = call.kwargs["json"]
        assert body["model"] == {"mode": "auto", "preference": "economy"}
        assert body["image_size"] == {"width": 512, "height": 512}
        assert body["target"] == {"target_type": "temporary"}

    def test_generate_image_validation(self):
        _bad_request("cloudinary.generate_image", {})
        _bad_request(
            "cloudinary.generate_image",
            {"prompt": "x", "model_id": "flux-2-pro", "auto_model": True},
        )
        _bad_request(
            "cloudinary.generate_image",
            {"prompt": "x", "aspect_ratio": "1:1", "width": 10, "height": 10},
        )
        _bad_request("cloudinary.generate_image", {"prompt": "x", "width": 10})
        _bad_request(
            "cloudinary.generate_image", {"prompt": "x", "model_tier": "premium"}
        )

    def test_generate_from_references(self):
        call, _ = _run_v2(
            "generate",
            "cloudinary.generate_image_from_references",
            {
                "prompt": "put [1] on [2]",
                "reference_images": [
                    {"asset_id": "a1"},
                    {"url": "https://example.com/b.png"},
                ],
            },
        )
        assert call.args[1] == f"{API_V2_BASE}/generate/demo/image_to_image"
        assert call.kwargs["json"]["reference_images"] == [
            {"source_type": "managed_asset", "asset_id": "a1"},
            {"source_type": "url", "url": "https://example.com/b.png"},
        ]

    def test_generate_from_references_validation(self):
        _bad_request(
            "cloudinary.generate_image_from_references",
            {"prompt": "x", "reference_images": [{"url": "http://x.com/a.png"}]},
        )
        _bad_request(
            "cloudinary.generate_image_from_references",
            {
                "prompt": "x",
                "reference_images": [{"url": "https://x", "asset_id": "a"}],
            },
        )
        _bad_request(
            "cloudinary.generate_image_from_references",
            {"prompt": "x", "reference_images": [{"asset_id": "a"}] * 5},
        )

    def test_get_generation_task(self):
        call, _ = _run_v2(
            "generate", "cloudinary.get_generation_task", {"task_id": "t9"}
        )
        assert call.args[0] == "GET"
        assert call.args[1] == f"{API_V2_BASE}/generate/demo/tasks/t9"


class TestLiveStreams:
    def test_list_scrubs_output_keys(self):
        call, result = _run_v2(
            "video",
            "cloudinary.list_live_streams",
            {},
            {
                "request_id": "r",
                "data": [
                    {
                        "id": "ls1",
                        "input": {"uri": "rtmp://in", "stream_key": "ingest"},
                        "outputs": [
                            {"id": "o1", "type": "simulcast", "stream_key": LEAK}
                        ],
                    }
                ],
            },
        )
        assert call.args[0] == "GET"
        assert call.args[1] == f"{API_V2_BASE}/video/demo/live_streams"
        stream = result["data"][0]
        assert stream["input"]["stream_key"] == "ingest"
        assert "stream_key" not in stream["outputs"][0]
        assert stream["outputs"][0]["id"] == "o1"

    def test_get(self):
        call, _ = _run_v2(
            "video", "cloudinary.get_live_stream", {"live_stream_id": "ls1"}
        )
        assert call.args[1].endswith("/live_streams/ls1")

    def test_create(self):
        call, _ = _run_v2(
            "video",
            "cloudinary.create_live_stream",
            {"name": "Launch", "idle_timeout_sec": 60},
        )
        assert call.args[0] == "POST"
        assert call.kwargs["json"] == {
            "name": "Launch",
            "idle_timeout_sec": 60,
            "input": {"type": "rtmp"},
        }

    def test_update(self):
        call, _ = _run_v2(
            "video",
            "cloudinary.update_live_stream",
            {"live_stream_id": "ls1", "max_runtime_sec": 3600},
        )
        assert call.args[0] == "PATCH"
        assert call.args[1].endswith("/live_streams/ls1")
        assert call.kwargs["json"] == {"max_runtime_sec": 3600}

    def test_update_requires_change(self):
        _bad_request("cloudinary.update_live_stream", {"live_stream_id": "ls1"})

    def test_delete(self):
        call, _ = _run_v2(
            "video", "cloudinary.delete_live_stream", {"live_stream_id": "ls1"}
        )
        assert call.args[0] == "DELETE"
        assert call.args[1].endswith("/live_streams/ls1")

    def test_activate_and_idle(self):
        call, _ = _run_v2(
            "video", "cloudinary.activate_live_stream", {"live_stream_id": "ls1"}
        )
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/live_streams/ls1/activate")
        call, _ = _run_v2(
            "video", "cloudinary.idle_live_stream", {"live_stream_id": "ls1"}
        )
        assert call.args[1].endswith("/live_streams/ls1/idle")

    def test_rejects_dot_segment(self):
        _bad_request("cloudinary.get_live_stream", {"live_stream_id": ".."})


class TestLiveStreamOutputs:
    def test_list(self):
        call, result = _run_v2(
            "video",
            "cloudinary.list_live_stream_outputs",
            {"live_stream_id": "ls1"},
            {"data": [{"id": "o1", "stream_key": LEAK}]},
        )
        assert call.args[1].endswith("/live_streams/ls1/outputs")
        assert result["data"] == [{"id": "o1"}]

    def test_get(self):
        call, result = _run_v2(
            "video",
            "cloudinary.get_live_stream_output",
            {"live_stream_id": "ls1", "output_id": "o1"},
            {"data": {"id": "o1", "stream_key": LEAK}},
        )
        assert call.args[1].endswith("/live_streams/ls1/outputs/o1")
        assert result["data"] == {"id": "o1"}

    def test_create_simulcast(self):
        call, result = _run_v2(
            "video",
            "cloudinary.create_live_stream_output",
            {
                "live_stream_id": "ls1",
                "type": "simulcast",
                "uri": "rtmps://a.rtmp.youtube.com/live2",
                "stream_key": "yt-key",
                "vendor": "youtube",
            },
            {"data": {"id": "o2", "stream_key": "yt-key"}},
        )
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/live_streams/ls1/outputs")
        assert call.kwargs["json"] == {
            "type": "simulcast",
            "uri": "rtmps://a.rtmp.youtube.com/live2",
            "stream_key": "yt-key",
            "vendor": "youtube",
        }
        assert "stream_key" not in result["data"]

    def test_create_validation(self):
        _bad_request(
            "cloudinary.create_live_stream_output",
            {"live_stream_id": "ls1", "type": "simulcast"},
        )
        _bad_request(
            "cloudinary.create_live_stream_output",
            {"live_stream_id": "ls1", "type": "simulcast", "uri": "https://x"},
        )
        _bad_request(
            "cloudinary.create_live_stream_output",
            {"live_stream_id": "ls1", "type": "dash"},
        )

    def test_update(self):
        call, _ = _run_v2(
            "video",
            "cloudinary.update_live_stream_output",
            {"live_stream_id": "ls1", "output_id": "o1", "name": "Main"},
        )
        assert call.args[0] == "PATCH"
        assert call.args[1].endswith("/live_streams/ls1/outputs/o1")
        assert call.kwargs["json"] == {"name": "Main"}

    def test_delete(self):
        call, _ = _run_v2(
            "video",
            "cloudinary.delete_live_stream_output",
            {"live_stream_id": "ls1", "output_id": "o1"},
        )
        assert call.args[0] == "DELETE"
        assert call.args[1].endswith("/live_streams/ls1/outputs/o1")


def test_capabilities_module_loads():
    """Smoke-check: capability declarations are well-formed and JSON-able."""
    from capabilities import CAPABILITIES

    ids = [c["capability_id"] for c in CAPABILITIES]
    assert len(ids) == len(set(ids))
    assert all(i.startswith("cloudinary.") for i in ids)
    expected_destructive = {
        "cloudinary.delete_asset",
        "cloudinary.delete_by_tag",
        "cloudinary.update_asset",
        "cloudinary.update_asset_by_asset_id",
        "cloudinary.restore_assets",
        "cloudinary.restore_assets_by_asset_id",
        "cloudinary.add_related_assets",
        "cloudinary.delete_related_assets",
        "cloudinary.add_related_assets_by_asset_id",
        "cloudinary.delete_related_assets_by_asset_id",
        "cloudinary.delete_assets_by_asset_id",
        "cloudinary.delete_by_prefix",
        "cloudinary.delete_derived_resources",
        "cloudinary.delete_backed_up_versions",
        "cloudinary.rename_folder",
        "cloudinary.delete_folder",
        "cloudinary.create_metadata_field",
        "cloudinary.update_metadata_field",
        "cloudinary.delete_metadata_field",
        "cloudinary.update_metadata_datasource",
        "cloudinary.delete_metadata_datasource_entries",
        "cloudinary.restore_metadata_datasource_entries",
        "cloudinary.reorder_metadata_datasource",
        "cloudinary.create_metadata_rule",
        "cloudinary.update_metadata_rule",
        "cloudinary.delete_metadata_rule",
        "cloudinary.create_upload_preset",
        "cloudinary.update_upload_preset",
        "cloudinary.delete_upload_preset",
        "cloudinary.create_upload_mapping",
        "cloudinary.update_upload_mapping",
        "cloudinary.delete_upload_mapping",
        "cloudinary.create_transformation",
        "cloudinary.update_transformation",
        "cloudinary.delete_transformation",
        "cloudinary.create_streaming_profile",
        "cloudinary.update_streaming_profile",
        "cloudinary.delete_streaming_profile",
        "cloudinary.create_trigger",
        "cloudinary.update_trigger",
        "cloudinary.delete_trigger",
        "cloudinary.destroy_asset",
        "cloudinary.explicit",
        "cloudinary.explode",
        "cloudinary.create_multi",
        "cloudinary.create_text_image",
        "cloudinary.update_metadata",
        "cloudinary.delete_all_resources",
        "cloudinary.create_last_access_report",
        "cloudinary.destroy_asset_by_asset_id",
        "cloudinary.create_slideshow",
        "cloudinary.update_person",
        "cloudinary.update_folder_roles",
        "cloudinary.analyze_asset",
        "cloudinary.generate_image",
        "cloudinary.generate_image_from_references",
        "cloudinary.create_live_stream",
        "cloudinary.update_live_stream",
        "cloudinary.delete_live_stream",
        "cloudinary.activate_live_stream",
        "cloudinary.idle_live_stream",
        "cloudinary.create_live_stream_output",
        "cloudinary.update_live_stream_output",
        "cloudinary.delete_live_stream_output",
    }
    for c in CAPABILITIES:
        cid = c["capability_id"]
        if cid in expected_destructive:
            assert c.get("destructive") is True
            assert "parameter_schema" in c
        else:
            assert c.get("destructive") is not True
    # JSON-serializable.
    json.dumps(CAPABILITIES)


def test_every_capability_has_a_handler_and_valid_enum_refs():
    from capabilities import CAPABILITIES
    from clawband_connector.servicer import _validate_enum_from_references

    _validate_enum_from_references(CAPABILITIES)
    adapter = _adapter(fake_session([]))
    for cap in CAPABILITIES:
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(cap["capability_id"], {}, {})
        assert "unknown capability" not in str(exc.value)


class TestVerify:
    def test_verify_runs_ping_once(self):
        session = fake_session([FakeResponse(200, json_body={"status": "ok"})])
        result = _adapter(session).verify(CREDS)
        assert result["verified"] is True
        assert result["verified_capability_id"] == "cloudinary.ping"
        assert session.request.call_count == 1
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1] == f"{API_BASE}/demo/ping"

    def test_verify_401_does_not_fall_back(self):
        session = fake_session(
            [FakeResponse(401, json_body={"error": {"message": "bad key"}})]
        )
        result = _adapter(session).verify(CREDS)
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_probe_is_a_safe_capability(self):
        from capabilities import CAPABILITIES

        cap = next(c for c in CAPABILITIES if c["capability_id"] == "cloudinary.ping")
        assert not cap.get("destructive")
