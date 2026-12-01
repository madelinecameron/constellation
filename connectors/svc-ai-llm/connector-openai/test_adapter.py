"""Tests for the OpenAI adapter."""

import base64

import pytest
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
    UPSTREAM_ERROR,
)
from constellation_connector.testing import FakeResponse, fake_session

from adapter import API_URL, OpenAIAdapter


CREDS = {"api_key": "sk-test-token"}
CREDS_WITH_ORG = {
    "api_key": "sk-test-token",
    "organization": "org-123",
    "project": "proj-456",
}


def _adapter_with(session) -> OpenAIAdapter:
    adapter = OpenAIAdapter()
    bound = session
    adapter._http_factory = lambda session=None: HTTPClient(
        base_url=API_URL, session=bound, max_retries=0, backoff_base=0, backoff_max=0
    )
    return adapter


class TestHTTPErrorMapping:
    def test_401_raises_invalid_token(self):
        session = fake_session(
            [FakeResponse(401, json_body={"error": {"message": "bad key"}})]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("openai.list_models", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    def test_403_raises_invalid_token(self):
        session = fake_session(
            [FakeResponse(403, json_body={"error": {"message": "denied"}})]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("openai.list_models", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    def test_404_raises_not_found(self):
        session = fake_session(
            [FakeResponse(404, json_body={"error": {"message": "missing"}})]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("openai.list_models", {}, CREDS)
        assert exc.value.code == NOT_FOUND

    def test_429_raises_rate_limited(self):
        session = fake_session(
            [FakeResponse(429, json_body={"error": {"message": "slow down"}})]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("openai.list_models", {}, CREDS)
        assert exc.value.code == RATE_LIMITED
        assert exc.value.retryable is True

    def test_500_raises_upstream(self):
        session = fake_session([FakeResponse(500, json_body={})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("openai.list_models", {}, CREDS)
        assert exc.value.code == UPSTREAM_ERROR
        assert exc.value.retryable is True

    def test_400_raises_bad_request(self):
        session = fake_session(
            [FakeResponse(400, json_body={"error": {"message": "invalid model"}})]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("openai.list_models", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_missing_api_key_raises_invalid_token(self):
        adapter = OpenAIAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("openai.list_models", {}, {})
        assert exc.value.code == INVALID_TOKEN

    def test_unknown_capability_raises_bad_request(self):
        adapter = OpenAIAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("openai.nonexistent", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestListModels:
    def test_returns_models(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": [
                            {"id": "gpt-4o", "object": "model"},
                            {"id": "gpt-4o-mini", "object": "model"},
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("openai.list_models", {}, CREDS)
        assert len(result["models"]) == 2
        assert result["models"][0]["id"] == "gpt-4o"

    def test_passes_org_and_project_headers(self):
        session = fake_session([FakeResponse(200, json_body={"data": []})])
        adapter = _adapter_with(session)
        adapter.execute("openai.list_models", {}, CREDS_WITH_ORG)
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Authorization"] == "Bearer sk-test-token"
        assert headers["OpenAI-Organization"] == "org-123"
        assert headers["OpenAI-Project"] == "proj-456"


class TestChatCompletion:
    def test_creates_completion(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "chatcmpl-1",
                        "choices": [
                            {"message": {"role": "assistant", "content": "hi"}}
                        ],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "openai.chat_completion",
            {
                "model": "gpt-4o-mini",
                "messages": [{"role": "user", "content": "say hi"}],
                "max_tokens": 50,
                "temperature": 0.7,
            },
            CREDS,
        )
        assert result["id"] == "chatcmpl-1"
        body = session.request.call_args.kwargs["json"]
        assert body["model"] == "gpt-4o-mini"
        assert body["max_tokens"] == 50
        assert body["temperature"] == 0.7
        assert body["stream"] is False

    def test_forwards_tools_and_response_format(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "x", "choices": []})]
        )
        adapter = _adapter_with(session)
        tools = [{"type": "function", "function": {"name": "lookup"}}]
        adapter.execute(
            "openai.chat_completion",
            {
                "model": "gpt-4o",
                "messages": [{"role": "user", "content": "x"}],
                "tools": tools,
                "tool_choice": "auto",
                "response_format": {"type": "json_object"},
                "prompt_cache_retention": "24h",
            },
            CREDS,
        )
        body = session.request.call_args.kwargs["json"]
        assert body["tools"] == tools
        assert body["tool_choice"] == "auto"
        assert body["response_format"] == {"type": "json_object"}
        assert body["prompt_cache_retention"] == "24h"

    def test_missing_required_params(self):
        adapter = OpenAIAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("openai.chat_completion", {"model": "gpt-4o"}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestCreateEmbedding:
    def test_creates_embedding(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": [{"embedding": [0.1, 0.2, 0.3], "index": 0}],
                        "model": "text-embedding-3-small",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "openai.create_embedding",
            {"model": "text-embedding-3-small", "input": "hello"},
            CREDS,
        )
        assert len(result["data"][0]["embedding"]) == 3

    def test_missing_input(self):
        adapter = OpenAIAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "openai.create_embedding", {"model": "text-embedding-3-small"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


class TestCreateImage:
    def test_creates_image(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "created": 0,
                        "data": [{"url": "https://example.com/a.png"}],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "openai.create_image",
            {"model": "dall-e-3", "prompt": "a polecat", "size": "1024x1024"},
            CREDS,
        )
        assert result["data"][0]["url"].endswith(".png")

    def test_missing_prompt(self):
        adapter = OpenAIAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("openai.create_image", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestCreateSpeech:
    def test_returns_base64_audio(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    content=b"\x00\x01\x02\x03",
                    headers={"Content-Type": "audio/mpeg"},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "openai.create_speech",
            {"model": "tts-1", "input": "hello", "voice": "alloy"},
            CREDS,
        )
        assert base64.b64decode(result["audio_base64"]) == b"\x00\x01\x02\x03"
        assert result["content_type"] == "audio/mpeg"

    def test_missing_voice(self):
        adapter = OpenAIAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "openai.create_speech", {"model": "tts-1", "input": "hello"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


class TestCreateTranscription:
    def test_transcribes_json(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"text": "transcribed"},
                    headers={"Content-Type": "application/json"},
                )
            ]
        )
        adapter = _adapter_with(session)
        audio_b64 = base64.b64encode(b"fakeaudio").decode("ascii")
        result = adapter.execute(
            "openai.create_transcription",
            {"model": "whisper-1", "file_base64": audio_b64, "filename": "a.mp3"},
            CREDS,
        )
        assert result["text"] == "transcribed"
        files = session.request.call_args.kwargs["files"]
        assert files["file"][0] == "a.mp3"
        assert files["file"][1] == b"fakeaudio"

    def test_transcribes_plain_text(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    text="just text",
                    headers={"Content-Type": "text/plain"},
                )
            ]
        )
        adapter = _adapter_with(session)
        audio_b64 = base64.b64encode(b"fake").decode("ascii")
        result = adapter.execute(
            "openai.create_transcription",
            {
                "model": "whisper-1",
                "file_base64": audio_b64,
                "response_format": "text",
            },
            CREDS,
        )
        assert result == {"text": "just text"}

    def test_bad_base64(self):
        adapter = OpenAIAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "openai.create_transcription",
                {"model": "whisper-1", "file_base64": "!!!not-base64!!!"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestModeration:
    def test_classifies_input(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "modr-1",
                        "model": "omni-moderation-latest",
                        "results": [{"flagged": False}],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("openai.moderation", {"input": "hello world"}, CREDS)
        assert result["results"][0]["flagged"] is False

    def test_missing_input(self):
        adapter = OpenAIAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("openai.moderation", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestListFiles:
    def test_lists_files(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": [{"id": "file-1", "purpose": "fine-tune"}],
                        "has_more": False,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("openai.list_files", {"purpose": "fine-tune"}, CREDS)
        assert result["files"][0]["id"] == "file-1"
        assert result["has_more"] is False
        assert session.request.call_args.kwargs["params"] == {"purpose": "fine-tune"}

    def test_forwards_pagination(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"data": [], "has_more": True},
                )
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "openai.list_files",
            {"limit": 25, "after": "file-cursor", "order": "desc"},
            CREDS,
        )
        params = session.request.call_args.kwargs["params"]
        assert params["limit"] == 25
        assert params["after"] == "file-cursor"
        assert params["order"] == "desc"


class TestUploadFile:
    def test_uploads_file(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "file-99",
                        "purpose": "assistants",
                        "filename": "x.jsonl",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        b64 = base64.b64encode(b'{"a":1}').decode("ascii")
        result = adapter.execute(
            "openai.upload_file",
            {"purpose": "assistants", "filename": "x.jsonl", "file_base64": b64},
            CREDS,
        )
        assert result["id"] == "file-99"
        files = session.request.call_args.kwargs["files"]
        assert files["file"][0] == "x.jsonl"
        assert files["file"][1] == b'{"a":1}'
        assert session.request.call_args.kwargs["data"]["purpose"] == "assistants"

    def test_missing_purpose(self):
        adapter = OpenAIAdapter()
        b64 = base64.b64encode(b"x").decode("ascii")
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "openai.upload_file",
                {"filename": "a", "file_base64": b64},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestGetFile:
    def test_returns_file_metadata(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "file-abc",
                        "purpose": "batch",
                        "filename": "in.jsonl",
                        "bytes": 42,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("openai.get_file", {"file_id": "file-abc"}, CREDS)
        assert result["id"] == "file-abc"
        method, url = session.request.call_args.args[:2]
        assert method == "GET"
        assert url.endswith("/files/file-abc")

    def test_missing_file_id(self):
        adapter = OpenAIAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("openai.get_file", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestDeleteFile:
    def test_deletes_with_confirm(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "file-abc", "deleted": True})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "openai.delete_file",
            {"file_id": "file-abc"},
            CREDS,
        )
        assert result["deleted"] is True
        assert session.request.call_args.args[0] == "DELETE"

    def test_missing_file_id(self):
        adapter = OpenAIAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("openai.delete_file", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestBatches:
    def test_creates_batch(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "batch_1",
                        "status": "validating",
                        "input_file_id": "file-1",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "openai.create_batch",
            {
                "input_file_id": "file-1",
                "endpoint": "/v1/chat/completions",
                "metadata": {"job": "nightly"},
            },
            CREDS,
        )
        assert result["id"] == "batch_1"
        body = session.request.call_args.kwargs["json"]
        assert body["input_file_id"] == "file-1"
        assert body["endpoint"] == "/v1/chat/completions"
        assert body["completion_window"] == "24h"
        assert body["metadata"] == {"job": "nightly"}

    def test_create_batch_missing_input_file_id(self):
        adapter = OpenAIAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "openai.create_batch",
                {"endpoint": "/v1/chat/completions"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_get_batch(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "batch_1",
                        "status": "completed",
                        "output_file_id": "file-out",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("openai.get_batch", {"batch_id": "batch_1"}, CREDS)
        assert result["status"] == "completed"

    def test_get_batch_missing_id(self):
        adapter = OpenAIAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("openai.get_batch", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_list_batches(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": [{"id": "batch_1"}, {"id": "batch_2"}],
                        "has_more": False,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("openai.list_batches", {"limit": 2}, CREDS)
        assert len(result["batches"]) == 2
        assert result["has_more"] is False
        params = session.request.call_args.kwargs["params"]
        assert params["limit"] == 2

    def test_cancel_batch_with_confirm(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "batch_1", "status": "cancelling"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "openai.cancel_batch",
            {"batch_id": "batch_1"},
            CREDS,
        )
        assert result["status"] == "cancelling"


def _call(session, index=-1):
    call = session.request.call_args_list[index]
    return call.args[0], call.args[1], call.kwargs


class TestCapabilityCatalog:
    def test_enums_match_upstream(self):
        from capabilities import CAPABILITIES

        props = {
            c["capability_id"]: c["parameter_schema"]["properties"]
            for c in CAPABILITIES
        }
        for cid in (
            "openai.create_response",
            "openai.compact_response",
            "openai.chat_completion",
        ):
            assert props[cid]["prompt_cache_retention"]["enum"] == ["in_memory", "24h"]
        assert "ultrafast" in props["openai.create_response"]["service_tier"]["enum"]
        assert "scale" in props["openai.chat_completion"]["service_tier"]["enum"]
        assert "max" in props["openai.chat_completion"]["reasoning_effort"]["enum"]
        assert "xhigh" in props["openai.edit_image"]["quality"]["enum"]

    def test_every_capability_has_a_handler_and_scope_option(self):
        from capabilities import CAPABILITIES

        ids = {c["capability_id"] for c in CAPABILITIES}
        assert len(ids) == len(CAPABILITIES)
        listed: dict = {}
        for cap in CAPABILITIES:
            for opt in cap.get("scope_options", []):
                for cid in opt["capabilities"]:
                    listed.setdefault(cid, set()).add(opt["scope"])
        for cap in CAPABILITIES:
            cid = cap["capability_id"]
            assert cap["required_scopes"][0] in listed.get(cid, set()), cid
        adapter = _adapter_with(fake_session([]))
        for cid in ids:
            try:
                adapter.execute(cid, {}, CREDS)
            except ExecutionError as exc:
                assert "unknown capability" not in exc.message, cid
            except AssertionError:
                pass

    def test_stored_content_needs_opt_in_scope(self):
        from capabilities import CAPABILITIES

        by_id = {c["capability_id"]: c for c in CAPABILITIES}
        options = {
            opt["scope"]: opt
            for cap in CAPABILITIES
            for opt in cap.get("scope_options", [])
        }
        assert options["openai:content"]["default"] is False
        assert options["openai:stored_completions"]["default"] is False
        for cid in (
            "openai.download_file_content",
            "openai.get_conversation",
            "openai.get_agent_session",
            "openai.get_vault_credential",
            "openai.check_content_provenance",
        ):
            assert by_id[cid]["required_scopes"] == ["openai:content"], cid
            assert cid not in options["openai:read"]["capabilities"], cid
        for cid in ("openai.update_chat_completion", "openai.delete_chat_completion"):
            assert by_id[cid]["required_scopes"] == ["openai:stored_completions"]
            assert cid not in options["openai:chat"]["capabilities"], cid

    def test_descriptions_follow_ui_copy_rules(self):
        from capabilities import CAPABILITIES

        for cap in CAPABILITIES:
            for name, prop in cap["parameter_schema"].get("properties", {}).items():
                desc = prop.get("description", "")
                assert len(desc) <= 100, (cap["capability_id"], name)
                assert "—" not in desc and "–" not in desc
            desc = cap["description"]
            assert len(desc) <= 160, cap["capability_id"]
            assert "—" not in desc and "–" not in desc, cap["capability_id"]


class TestPathSegments:
    @pytest.mark.parametrize("bad", ["../files", "a/b", "x?y=1", "#frag", ".."])
    def test_rejects_unsafe_ids(self, bad):
        adapter = OpenAIAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("openai.get_response", {"response_id": bad}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize(
        "capability,key",
        [
            ("openai.get_file", "file_id"),
            ("openai.delete_file", "file_id"),
            ("openai.get_batch", "batch_id"),
            ("openai.cancel_batch", "batch_id"),
        ],
    )
    @pytest.mark.parametrize("bad", ["../vaults/vault_1", "a/b", ".."])
    def test_file_and_batch_ids_are_validated(self, capability, key, bad):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, {key: bad}, CREDS)
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0


class TestResponses:
    def test_create_response(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "resp_1",
                        "output_text": "hi",
                        "tools": [
                            {
                                "type": "mcp",
                                "server_url": "https://mcp.example.com",
                                "authorization": "secret-token",
                                "headers": {"X-Key": "k"},
                            }
                        ],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "openai.create_response",
            {
                "model": "gpt-4.1",
                "input": "say hi",
                "max_output_tokens": 64,
                "stream": True,
                "previous_response_id": "resp_0",
            },
            CREDS,
        )
        method, url, kw = _call(session)
        assert method == "POST"
        assert url == f"{API_URL}/responses"
        assert kw["json"]["model"] == "gpt-4.1"
        assert kw["json"]["max_output_tokens"] == 64
        assert kw["json"]["previous_response_id"] == "resp_0"
        assert kw["json"]["stream"] is False
        assert result["id"] == "resp_1"
        assert "authorization" not in result["tools"][0]
        assert "headers" not in result["tools"][0]
        assert result["tools"][0]["server_url"] == "https://mcp.example.com"

    def test_create_response_requires_model_or_prompt(self):
        adapter = OpenAIAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("openai.create_response", {"input": "x"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_get_response_with_include(self):
        session = fake_session([FakeResponse(200, json_body={"id": "resp_1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "openai.get_response",
            {"response_id": "resp_1", "include": ["reasoning.encrypted_content"]},
            CREDS,
        )
        method, url, kw = _call(session)
        assert method == "GET"
        assert url.endswith("/responses/resp_1")
        assert kw["params"] == {"include[]": ["reasoning.encrypted_content"]}
        assert result["id"] == "resp_1"

    def test_delete_response(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "resp_1", "deleted": True})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "openai.delete_response", {"response_id": "resp_1"}, CREDS
        )
        method, url, _ = _call(session)
        assert method == "DELETE"
        assert url.endswith("/responses/resp_1")
        assert result["deleted"] is True

    def test_cancel_response(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "resp_1", "status": "cancelled"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "openai.cancel_response", {"response_id": "resp_1"}, CREDS
        )
        method, url, _ = _call(session)
        assert method == "POST"
        assert url.endswith("/responses/resp_1/cancel")
        assert result["status"] == "cancelled"

    def test_list_input_items(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": [{"id": "msg_1"}], "has_more": True})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "openai.list_response_input_items",
            {"response_id": "resp_1", "limit": 5, "order": "asc"},
            CREDS,
        )
        method, url, kw = _call(session)
        assert url.endswith("/responses/resp_1/input_items")
        assert kw["params"] == {"limit": 5, "order": "asc"}
        assert result == {"items": [{"id": "msg_1"}], "has_more": True}

    def test_count_input_tokens(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"object": "response.input_tokens", "input_tokens": 7},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "openai.count_input_tokens",
            {"model": "gpt-4.1", "input": "hello"},
            CREDS,
        )
        method, url, kw = _call(session)
        assert method == "POST"
        assert url.endswith("/responses/input_tokens")
        assert kw["json"] == {"model": "gpt-4.1", "input": "hello"}
        assert result["input_tokens"] == 7

    def test_count_input_tokens_requires_input(self):
        adapter = OpenAIAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("openai.count_input_tokens", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_compact_response(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"id": "cmp_1", "object": "response.compaction"}
                )
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "openai.compact_response",
            {
                "model": "gpt-4.1",
                "previous_response_id": "resp_1",
                "prompt_cache_retention": "in_memory",
            },
            CREDS,
        )
        method, url, kw = _call(session)
        assert url.endswith("/responses/compact")
        assert kw["json"] == {
            "model": "gpt-4.1",
            "previous_response_id": "resp_1",
            "prompt_cache_retention": "in_memory",
        }

    def test_compact_requires_model(self):
        adapter = OpenAIAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("openai.compact_response", {"input": "x"}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestConversations:
    def test_create_conversation(self):
        session = fake_session([FakeResponse(200, json_body={"id": "conv_1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "openai.create_conversation",
            {"metadata": {"topic": "demo"}, "items": [{"type": "message"}]},
            CREDS,
        )
        method, url, kw = _call(session)
        assert method == "POST"
        assert url == f"{API_URL}/conversations"
        assert kw["json"] == {
            "metadata": {"topic": "demo"},
            "items": [{"type": "message"}],
        }
        assert result["id"] == "conv_1"

    def test_get_conversation(self):
        session = fake_session([FakeResponse(200, json_body={"id": "conv_1"})])
        adapter = _adapter_with(session)
        adapter.execute("openai.get_conversation", {"conversation_id": "conv_1"}, CREDS)
        method, url, _ = _call(session)
        assert method == "GET"
        assert url.endswith("/conversations/conv_1")

    def test_update_conversation(self):
        session = fake_session([FakeResponse(200, json_body={"id": "conv_1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "openai.update_conversation",
            {"conversation_id": "conv_1", "metadata": {"a": "b"}},
            CREDS,
        )
        method, url, kw = _call(session)
        assert method == "POST"
        assert url.endswith("/conversations/conv_1")
        assert kw["json"] == {"metadata": {"a": "b"}}

    def test_update_conversation_requires_metadata(self):
        adapter = OpenAIAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "openai.update_conversation", {"conversation_id": "conv_1"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_conversation(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "conv_1", "deleted": True})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "openai.delete_conversation", {"conversation_id": "conv_1"}, CREDS
        )
        method, url, _ = _call(session)
        assert method == "DELETE"
        assert url.endswith("/conversations/conv_1")
        assert result["deleted"] is True

    def test_create_items(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"data": [{"id": "msg_1"}], "has_more": False}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "openai.create_conversation_items",
            {"conversation_id": "conv_1", "items": [{"type": "message"}]},
            CREDS,
        )
        method, url, kw = _call(session)
        assert method == "POST"
        assert url.endswith("/conversations/conv_1/items")
        assert kw["json"] == {"items": [{"type": "message"}]}
        assert result["items"][0]["id"] == "msg_1"

    def test_list_items(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": [{"id": "msg_1"}], "has_more": True})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "openai.list_conversation_items",
            {"conversation_id": "conv_1", "limit": 10, "after": "msg_0"},
            CREDS,
        )
        method, url, kw = _call(session)
        assert method == "GET"
        assert url.endswith("/conversations/conv_1/items")
        assert kw["params"] == {"limit": 10, "after": "msg_0"}
        assert result["has_more"] is True

    def test_get_item(self):
        session = fake_session([FakeResponse(200, json_body={"id": "msg_1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "openai.get_conversation_item",
            {"conversation_id": "conv_1", "item_id": "msg_1"},
            CREDS,
        )
        method, url, _ = _call(session)
        assert method == "GET"
        assert url.endswith("/conversations/conv_1/items/msg_1")

    def test_delete_item(self):
        session = fake_session([FakeResponse(200, json_body={"id": "conv_1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "openai.delete_conversation_item",
            {"conversation_id": "conv_1", "item_id": "msg_1"},
            CREDS,
        )
        method, url, _ = _call(session)
        assert method == "DELETE"
        assert url.endswith("/conversations/conv_1/items/msg_1")


class TestStoredChatCompletions:
    def test_list_with_metadata_filter(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"data": [{"id": "chatcmpl-1"}], "has_more": False}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "openai.list_chat_completions",
            {"model": "gpt-4o", "metadata": {"job": "x"}, "limit": 3},
            CREDS,
        )
        method, url, kw = _call(session)
        assert method == "GET"
        assert url == f"{API_URL}/chat/completions"
        assert kw["params"] == {"model": "gpt-4o", "limit": 3, "metadata[job]": "x"}
        assert result["chat_completions"][0]["id"] == "chatcmpl-1"

    def test_get(self):
        session = fake_session([FakeResponse(200, json_body={"id": "chatcmpl-1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "openai.get_chat_completion", {"completion_id": "chatcmpl-1"}, CREDS
        )
        method, url, _ = _call(session)
        assert method == "GET"
        assert url.endswith("/chat/completions/chatcmpl-1")

    def test_update_metadata(self):
        session = fake_session([FakeResponse(200, json_body={"id": "chatcmpl-1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "openai.update_chat_completion",
            {"completion_id": "chatcmpl-1", "metadata": {"k": "v"}},
            CREDS,
        )
        method, url, kw = _call(session)
        assert method == "POST"
        assert url.endswith("/chat/completions/chatcmpl-1")
        assert kw["json"] == {"metadata": {"k": "v"}}

    def test_delete(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "chatcmpl-1", "deleted": True})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "openai.delete_chat_completion", {"completion_id": "chatcmpl-1"}, CREDS
        )
        assert _call(session)[0] == "DELETE"
        assert result["deleted"] is True

    def test_list_messages(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": [{"id": "m1"}], "has_more": True})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "openai.list_chat_completion_messages",
            {"completion_id": "chatcmpl-1", "limit": 20},
            CREDS,
        )
        method, url, kw = _call(session)
        assert url.endswith("/chat/completions/chatcmpl-1/messages")
        assert kw["params"] == {"limit": 20}
        assert result == {"messages": [{"id": "m1"}], "has_more": True}


class TestLegacyCompletion:
    def test_create(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "cmpl-1", "choices": [{"text": "!"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "openai.create_completion",
            {"model": "gpt-3.5-turbo-instruct", "prompt": "Hi", "max_tokens": 5},
            CREDS,
        )
        method, url, kw = _call(session)
        assert method == "POST"
        assert url == f"{API_URL}/completions"
        assert kw["json"] == {
            "model": "gpt-3.5-turbo-instruct",
            "prompt": "Hi",
            "max_tokens": 5,
            "stream": False,
        }
        assert result["choices"][0]["text"] == "!"

    def test_requires_prompt(self):
        adapter = OpenAIAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("openai.create_completion", {"model": "m"}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestModels:
    def test_get_model(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "gpt-4o", "owned_by": "openai"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("openai.get_model", {"model": "gpt-4o"}, CREDS)
        method, url, _ = _call(session)
        assert method == "GET"
        assert url.endswith("/models/gpt-4o")
        assert result["owned_by"] == "openai"

    def test_delete_fine_tuned_model(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "ft:gpt-4o:acme:x:1", "deleted": True})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "openai.delete_model", {"model": "ft:gpt-4o:acme:x:1"}, CREDS
        )
        method, url, _ = _call(session)
        assert method == "DELETE"
        assert url.endswith("/models/ft:gpt-4o:acme:x:1")
        assert result["deleted"] is True


class TestChatCompletionOptionalParams:
    def test_forwards_reasoning_and_storage_params(self):
        session = fake_session([FakeResponse(200, json_body={"id": "x"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "openai.chat_completion",
            {
                "model": "o4-mini",
                "messages": [{"role": "user", "content": "x"}],
                "max_completion_tokens": 200,
                "reasoning_effort": "low",
                "store": True,
                "metadata": {"run": "1"},
                "seed": 7,
            },
            CREDS,
        )
        body = session.request.call_args.kwargs["json"]
        assert body["max_completion_tokens"] == 200
        assert body["reasoning_effort"] == "low"
        assert body["store"] is True
        assert body["metadata"] == {"run": "1"}
        assert body["seed"] == 7
        assert body["stream"] is False


class TestFileContentAndUploads:
    def test_download_file_content(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    content=b'{"a":1}\n',
                    headers={"Content-Type": "application/octet-stream"},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "openai.download_file_content", {"file_id": "file-out"}, CREDS
        )
        method, url, _ = _call(session)
        assert method == "GET"
        assert url.endswith("/files/file-out/content")
        assert base64.b64decode(result["content_base64"]) == b'{"a":1}\n'
        assert result["content_type"] == "application/octet-stream"

    def test_create_upload(self):
        session = fake_session([FakeResponse(200, json_body={"id": "upload_1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "openai.create_upload",
            {
                "filename": "train.jsonl",
                "purpose": "fine-tune",
                "bytes": "2048",
                "mime_type": "text/jsonl",
            },
            CREDS,
        )
        method, url, kw = _call(session)
        assert method == "POST"
        assert url == f"{API_URL}/uploads"
        assert kw["json"]["bytes"] == 2048
        assert kw["json"]["purpose"] == "fine-tune"

    def test_create_upload_requires_fields(self):
        adapter = OpenAIAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("openai.create_upload", {"filename": "a"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_add_part(self):
        session = fake_session([FakeResponse(200, json_body={"id": "part_1"})])
        adapter = _adapter_with(session)
        data = base64.b64encode(b"chunk").decode("ascii")
        result = adapter.execute(
            "openai.add_upload_part",
            {"upload_id": "upload_1", "data_base64": data},
            CREDS,
        )
        method, url, kw = _call(session)
        assert url.endswith("/uploads/upload_1/parts")
        assert kw["files"]["data"][1] == b"chunk"
        assert "Content-Type" not in kw["headers"]
        assert result["id"] == "part_1"

    def test_add_part_rejects_bad_base64(self):
        adapter = OpenAIAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "openai.add_upload_part",
                {"upload_id": "upload_1", "data_base64": "@@@"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_complete_upload(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "upload_1", "status": "completed"})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "openai.complete_upload",
            {"upload_id": "upload_1", "part_ids": ["part_1", "part_2"]},
            CREDS,
        )
        method, url, kw = _call(session)
        assert url.endswith("/uploads/upload_1/complete")
        assert kw["json"] == {"part_ids": ["part_1", "part_2"]}

    def test_cancel_upload(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "upload_1", "status": "cancelled"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "openai.cancel_upload", {"upload_id": "upload_1"}, CREDS
        )
        method, url, _ = _call(session)
        assert method == "POST"
        assert url.endswith("/uploads/upload_1/cancel")
        assert result["status"] == "cancelled"


class TestEditImage:
    def test_edit_image(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": [{"b64_json": "aGk="}]})]
        )
        adapter = _adapter_with(session)
        images = [{"file_id": "file-img"}]
        result = adapter.execute(
            "openai.edit_image",
            {"model": "gpt-image-1", "prompt": "add a hat", "images": images, "n": 1},
            CREDS,
        )
        method, url, kw = _call(session)
        assert method == "POST"
        assert url == f"{API_URL}/images/edits"
        assert kw["json"] == {
            "model": "gpt-image-1",
            "prompt": "add a hat",
            "images": images,
            "n": 1,
        }
        assert result["data"][0]["b64_json"] == "aGk="

    def test_edit_image_requires_images(self):
        adapter = OpenAIAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("openai.edit_image", {"prompt": "x"}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestUploadFileExpiry:
    def test_forwards_expires_after_as_form_fields(self):
        session = fake_session([FakeResponse(200, json_body={"id": "file-1"})])
        adapter = _adapter_with(session)
        b64 = base64.b64encode(b"x").decode("ascii")
        adapter.execute(
            "openai.upload_file",
            {
                "purpose": "batch",
                "filename": "a.jsonl",
                "file_base64": b64,
                "expires_after": {"anchor": "created_at", "seconds": 3600},
            },
            CREDS,
        )
        data = session.request.call_args.kwargs["data"]
        assert data["expires_after[anchor]"] == "created_at"
        assert data["expires_after[seconds]"] == "3600"


class TestVectorStores:
    def test_list(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": [{"id": "vs_1"}], "has_more": False})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "openai.list_vector_stores", {"limit": 10, "before": "vs_9"}, CREDS
        )
        method, url, kw = _call(session)
        assert method == "GET"
        assert url == f"{API_URL}/vector_stores"
        assert kw["params"] == {"limit": 10, "before": "vs_9"}
        assert result["vector_stores"][0]["id"] == "vs_1"

    def test_create(self):
        session = fake_session([FakeResponse(200, json_body={"id": "vs_1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "openai.create_vector_store",
            {"name": "docs", "file_ids": ["file-1"]},
            CREDS,
        )
        method, url, kw = _call(session)
        assert method == "POST"
        assert url == f"{API_URL}/vector_stores"
        assert kw["json"] == {"name": "docs", "file_ids": ["file-1"]}

    def test_get_update_delete(self):
        session = fake_session(
            {
                ("GET", "/vector_stores/vs_1"): FakeResponse(
                    200, json_body={"id": "vs_1"}
                ),
                ("POST", "/vector_stores/vs_1"): FakeResponse(
                    200, json_body={"id": "vs_1", "name": "new"}
                ),
                ("DELETE", "/vector_stores/vs_1"): FakeResponse(
                    200, json_body={"id": "vs_1", "deleted": True}
                ),
            }
        )
        adapter = _adapter_with(session)
        params = {"vector_store_id": "vs_1"}
        assert adapter.execute("openai.get_vector_store", params, CREDS)["id"] == "vs_1"
        updated = adapter.execute(
            "openai.update_vector_store", {**params, "name": "new"}, CREDS
        )
        assert updated["name"] == "new"
        assert _call(session)[2]["json"] == {"name": "new"}
        deleted = adapter.execute("openai.delete_vector_store", params, CREDS)
        assert deleted["deleted"] is True

    def test_update_requires_a_field(self):
        adapter = OpenAIAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "openai.update_vector_store", {"vector_store_id": "vs_1"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_search(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "object": "vector_store.search_results.page",
                        "data": [{"file_id": "file-1", "score": 0.9}],
                        "has_more": False,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "openai.search_vector_store",
            {"vector_store_id": "vs_1", "query": "refund policy", "max_num_results": 3},
            CREDS,
        )
        method, url, kw = _call(session)
        assert method == "POST"
        assert url.endswith("/vector_stores/vs_1/search")
        assert kw["json"] == {"query": "refund policy", "max_num_results": 3}
        assert result["results"][0]["score"] == 0.9

    def test_files_lifecycle(self):
        session = fake_session(
            {
                ("GET", "/vector_stores/vs_1/files"): FakeResponse(
                    200, json_body={"data": [{"id": "file-1"}], "has_more": False}
                ),
                ("POST", "/vector_stores/vs_1/files"): FakeResponse(
                    200, json_body={"id": "file-1", "status": "in_progress"}
                ),
                ("GET", "/vector_stores/vs_1/files/file-1"): FakeResponse(
                    200, json_body={"id": "file-1", "status": "completed"}
                ),
                ("POST", "/vector_stores/vs_1/files/file-1"): FakeResponse(
                    200, json_body={"id": "file-1", "attributes": {"lang": "en"}}
                ),
                ("DELETE", "/vector_stores/vs_1/files/file-1"): FakeResponse(
                    200, json_body={"id": "file-1", "deleted": True}
                ),
                ("GET", "/vector_stores/vs_1/files/file-1/content"): FakeResponse(
                    200,
                    json_body={
                        "data": [{"type": "text", "text": "hi"}],
                        "has_more": False,
                    },
                ),
            }
        )
        adapter = _adapter_with(session)
        base = {"vector_store_id": "vs_1"}
        listed = adapter.execute(
            "openai.list_vector_store_files", {**base, "filter": "completed"}, CREDS
        )
        assert listed["files"][0]["id"] == "file-1"
        assert _call(session)[2]["params"] == {"filter": "completed"}
        adapter.execute(
            "openai.create_vector_store_file", {**base, "file_id": "file-1"}, CREDS
        )
        assert _call(session)[2]["json"] == {"file_id": "file-1"}
        both = {**base, "file_id": "file-1"}
        got = adapter.execute("openai.get_vector_store_file", both, CREDS)
        assert got["status"] == "completed"
        adapter.execute(
            "openai.update_vector_store_file",
            {**both, "attributes": {"lang": "en"}},
            CREDS,
        )
        assert _call(session)[2]["json"] == {"attributes": {"lang": "en"}}
        content = adapter.execute("openai.get_vector_store_file_content", both, CREDS)
        assert content["content"][0]["text"] == "hi"
        deleted = adapter.execute("openai.delete_vector_store_file", both, CREDS)
        assert deleted["deleted"] is True
        assert _call(session)[0] == "DELETE"

    def test_file_batches(self):
        session = fake_session(
            {
                ("POST", "/vector_stores/vs_1/file_batches"): FakeResponse(
                    200, json_body={"id": "vsfb_1", "status": "in_progress"}
                ),
                ("GET", "/vector_stores/vs_1/file_batches/vsfb_1"): FakeResponse(
                    200, json_body={"id": "vsfb_1", "status": "completed"}
                ),
                (
                    "POST",
                    "/vector_stores/vs_1/file_batches/vsfb_1/cancel",
                ): FakeResponse(
                    200, json_body={"id": "vsfb_1", "status": "cancelling"}
                ),
                ("GET", "/vector_stores/vs_1/file_batches/vsfb_1/files"): FakeResponse(
                    200, json_body={"data": [{"id": "file-1"}], "has_more": False}
                ),
            }
        )
        adapter = _adapter_with(session)
        created = adapter.execute(
            "openai.create_vector_store_file_batch",
            {"vector_store_id": "vs_1", "file_ids": ["file-1", "file-2"]},
            CREDS,
        )
        assert created["id"] == "vsfb_1"
        assert _call(session)[2]["json"] == {"file_ids": ["file-1", "file-2"]}
        ids = {"vector_store_id": "vs_1", "batch_id": "vsfb_1"}
        got = adapter.execute("openai.get_vector_store_file_batch", ids, CREDS)
        assert got["status"] == "completed"
        cancelled = adapter.execute("openai.cancel_vector_store_file_batch", ids, CREDS)
        assert cancelled["status"] == "cancelling"
        files = adapter.execute(
            "openai.list_vector_store_file_batch_files", {**ids, "limit": 5}, CREDS
        )
        assert files["files"][0]["id"] == "file-1"
        assert _call(session)[2]["params"] == {"limit": 5}

    def test_file_batch_requires_files(self):
        adapter = OpenAIAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "openai.create_vector_store_file_batch",
                {"vector_store_id": "vs_1"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestFineTuning:
    def test_create_job(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "ftjob-1", "status": "queued"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "openai.create_fine_tuning_job",
            {
                "model": "gpt-4.1-mini",
                "training_file": "file-train",
                "suffix": "support",
                "method": {"type": "supervised"},
            },
            CREDS,
        )
        method, url, kw = _call(session)
        assert method == "POST"
        assert url == f"{API_URL}/fine_tuning/jobs"
        assert kw["json"] == {
            "model": "gpt-4.1-mini",
            "training_file": "file-train",
            "suffix": "support",
            "method": {"type": "supervised"},
        }
        assert result["status"] == "queued"

    def test_create_job_requires_training_file(self):
        adapter = OpenAIAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "openai.create_fine_tuning_job", {"model": "gpt-4.1-mini"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_list_jobs(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"data": [{"id": "ftjob-1"}], "has_more": True}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "openai.list_fine_tuning_jobs",
            {"limit": 2, "metadata": {"team": "ml"}},
            CREDS,
        )
        method, url, kw = _call(session)
        assert method == "GET"
        assert kw["params"] == {"limit": 2, "metadata[team]": "ml"}
        assert result == {"jobs": [{"id": "ftjob-1"}], "has_more": True}

    @pytest.mark.parametrize("action", ["cancel", "pause", "resume"])
    def test_job_actions(self, action):
        session = fake_session([FakeResponse(200, json_body={"id": "ftjob-1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            f"openai.{action}_fine_tuning_job", {"fine_tuning_job_id": "ftjob-1"}, CREDS
        )
        method, url, _ = _call(session)
        assert method == "POST"
        assert url.endswith(f"/fine_tuning/jobs/ftjob-1/{action}")

    def test_get_job_events_checkpoints(self):
        session = fake_session(
            {
                ("GET", "/fine_tuning/jobs/ftjob-1"): FakeResponse(
                    200, json_body={"id": "ftjob-1", "fine_tuned_model": "ft:x"}
                ),
                ("GET", "/fine_tuning/jobs/ftjob-1/events"): FakeResponse(
                    200, json_body={"data": [{"id": "ev1"}], "has_more": False}
                ),
                ("GET", "/fine_tuning/jobs/ftjob-1/checkpoints"): FakeResponse(
                    200, json_body={"data": [{"id": "ckpt1"}], "has_more": False}
                ),
            }
        )
        adapter = _adapter_with(session)
        ids = {"fine_tuning_job_id": "ftjob-1"}
        job = adapter.execute("openai.get_fine_tuning_job", ids, CREDS)
        assert job["fine_tuned_model"] == "ft:x"
        events = adapter.execute(
            "openai.list_fine_tuning_events", {**ids, "limit": 50}, CREDS
        )
        assert events["events"][0]["id"] == "ev1"
        assert _call(session)[2]["params"] == {"limit": 50}
        ckpts = adapter.execute("openai.list_fine_tuning_checkpoints", ids, CREDS)
        assert ckpts["checkpoints"][0]["id"] == "ckpt1"

    def test_run_and_validate_grader(self):
        grader = {"type": "string_check", "name": "g", "operation": "eq"}
        session = fake_session(
            {
                ("POST", "/fine_tuning/alpha/graders/run"): FakeResponse(
                    200, json_body={"reward": 1.0}
                ),
                ("POST", "/fine_tuning/alpha/graders/validate"): FakeResponse(
                    200, json_body={"grader": grader}
                ),
            }
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "openai.run_grader",
            {"grader": grader, "model_sample": "yes", "item": {"ref": "yes"}},
            CREDS,
        )
        assert result["reward"] == 1.0
        assert _call(session)[2]["json"] == {
            "grader": grader,
            "model_sample": "yes",
            "item": {"ref": "yes"},
        }
        validated = adapter.execute("openai.validate_grader", {"grader": grader}, CREDS)
        assert validated["grader"] == grader
        assert _call(session)[2]["json"] == {"grader": grader}


class TestEvals:
    def test_list_evals(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"data": [{"id": "eval_1"}], "has_more": False}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "openai.list_evals", {"order_by": "updated_at", "limit": 5}, CREDS
        )
        method, url, kw = _call(session)
        assert method == "GET"
        assert url == f"{API_URL}/evals"
        assert kw["params"] == {"limit": 5, "order_by": "updated_at"}
        assert result["evals"][0]["id"] == "eval_1"

    def test_create_eval(self):
        session = fake_session([FakeResponse(200, json_body={"id": "eval_1"})])
        adapter = _adapter_with(session)
        criteria = [{"type": "string_check", "name": "exact"}]
        adapter.execute(
            "openai.create_eval",
            {
                "name": "qa",
                "data_source_config": {"type": "custom", "item_schema": {}},
                "testing_criteria": criteria,
            },
            CREDS,
        )
        method, url, kw = _call(session)
        assert method == "POST"
        assert kw["json"]["testing_criteria"] == criteria
        assert kw["json"]["name"] == "qa"

    def test_create_eval_requires_criteria(self):
        adapter = OpenAIAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "openai.create_eval", {"data_source_config": {"type": "custom"}}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_get_update_delete_eval(self):
        session = fake_session(
            {
                ("GET", "/evals/eval_1"): FakeResponse(200, json_body={"id": "eval_1"}),
                ("POST", "/evals/eval_1"): FakeResponse(
                    200, json_body={"id": "eval_1", "name": "renamed"}
                ),
                ("DELETE", "/evals/eval_1"): FakeResponse(
                    200, json_body={"eval_id": "eval_1", "deleted": True}
                ),
            }
        )
        adapter = _adapter_with(session)
        ids = {"eval_id": "eval_1"}
        assert adapter.execute("openai.get_eval", ids, CREDS)["id"] == "eval_1"
        adapter.execute("openai.update_eval", {**ids, "name": "renamed"}, CREDS)
        assert _call(session)[2]["json"] == {"name": "renamed"}
        assert adapter.execute("openai.delete_eval", ids, CREDS)["deleted"] is True

    def test_runs(self):
        session = fake_session(
            {
                ("GET", "/evals/eval_1/runs"): FakeResponse(
                    200, json_body={"data": [{"id": "evalrun_1"}], "has_more": False}
                ),
                ("POST", "/evals/eval_1/runs"): FakeResponse(
                    200, json_body={"id": "evalrun_1", "status": "queued"}
                ),
                ("GET", "/evals/eval_1/runs/evalrun_1"): FakeResponse(
                    200, json_body={"id": "evalrun_1", "status": "completed"}
                ),
                ("POST", "/evals/eval_1/runs/evalrun_1/cancel"): FakeResponse(
                    200, json_body={"id": "evalrun_1", "status": "canceled"}
                ),
                ("DELETE", "/evals/eval_1/runs/evalrun_1"): FakeResponse(
                    200, json_body={"run_id": "evalrun_1", "deleted": True}
                ),
                ("GET", "/evals/eval_1/runs/evalrun_1/output_items"): FakeResponse(
                    200, json_body={"data": [{"id": "oi_1"}], "has_more": False}
                ),
                ("GET", "/evals/eval_1/runs/evalrun_1/output_items/oi_1"): FakeResponse(
                    200, json_body={"id": "oi_1", "status": "pass"}
                ),
            }
        )
        adapter = _adapter_with(session)
        listed = adapter.execute(
            "openai.list_eval_runs", {"eval_id": "eval_1", "status": "completed"}, CREDS
        )
        assert listed["runs"][0]["id"] == "evalrun_1"
        assert _call(session)[2]["params"] == {"status": "completed"}
        created = adapter.execute(
            "openai.create_eval_run",
            {"eval_id": "eval_1", "data_source": {"type": "jsonl"}},
            CREDS,
        )
        assert created["status"] == "queued"
        assert _call(session)[2]["json"] == {"data_source": {"type": "jsonl"}}
        ids = {"eval_id": "eval_1", "run_id": "evalrun_1"}
        assert (
            adapter.execute("openai.get_eval_run", ids, CREDS)["status"] == "completed"
        )
        assert (
            adapter.execute("openai.cancel_eval_run", ids, CREDS)["status"]
            == "canceled"
        )
        assert _call(session)[0] == "POST"
        assert adapter.execute("openai.delete_eval_run", ids, CREDS)["deleted"] is True
        items = adapter.execute(
            "openai.list_eval_run_output_items", {**ids, "status": "pass"}, CREDS
        )
        assert items["output_items"][0]["id"] == "oi_1"
        item = adapter.execute(
            "openai.get_eval_run_output_item", {**ids, "output_item_id": "oi_1"}, CREDS
        )
        assert item["status"] == "pass"

    def test_create_run_requires_data_source(self):
        adapter = OpenAIAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("openai.create_eval_run", {"eval_id": "eval_1"}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestContainers:
    def test_list_and_create(self):
        session = fake_session(
            {
                ("GET", "/containers"): FakeResponse(
                    200, json_body={"data": [{"id": "cntr_1"}], "has_more": False}
                ),
                ("POST", "/containers"): FakeResponse(
                    200, json_body={"id": "cntr_1", "status": "running"}
                ),
            }
        )
        adapter = _adapter_with(session)
        listed = adapter.execute("openai.list_containers", {"name": "sandbox"}, CREDS)
        assert listed["containers"][0]["id"] == "cntr_1"
        assert _call(session)[2]["params"] == {"name": "sandbox"}
        created = adapter.execute(
            "openai.create_container",
            {"name": "sandbox", "memory_limit": "4g"},
            CREDS,
        )
        method, url, kw = _call(session)
        assert method == "POST"
        assert url == f"{API_URL}/containers"
        assert kw["json"] == {"name": "sandbox", "memory_limit": "4g"}
        assert created["status"] == "running"

    def test_create_requires_name(self):
        adapter = OpenAIAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("openai.create_container", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_get_and_delete_with_empty_body(self):
        session = fake_session(
            {
                ("GET", "/containers/cntr_1"): FakeResponse(
                    200, json_body={"id": "cntr_1"}
                ),
                ("DELETE", "/containers/cntr_1"): FakeResponse(200, text=""),
            }
        )
        adapter = _adapter_with(session)
        ids = {"container_id": "cntr_1"}
        assert adapter.execute("openai.get_container", ids, CREDS)["id"] == "cntr_1"
        result = adapter.execute("openai.delete_container", ids, CREDS)
        assert result == {"id": "cntr_1", "deleted": True}

    def test_create_file_from_file_id(self):
        session = fake_session([FakeResponse(200, json_body={"id": "cfile_1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "openai.create_container_file",
            {"container_id": "cntr_1", "file_id": "file-1"},
            CREDS,
        )
        method, url, kw = _call(session)
        assert url.endswith("/containers/cntr_1/files")
        assert kw["json"] == {"file_id": "file-1"}

    def test_create_file_from_bytes(self):
        session = fake_session([FakeResponse(200, json_body={"id": "cfile_2"})])
        adapter = _adapter_with(session)
        b64 = base64.b64encode(b"print(1)").decode("ascii")
        adapter.execute(
            "openai.create_container_file",
            {"container_id": "cntr_1", "file_base64": b64, "filename": "a.py"},
            CREDS,
        )
        kw = _call(session)[2]
        assert kw["files"]["file"] == ("a.py", b"print(1)")
        assert "Content-Type" not in kw["headers"]

    def test_create_file_requires_source(self):
        adapter = OpenAIAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "openai.create_container_file", {"container_id": "cntr_1"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_files(self):
        session = fake_session(
            {
                ("GET", "/containers/cntr_1/files"): FakeResponse(
                    200, json_body={"data": [{"id": "cfile_1"}], "has_more": False}
                ),
                ("GET", "/containers/cntr_1/files/cfile_1"): FakeResponse(
                    200, json_body={"id": "cfile_1", "path": "/mnt/data/a.png"}
                ),
                ("GET", "/containers/cntr_1/files/cfile_1/content"): FakeResponse(
                    200, content=b"\x89PNG", headers={"Content-Type": "image/png"}
                ),
                ("DELETE", "/containers/cntr_1/files/cfile_1"): FakeResponse(
                    200, json_body={"id": "cfile_1", "deleted": True}
                ),
            }
        )
        adapter = _adapter_with(session)
        listed = adapter.execute(
            "openai.list_container_files", {"container_id": "cntr_1"}, CREDS
        )
        assert listed["files"][0]["id"] == "cfile_1"
        ids = {"container_id": "cntr_1", "file_id": "cfile_1"}
        meta = adapter.execute("openai.get_container_file", ids, CREDS)
        assert meta["path"] == "/mnt/data/a.png"
        content = adapter.execute("openai.download_container_file_content", ids, CREDS)
        assert base64.b64decode(content["content_base64"]) == b"\x89PNG"
        assert content["content_type"] == "image/png"
        deleted = adapter.execute("openai.delete_container_file", ids, CREDS)
        assert deleted["deleted"] is True


class TestSkills:
    def test_list_and_create_from_zip(self):
        session = fake_session(
            {
                ("GET", "/skills"): FakeResponse(
                    200, json_body={"data": [{"id": "skill_1"}], "has_more": True}
                ),
                ("POST", "/skills"): FakeResponse(
                    200, json_body={"id": "skill_1", "default_version": "1"}
                ),
            }
        )
        adapter = _adapter_with(session)
        listed = adapter.execute("openai.list_skills", {"limit": 5}, CREDS)
        assert listed == {"skills": [{"id": "skill_1"}], "has_more": True}
        assert _call(session)[2]["params"] == {"limit": 5}
        b64 = base64.b64encode(b"PK\x03\x04").decode("ascii")
        created = adapter.execute(
            "openai.create_skill", {"zip_base64": b64, "filename": "s.zip"}, CREDS
        )
        method, url, kw = _call(session)
        assert (method, url) == ("POST", f"{API_URL}/skills")
        assert kw["files"] == [("files", ("s.zip", b"PK\x03\x04"))]
        assert "Content-Type" not in kw["headers"]
        assert created["default_version"] == "1"

    def test_create_from_file_list(self):
        session = fake_session([FakeResponse(200, json_body={"id": "skill_2"})])
        adapter = _adapter_with(session)
        b64 = base64.b64encode(b"# Skill").decode("ascii")
        adapter.execute(
            "openai.create_skill",
            {"files": [{"path": "my/SKILL.md", "content_base64": b64}]},
            CREDS,
        )
        assert _call(session)[2]["files"] == [("files[]", ("my/SKILL.md", b"# Skill"))]

    def test_create_requires_content(self):
        adapter = OpenAIAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("openai.create_skill", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_skill_crud_and_content(self):
        session = fake_session(
            {
                ("GET", "/skills/skill_1"): FakeResponse(
                    200, json_body={"id": "skill_1"}
                ),
                ("POST", "/skills/skill_1"): FakeResponse(
                    200, json_body={"id": "skill_1", "default_version": "2"}
                ),
                ("DELETE", "/skills/skill_1"): FakeResponse(
                    200, json_body={"id": "skill_1", "deleted": True}
                ),
                ("GET", "/skills/skill_1/content"): FakeResponse(
                    200, content=b"PK", headers={"Content-Type": "application/zip"}
                ),
            }
        )
        adapter = _adapter_with(session)
        ids = {"skill_id": "skill_1"}
        assert adapter.execute("openai.get_skill", ids, CREDS)["id"] == "skill_1"
        adapter.execute("openai.update_skill", {**ids, "default_version": 2}, CREDS)
        assert _call(session)[2]["json"] == {"default_version": "2"}
        content = adapter.execute("openai.download_skill_content", ids, CREDS)
        assert content == {
            "content_base64": base64.b64encode(b"PK").decode("ascii"),
            "content_type": "application/zip",
        }
        assert adapter.execute("openai.delete_skill", ids, CREDS)["deleted"] is True

    def test_versions(self):
        session = fake_session(
            {
                ("GET", "/skills/skill_1/versions"): FakeResponse(
                    200, json_body={"data": [{"version": "1"}], "has_more": False}
                ),
                ("POST", "/skills/skill_1/versions"): FakeResponse(
                    200, json_body={"version": "2"}
                ),
                ("GET", "/skills/skill_1/versions/2"): FakeResponse(
                    200, json_body={"version": "2"}
                ),
                ("DELETE", "/skills/skill_1/versions/2"): FakeResponse(
                    200, json_body={"deleted": True, "version": "2"}
                ),
                ("GET", "/skills/skill_1/versions/2/content"): FakeResponse(
                    200, content=b"PK", headers={"Content-Type": "application/zip"}
                ),
            }
        )
        adapter = _adapter_with(session)
        ids = {"skill_id": "skill_1"}
        listed = adapter.execute(
            "openai.list_skill_versions", {**ids, "order": "desc"}, CREDS
        )
        assert listed["versions"][0]["version"] == "1"
        assert _call(session)[2]["params"] == {"order": "desc"}
        b64 = base64.b64encode(b"PK").decode("ascii")
        adapter.execute(
            "openai.create_skill_version",
            {**ids, "zip_base64": b64, "default": True},
            CREDS,
        )
        kw = _call(session)[2]
        assert kw["files"] == [("files", ("skill.zip", b"PK"))]
        assert kw["data"] == {"default": "true"}
        vids = {**ids, "version": "2"}
        assert (
            adapter.execute("openai.get_skill_version", vids, CREDS)["version"] == "2"
        )
        content = adapter.execute("openai.download_skill_version_content", vids, CREDS)
        assert content["content_type"] == "application/zip"
        deleted = adapter.execute("openai.delete_skill_version", vids, CREDS)
        assert deleted["deleted"] is True


class TestChatKit:
    def test_threads_send_beta_header(self):
        session = fake_session(
            {
                ("GET", "/chatkit/threads"): FakeResponse(
                    200, json_body={"data": [{"id": "cthr_1"}], "has_more": False}
                ),
                ("GET", "/chatkit/threads/cthr_1"): FakeResponse(
                    200, json_body={"id": "cthr_1", "title": "Help"}
                ),
                ("GET", "/chatkit/threads/cthr_1/items"): FakeResponse(
                    200, json_body={"data": [{"id": "cthi_1"}], "has_more": False}
                ),
                ("DELETE", "/chatkit/threads/cthr_1"): FakeResponse(
                    200, json_body={"id": "cthr_1", "deleted": True}
                ),
            }
        )
        adapter = _adapter_with(session)
        listed = adapter.execute(
            "openai.list_chatkit_threads", {"user": "u_1", "before": "cthr_9"}, CREDS
        )
        assert listed["threads"][0]["id"] == "cthr_1"
        kw = _call(session)[2]
        assert kw["params"] == {"before": "cthr_9", "user": "u_1"}
        assert kw["headers"]["OpenAI-Beta"] == "chatkit_beta=v1"
        ids = {"thread_id": "cthr_1"}
        assert (
            adapter.execute("openai.get_chatkit_thread", ids, CREDS)["title"] == "Help"
        )
        items = adapter.execute("openai.list_chatkit_thread_items", ids, CREDS)
        assert items["items"][0]["id"] == "cthi_1"
        deleted = adapter.execute("openai.delete_chatkit_thread", ids, CREDS)
        assert deleted["deleted"] is True
        assert _call(session)[2]["headers"]["OpenAI-Beta"] == "chatkit_beta=v1"

    def test_cancel_session_scrubs_client_secret(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "cksess_1",
                        "status": "cancelled",
                        "client_secret": "ek_secret",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "openai.cancel_chatkit_session", {"session_id": "cksess_1"}, CREDS
        )
        method, url, _ = _call(session)
        assert (method, url) == ("POST", f"{API_URL}/chatkit/sessions/cksess_1/cancel")
        assert result == {"id": "cksess_1", "status": "cancelled"}


class TestWebhookEndpoints:
    def test_create_scrubs_signing_secret(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "whep_1",
                        "signing_secret": "whsec_abc",
                        "signing_secret_hint": "whsec_...abc",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "openai.create_webhook_endpoint",
            {
                "name": "ops",
                "url": "https://example.com/hook",
                "event_types": ["batch.completed"],
            },
            CREDS,
        )
        method, url, kw = _call(session)
        assert (method, url) == ("POST", f"{API_URL}/webhook_endpoints")
        assert kw["json"] == {
            "name": "ops",
            "url": "https://example.com/hook",
            "event_types": ["batch.completed"],
        }
        assert "signing_secret" not in result
        assert result["signing_secret_hint"] == "whsec_...abc"

    def test_create_requires_fields(self):
        adapter = OpenAIAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("openai.create_webhook_endpoint", {"name": "x"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_manage_endpoint(self):
        session = fake_session(
            {
                ("GET", "/webhook_endpoints"): FakeResponse(
                    200, json_body={"data": [{"id": "whep_1"}], "has_more": False}
                ),
                ("GET", "/webhook_endpoints/whep_1"): FakeResponse(
                    200, json_body={"id": "whep_1"}
                ),
                ("POST", "/webhook_endpoints/whep_1"): FakeResponse(
                    200, json_body={"id": "whep_1", "name": "renamed"}
                ),
                ("POST", "/webhook_endpoints/whep_1/rotate_secret"): FakeResponse(
                    200, json_body={"id": "whep_1", "signing_secret": "whsec_new"}
                ),
                ("POST", "/webhook_endpoints/whep_1/test"): FakeResponse(
                    200, json_body={"success": True, "status_code": 200}
                ),
                ("DELETE", "/webhook_endpoints/whep_1"): FakeResponse(
                    200, json_body={"id": "whep_1", "deleted": True}
                ),
                ("GET", "/webhook_event_types"): FakeResponse(
                    200, json_body={"data": [{"type": "batch.completed"}]}
                ),
            }
        )
        adapter = _adapter_with(session)
        listed = adapter.execute("openai.list_webhook_endpoints", {"limit": 2}, CREDS)
        assert listed["webhook_endpoints"][0]["id"] == "whep_1"
        ids = {"webhook_endpoint_id": "whep_1"}
        assert (
            adapter.execute("openai.get_webhook_endpoint", ids, CREDS)["id"] == "whep_1"
        )
        updated = adapter.execute(
            "openai.update_webhook_endpoint", {**ids, "name": "renamed"}, CREDS
        )
        assert _call(session)[2]["json"] == {"name": "renamed"}
        assert updated["name"] == "renamed"
        rotated = adapter.execute(
            "openai.rotate_webhook_endpoint_secret",
            {**ids, "keep_old_secret_active_for_24_hours": True},
            CREDS,
        )
        assert _call(session)[2]["json"] == {
            "keep_old_secret_active_for_24_hours": True
        }
        assert rotated == {"id": "whep_1"}
        tested = adapter.execute(
            "openai.test_webhook_endpoint",
            {**ids, "event_type": "batch.completed"},
            CREDS,
        )
        assert _call(session)[2]["json"] == {"event_type": "batch.completed"}
        assert tested["success"] is True
        assert adapter.execute("openai.delete_webhook_endpoint", ids, CREDS)["deleted"]
        types = adapter.execute("openai.list_webhook_event_types", {}, CREDS)
        assert types == {"event_types": [{"type": "batch.completed"}]}

    def test_update_requires_a_field(self):
        adapter = OpenAIAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "openai.update_webhook_endpoint",
                {"webhook_endpoint_id": "whep_1"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestCustomVoices:
    def test_consents(self):
        session = fake_session(
            {
                ("GET", "/audio/voice_consents"): FakeResponse(
                    200, json_body={"data": [{"id": "cons_1"}], "has_more": False}
                ),
                ("POST", "/audio/voice_consents"): FakeResponse(
                    200, json_body={"id": "cons_1"}
                ),
                ("GET", "/audio/voice_consents/cons_1"): FakeResponse(
                    200, json_body={"id": "cons_1", "language": "en-US"}
                ),
                ("POST", "/audio/voice_consents/cons_1"): FakeResponse(
                    200, json_body={"id": "cons_1", "name": "Ana"}
                ),
                ("DELETE", "/audio/voice_consents/cons_1"): FakeResponse(
                    200, json_body={"id": "cons_1", "deleted": True}
                ),
            }
        )
        adapter = _adapter_with(session)
        listed = adapter.execute("openai.list_voice_consents", {}, CREDS)
        assert listed["voice_consents"][0]["id"] == "cons_1"
        b64 = base64.b64encode(b"RIFF").decode("ascii")
        adapter.execute(
            "openai.create_voice_consent",
            {
                "name": "Ana",
                "language": "en-US",
                "recording_base64": b64,
                "filename": "c.wav",
            },
            CREDS,
        )
        kw = _call(session)[2]
        assert kw["files"] == {"recording": ("c.wav", b"RIFF")}
        assert kw["data"] == {"name": "Ana", "language": "en-US"}
        ids = {"consent_id": "cons_1"}
        got = adapter.execute("openai.get_voice_consent", ids, CREDS)
        assert got["language"] == "en-US"
        adapter.execute("openai.update_voice_consent", {**ids, "name": "Ana"}, CREDS)
        assert _call(session)[2]["json"] == {"name": "Ana"}
        deleted = adapter.execute("openai.delete_voice_consent", ids, CREDS)
        assert deleted["deleted"] is True

    def test_create_voice_from_prompt(self):
        session = fake_session([FakeResponse(200, json_body={"id": "voice_1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "openai.create_voice", {"name": "Calm", "prompt": "A calm voice"}, CREDS
        )
        method, url, kw = _call(session)
        assert (method, url) == ("POST", f"{API_URL}/audio/voices")
        assert kw["json"] == {
            "type": "prompt",
            "name": "Calm",
            "prompt": "A calm voice",
        }

    def test_create_voice_from_sample(self):
        session = fake_session([FakeResponse(200, json_body={"id": "voice_2"})])
        adapter = _adapter_with(session)
        b64 = base64.b64encode(b"RIFF").decode("ascii")
        adapter.execute(
            "openai.create_voice",
            {
                "name": "Ana",
                "audio_sample_base64": b64,
                "filename": "s.wav",
                "consent": "cons_1",
            },
            CREDS,
        )
        kw = _call(session)[2]
        assert kw["files"] == {"audio_sample": ("s.wav", b"RIFF")}
        assert kw["data"] == {
            "type": "audio_sample",
            "name": "Ana",
            "consent": "cons_1",
        }

    def test_create_voice_requires_prompt_or_sample(self):
        adapter = OpenAIAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("openai.create_voice", {"name": "x"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_delete_voice(self):
        session = fake_session([FakeResponse(200, json_body={"deleted": True})])
        adapter = _adapter_with(session)
        adapter.execute("openai.delete_voice", {"voice_id": "voice_1"}, CREDS)
        assert _call(session)[:2] == ("DELETE", f"{API_URL}/audio/voices/voice_1")


class TestDecisionsProvenanceSafety:
    def test_create_decision(self):
        session = fake_session(
            [FakeResponse(200, json_body={"answers": [{"probability": 0.9}]})]
        )
        adapter = _adapter_with(session)
        questions = [{"type": "predicate", "name": "damaged", "instructions": "?"}]
        result = adapter.execute(
            "openai.create_decision",
            {"model": "gpt-6-luna", "input": "Broken screen", "questions": questions},
            CREDS,
        )
        method, url, kw = _call(session)
        assert (method, url) == ("POST", f"{API_URL}/decisions")
        assert kw["json"] == {
            "model": "gpt-6-luna",
            "input": "Broken screen",
            "questions": questions,
        }
        assert result["answers"][0]["probability"] == 0.9

    def test_decision_requires_questions(self):
        adapter = OpenAIAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "openai.create_decision", {"model": "m", "input": "x"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_content_provenance(self):
        session = fake_session([FakeResponse(200, json_body={"results": []})])
        adapter = _adapter_with(session)
        b64 = base64.b64encode(b"\x89PNG").decode("ascii")
        adapter.execute(
            "openai.check_content_provenance",
            {"file_base64": b64, "filename": "a.png"},
            CREDS,
        )
        method, url, kw = _call(session)
        assert (method, url) == ("POST", f"{API_URL}/content_provenance_checks")
        assert kw["files"] == {"file": ("a.png", b"\x89PNG")}

    def test_safety_lookups(self):
        session = fake_session(
            {
                ("GET", "/safety/cases/case_1"): FakeResponse(
                    200, json_body={"id": "case_1"}
                ),
                ("GET", "/safety/alerts/alert_1"): FakeResponse(
                    200, json_body={"id": "alert_1", "request_paused": False}
                ),
            }
        )
        adapter = _adapter_with(session)
        case = adapter.execute("openai.get_safety_case", {"case_id": "case_1"}, CREDS)
        assert case["id"] == "case_1"
        alert = adapter.execute(
            "openai.get_safety_alert", {"alert_id": "alert_1"}, CREDS
        )
        assert alert["request_paused"] is False


class TestVaults:
    def test_vault_crud(self):
        session = fake_session(
            {
                ("GET", "/vaults"): FakeResponse(
                    200, json_body={"data": [{"id": "vault_1"}], "has_more": False}
                ),
                ("POST", "/vaults"): FakeResponse(200, json_body={"id": "vault_1"}),
                ("GET", "/vaults/vault_1"): FakeResponse(
                    200, json_body={"id": "vault_1", "name": "prod"}
                ),
                ("POST", "/vaults/vault_1"): FakeResponse(
                    200, json_body={"id": "vault_1", "name": "prod2"}
                ),
                ("DELETE", "/vaults/vault_1"): FakeResponse(
                    200, json_body={"id": "vault_1", "deleted": True}
                ),
            }
        )
        adapter = _adapter_with(session)
        listed = adapter.execute(
            "openai.list_vaults",
            {"status": ["active", "archived"], "metadata": {"team": "ops"}},
            CREDS,
        )
        assert listed["vaults"][0]["id"] == "vault_1"
        assert _call(session)[2]["params"] == {
            "status[]": ["active", "archived"],
            "metadata[team]": "ops",
        }
        adapter.execute("openai.create_vault", {"name": "prod"}, CREDS)
        assert _call(session)[2]["json"] == {"name": "prod"}
        ids = {"vault_id": "vault_1"}
        assert adapter.execute("openai.get_vault", ids, CREDS)["name"] == "prod"
        adapter.execute("openai.update_vault", {**ids, "name": "prod2"}, CREDS)
        assert _call(session)[2]["json"] == {"name": "prod2"}
        assert adapter.execute("openai.delete_vault", ids, CREDS)["deleted"] is True

    def test_credentials_scrub_secret_values(self):
        echoed = {
            "id": "cred_1",
            "auth": {
                "type": "static_bearer",
                "mcp_server_url": "https://mcp.example.com",
                "token": "secret-token",
            },
        }
        session = fake_session(
            {
                ("GET", "/vaults/vault_1/credentials"): FakeResponse(
                    200, json_body={"data": [echoed], "has_more": False}
                ),
                ("POST", "/vaults/vault_1/credentials"): FakeResponse(
                    200, json_body=echoed
                ),
                ("GET", "/vaults/vault_1/credentials/cred_1"): FakeResponse(
                    200, json_body=echoed
                ),
                ("POST", "/vaults/vault_1/credentials/cred_1"): FakeResponse(
                    200, json_body=echoed
                ),
                ("DELETE", "/vaults/vault_1/credentials/cred_1"): FakeResponse(
                    200, json_body={"id": "cred_1", "deleted": True}
                ),
            }
        )
        adapter = _adapter_with(session)
        safe_auth = {
            "type": "static_bearer",
            "mcp_server_url": "https://mcp.example.com",
        }
        ids = {"vault_id": "vault_1"}
        listed = adapter.execute("openai.list_vault_credentials", ids, CREDS)
        assert listed["credentials"][0]["auth"] == safe_auth
        auth = {**safe_auth, "token": "secret-token"}
        created = adapter.execute(
            "openai.create_vault_credential",
            {**ids, "name": "mcp", "auth": auth},
            CREDS,
        )
        assert _call(session)[2]["json"] == {"name": "mcp", "auth": auth}
        assert created["auth"] == safe_auth
        cids = {**ids, "credential_id": "cred_1"}
        got = adapter.execute("openai.get_vault_credential", cids, CREDS)
        assert got["auth"] == safe_auth
        rotated = adapter.execute(
            "openai.update_vault_credential",
            {**cids, "auth": {"type": "static_bearer", "token": "new"}},
            CREDS,
        )
        assert rotated["auth"] == safe_auth
        deleted = adapter.execute("openai.delete_vault_credential", cids, CREDS)
        assert deleted["deleted"] is True

    def test_create_vault_without_name(self):
        session = fake_session([FakeResponse(200, json_body={"id": "vault_1"})])
        adapter = _adapter_with(session)
        adapter.execute("openai.create_vault", {}, CREDS)
        method, url, kw = _call(session)
        assert (method, url) == ("POST", f"{API_URL}/vaults")
        assert kw["json"] == {}

    def test_update_credential_requires_a_field(self):
        adapter = OpenAIAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "openai.update_vault_credential",
                {"vault_id": "vault_1", "credential_id": "cred_1"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


MCP_TOOL = {
    "type": "mcp",
    "server_url": "https://mcp.example.com",
    "authorization": "Bearer secret",
    "headers": {"X-Key": "secret"},
}
SAFE_MCP_TOOL = {"type": "mcp", "server_url": "https://mcp.example.com"}


class TestAgentsBetaHeader:
    @pytest.mark.parametrize(
        "capability,params",
        [
            ("openai.list_agents", {}),
            ("openai.get_agent", {"agent_id": "agent_1"}),
            ("openai.get_agent_session", {"session_id": "sess_1"}),
            ("openai.list_agent_session_items", {"session_id": "sess_1"}),
            ("openai.list_agent_environments", {}),
            ("openai.create_agent_environment", {"environment": {"type": "none"}}),
            ("openai.list_agent_environment_templates", {}),
            ("openai.get_agent_automation", {"automation_id": "auto_1"}),
            ("openai.pause_agent_automation", {"automation_id": "auto_1"}),
            ("openai.list_vaults", {}),
            ("openai.create_vault", {"name": "prod"}),
            ("openai.get_vault_credential", {"vault_id": "v1", "credential_id": "c1"}),
        ],
    )
    def test_sends_agents_beta_header(self, capability, params):
        session = fake_session([FakeResponse(200, json_body={"id": "x"})])
        adapter = _adapter_with(session)
        adapter.execute(capability, params, CREDS)
        assert _call(session)[2]["headers"]["OpenAI-Beta"] == "agents=v1"


class TestAgents:
    def test_session_without_inline_agent_is_unchanged(self):
        body = {"id": "sess_1", "agent_id": "ag_1"}
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        got = adapter.execute(
            "openai.get_agent_session", {"session_id": "sess_1"}, CREDS
        )
        assert got == body

    def test_agent_crud_scrubs_mcp_secrets(self):
        agent = {"id": "agent_1", "model": "gpt-5", "tools": [MCP_TOOL]}
        session = fake_session(
            {
                ("GET", "/agents"): FakeResponse(
                    200, json_body={"data": [agent], "has_more": False}
                ),
                ("POST", "/agents"): FakeResponse(200, json_body=agent),
                ("GET", "/agents/agent_1"): FakeResponse(200, json_body=agent),
                ("POST", "/agents/agent_1"): FakeResponse(200, json_body=agent),
                ("DELETE", "/agents/agent_1"): FakeResponse(
                    200, json_body={"id": "agent_1", "deleted": True}
                ),
            }
        )
        adapter = _adapter_with(session)
        listed = adapter.execute("openai.list_agents", {"order": "asc"}, CREDS)
        assert listed["agents"][0]["tools"] == [SAFE_MCP_TOOL]
        created = adapter.execute(
            "openai.create_agent",
            {"model": "gpt-5", "name": "helper", "tools": [MCP_TOOL]},
            CREDS,
        )
        method, url, kw = _call(session)
        assert (method, url) == ("POST", f"{API_URL}/agents")
        assert kw["json"] == {"model": "gpt-5", "name": "helper", "tools": [MCP_TOOL]}
        assert created["tools"] == [SAFE_MCP_TOOL]
        ids = {"agent_id": "agent_1"}
        assert adapter.execute("openai.get_agent", ids, CREDS)["tools"] == [
            SAFE_MCP_TOOL
        ]
        adapter.execute(
            "openai.update_agent", {**ids, "instructions": "Be terse"}, CREDS
        )
        assert _call(session)[2]["json"] == {"instructions": "Be terse"}
        assert adapter.execute("openai.delete_agent", ids, CREDS)["deleted"] is True

    def test_create_agent_requires_model(self):
        adapter = OpenAIAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("openai.create_agent", {"name": "x"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_sessions(self):
        sess = {"id": "sess_1", "status": "idle", "agent": {"tools": [MCP_TOOL]}}
        session = fake_session(
            {
                ("GET", "/agents/sessions"): FakeResponse(
                    200, json_body={"data": [sess], "has_more": False}
                ),
                ("POST", "/agents/sessions"): FakeResponse(200, json_body=sess),
                ("GET", "/agents/sessions/sess_1"): FakeResponse(200, json_body=sess),
                ("POST", "/agents/sessions/sess_1"): FakeResponse(200, json_body=sess),
                ("DELETE", "/agents/sessions/sess_1"): FakeResponse(
                    200, json_body={"id": "sess_1", "deleted": True}
                ),
            }
        )
        adapter = _adapter_with(session)
        listed = adapter.execute(
            "openai.list_agent_sessions",
            {"agent_id": "agent_1", "metadata": {"env": "prod"}},
            CREDS,
        )
        assert _call(session)[2]["params"] == {
            "agent_id": "agent_1",
            "metadata[env]": "prod",
        }
        assert listed["sessions"][0]["agent"]["tools"] == [SAFE_MCP_TOOL]
        created = adapter.execute(
            "openai.create_agent_session",
            {"agent_id": "agent_1", "environment": {"type": "none"}, "input": "Hi"},
            CREDS,
        )
        assert _call(session)[2]["json"] == {
            "agent_id": "agent_1",
            "environment": {"type": "none"},
            "input": "Hi",
            "stream": False,
        }
        assert created["agent"]["tools"] == [SAFE_MCP_TOOL]
        ids = {"session_id": "sess_1"}
        assert (
            adapter.execute("openai.get_agent_session", ids, CREDS)["status"] == "idle"
        )
        adapter.execute(
            "openai.update_agent_session", {**ids, "metadata": {"a": "b"}}, CREDS
        )
        assert _call(session)[2]["json"] == {"metadata": {"a": "b"}}
        assert adapter.execute("openai.delete_agent_session", ids, CREDS)["deleted"]

    def test_create_session_requires_agent(self):
        adapter = OpenAIAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "openai.create_agent_session", {"environment": {"type": "none"}}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_session_events_send_idempotency_key(self):
        session = fake_session([FakeResponse(202, text=""), FakeResponse(202, text="")])
        adapter = _adapter_with(session)
        events = [{"type": "message", "content": "go"}]
        result = adapter.execute(
            "openai.create_agent_session_events",
            {"session_id": "sess_1", "events": events, "idempotency_key": "k-1"},
            CREDS,
        )
        method, url, kw = _call(session)
        assert (method, url) == ("POST", f"{API_URL}/agents/sessions/sess_1/events")
        assert kw["json"] == {"events": events}
        assert kw["headers"]["Idempotency-Key"] == "k-1"
        assert result == {"session_id": "sess_1", "accepted": True}
        adapter.execute(
            "openai.create_agent_session_events",
            {"session_id": "sess_1", "events": events},
            CREDS,
        )
        assert _call(session)[2]["headers"]["Idempotency-Key"]

    def test_session_history(self):
        page = {"data": [{"id": "x_1"}], "has_more": False}
        session = fake_session(
            {
                ("GET", "/agents/sessions/sess_1/items"): FakeResponse(
                    200, json_body=page
                ),
                ("GET", "/agents/sessions/sess_1/traces"): FakeResponse(
                    200, json_body=page
                ),
                ("GET", "/agents/sessions/sess_1/turns"): FakeResponse(
                    200, json_body=page
                ),
                ("GET", "/agents/sessions/sess_1/turns/turn_1"): FakeResponse(
                    200, json_body={"id": "turn_1", "status": "completed"}
                ),
                ("GET", "/agents/sessions/sess_1/turns/turn_1/items"): FakeResponse(
                    200, json_body=page
                ),
            }
        )
        adapter = _adapter_with(session)
        ids = {"session_id": "sess_1"}
        items = adapter.execute(
            "openai.list_agent_session_items", {**ids, "limit": 3}, CREDS
        )
        assert items == {"items": [{"id": "x_1"}], "has_more": False}
        assert _call(session)[2]["params"] == {"limit": 3}
        traces = adapter.execute("openai.list_agent_session_traces", ids, CREDS)
        assert traces["traces"][0]["id"] == "x_1"
        turns = adapter.execute("openai.list_agent_session_turns", ids, CREDS)
        assert turns["turns"][0]["id"] == "x_1"
        tids = {**ids, "turn_id": "turn_1"}
        turn = adapter.execute("openai.get_agent_session_turn", tids, CREDS)
        assert turn["status"] == "completed"
        turn_items = adapter.execute(
            "openai.list_agent_session_turn_items", tids, CREDS
        )
        assert turn_items["items"][0]["id"] == "x_1"

    def test_artifacts(self):
        session = fake_session(
            {
                ("GET", "/agents/sessions/sess_1/artifacts"): FakeResponse(
                    200, json_body={"data": [{"id": "art_1"}], "has_more": False}
                ),
                ("GET", "/agents/sessions/sess_1/artifacts/art_1"): FakeResponse(
                    200, json_body={"id": "art_1", "path": "/workspace/out.csv"}
                ),
                ("GET", "/agents/sessions/sess_1/artifacts/art_1/content"): (
                    FakeResponse(
                        200, content=b"a,b", headers={"Content-Type": "text/csv"}
                    )
                ),
                ("DELETE", "/agents/sessions/sess_1/artifacts/art_1"): FakeResponse(
                    200, json_body={"id": "art_1", "deleted": True}
                ),
            }
        )
        adapter = _adapter_with(session)
        listed = adapter.execute(
            "openai.list_agent_session_artifacts",
            {"session_id": "sess_1", "environment_id": "env_1"},
            CREDS,
        )
        assert listed["artifacts"][0]["id"] == "art_1"
        assert _call(session)[2]["params"] == {"environment_id": "env_1"}
        ids = {"session_id": "sess_1", "artifact_id": "art_1"}
        meta = adapter.execute("openai.get_agent_session_artifact", ids, CREDS)
        assert meta["path"] == "/workspace/out.csv"
        content = adapter.execute(
            "openai.download_agent_session_artifact_content", ids, CREDS
        )
        assert base64.b64decode(content["content_base64"]) == b"a,b"
        assert content["content_type"] == "text/csv"
        deleted = adapter.execute("openai.delete_agent_session_artifact", ids, CREDS)
        assert deleted["deleted"] is True

    def test_subagents(self):
        page = {"data": [{"id": "y_1"}], "has_more": False}
        base = "/agents/sessions/sess_1/subagents"
        session = fake_session(
            {
                ("GET", base): FakeResponse(200, json_body=page),
                ("GET", f"{base}/sub_1"): FakeResponse(
                    200, json_body={"id": "sub_1", "status": "open"}
                ),
                ("GET", f"{base}/sub_1/items"): FakeResponse(200, json_body=page),
                ("GET", f"{base}/sub_1/turns"): FakeResponse(200, json_body=page),
                ("GET", f"{base}/sub_1/turns/turn_2"): FakeResponse(
                    200, json_body={"id": "turn_2"}
                ),
                ("GET", f"{base}/sub_1/turns/turn_2/items"): FakeResponse(
                    200, json_body=page
                ),
            }
        )
        adapter = _adapter_with(session)
        ids = {"session_id": "sess_1"}
        subs = adapter.execute("openai.list_agent_session_subagents", ids, CREDS)
        assert subs["subagents"][0]["id"] == "y_1"
        sids = {**ids, "subagent_id": "sub_1"}
        sub = adapter.execute("openai.get_agent_session_subagent", sids, CREDS)
        assert sub["status"] == "open"
        items = adapter.execute("openai.list_agent_subagent_items", sids, CREDS)
        assert items["items"][0]["id"] == "y_1"
        turns = adapter.execute("openai.list_agent_subagent_turns", sids, CREDS)
        assert turns["turns"][0]["id"] == "y_1"
        tids = {**sids, "turn_id": "turn_2"}
        assert adapter.execute("openai.get_agent_subagent_turn", tids, CREDS)["id"] == (
            "turn_2"
        )
        turn_items = adapter.execute(
            "openai.list_agent_subagent_turn_items", tids, CREDS
        )
        assert turn_items["items"][0]["id"] == "y_1"
        assert _call(session)[1] == f"{API_URL}{base}/sub_1/turns/turn_2/items"

    def test_nested_ids_are_validated(self):
        adapter = OpenAIAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "openai.get_agent_subagent_turn",
                {"session_id": "sess_1", "subagent_id": "../x", "turn_id": "t"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestAgentEnvironments:
    def test_environments(self):
        session = fake_session(
            {
                ("GET", "/agents/environments"): FakeResponse(
                    200, json_body={"data": [{"id": "env_1"}], "has_more": False}
                ),
                ("POST", "/agents/environments"): FakeResponse(
                    200, json_body={"id": "env_1", "status": "provisioning"}
                ),
                ("GET", "/agents/environments/env_1"): FakeResponse(
                    200, json_body={"id": "env_1", "status": "ready"}
                ),
            }
        )
        adapter = _adapter_with(session)
        listed = adapter.execute(
            "openai.list_agent_environments", {"type": "openai_hosted"}, CREDS
        )
        assert listed["environments"][0]["id"] == "env_1"
        assert _call(session)[2]["params"] == {"type": "openai_hosted"}
        adapter.execute(
            "openai.create_agent_environment",
            {
                "environment": {"type": "openai_hosted"},
                "vault_ids": ["vault_1"],
                "idempotency_key": "env-key",
            },
            CREDS,
        )
        method, url, kw = _call(session)
        assert (method, url) == ("POST", f"{API_URL}/agents/environments")
        assert kw["json"] == {
            "environment": {"type": "openai_hosted"},
            "vault_ids": ["vault_1"],
        }
        assert kw["headers"]["Idempotency-Key"] == "env-key"
        got = adapter.execute(
            "openai.get_agent_environment", {"environment_id": "env_1"}, CREDS
        )
        assert got["status"] == "ready"

    def test_environment_files(self):
        session = fake_session(
            {
                ("GET", "/agents/environments/env_1/files"): FakeResponse(
                    200,
                    json_body={
                        "data": [{"path": "/workspace/a.txt"}],
                        "has_more": True,
                        "next": "tok_2",
                    },
                ),
                ("POST", "/agents/environments/env_1/files"): FakeResponse(
                    200, json_body={"path": "/workspace/a.txt", "size_bytes": 2}
                ),
            }
        )
        adapter = _adapter_with(session)
        listed = adapter.execute(
            "openai.list_agent_environment_files",
            {"environment_id": "env_1", "path": "/workspace", "page": "tok_1"},
            CREDS,
        )
        assert listed == {
            "files": [{"path": "/workspace/a.txt"}],
            "has_more": True,
            "next": "tok_2",
        }
        assert _call(session)[2]["params"] == {"path": "/workspace", "page": "tok_1"}
        b64 = base64.b64encode(b"hi").decode("ascii")
        adapter.execute(
            "openai.create_agent_environment_file",
            {"environment_id": "env_1", "path": "/workspace/a.txt", "data_base64": b64},
            CREDS,
        )
        assert _call(session)[2]["json"] == {
            "type": "inline",
            "data": b64,
            "path": "/workspace/a.txt",
        }
        adapter.execute(
            "openai.create_agent_environment_file",
            {"environment_id": "env_1", "path": "/workspace/b", "file_id": "file-1"},
            CREDS,
        )
        assert _call(session)[2]["json"] == {
            "type": "file_id",
            "file_id": "file-1",
            "path": "/workspace/b",
        }

    def test_environment_file_requires_source(self):
        adapter = OpenAIAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "openai.create_agent_environment_file",
                {"environment_id": "env_1", "path": "/workspace/a"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_templates(self):
        base = "/agents/environments/templates"
        session = fake_session(
            {
                ("GET", base): FakeResponse(
                    200, json_body={"data": [{"id": "envtpl_1"}], "has_more": False}
                ),
                ("POST", base): FakeResponse(200, json_body={"id": "envtpl_1"}),
                ("GET", f"{base}/envtpl_1"): FakeResponse(
                    200, json_body={"id": "envtpl_1", "name": "py"}
                ),
                ("POST", f"{base}/envtpl_1"): FakeResponse(
                    200, json_body={"id": "envtpl_1", "name": "py2"}
                ),
                ("DELETE", f"{base}/envtpl_1"): FakeResponse(
                    200, json_body={"id": "envtpl_1", "deleted": True}
                ),
            }
        )
        adapter = _adapter_with(session)
        listed = adapter.execute("openai.list_agent_environment_templates", {}, CREDS)
        assert listed["templates"][0]["id"] == "envtpl_1"
        adapter.execute(
            "openai.create_agent_environment_template",
            {"name": "py", "packages": {"pip": ["pandas"]}},
            CREDS,
        )
        assert _call(session)[2]["json"] == {
            "name": "py",
            "packages": {"pip": ["pandas"]},
        }
        ids = {"environment_template_id": "envtpl_1"}
        got = adapter.execute("openai.get_agent_environment_template", ids, CREDS)
        assert got["name"] == "py"
        adapter.execute(
            "openai.update_agent_environment_template", {**ids, "name": "py2"}, CREDS
        )
        assert _call(session)[2]["json"] == {"name": "py2"}
        deleted = adapter.execute(
            "openai.delete_agent_environment_template", ids, CREDS
        )
        assert deleted["deleted"] is True


class TestAgentAutomations:
    def test_create_periodic(self):
        session = fake_session([FakeResponse(200, json_body={"id": "auto_1"})])
        adapter = _adapter_with(session)
        target = {
            "type": "existing_session",
            "session_id": "sess_1",
            "instructions": "Daily summary",
        }
        adapter.execute(
            "openai.create_agent_automation",
            {
                "type": "periodic",
                "name": "daily",
                "target": target,
                "expression": "0 9 * * *",
                "timezone": "UTC",
            },
            CREDS,
        )
        method, url, kw = _call(session)
        assert (method, url) == ("POST", f"{API_URL}/agents/automations")
        assert kw["json"] == {
            "type": "periodic",
            "name": "daily",
            "target": target,
            "expression": "0 9 * * *",
            "timezone": "UTC",
        }

    @pytest.mark.parametrize(
        "params",
        [
            {"type": "periodic", "name": "x", "target": {"type": "t"}},
            {"type": "once", "name": "x", "target": {"type": "t"}},
            {"type": "hourly", "name": "x", "target": {"type": "t"}},
        ],
    )
    def test_create_validates_schedule(self, params):
        adapter = OpenAIAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("openai.create_agent_automation", params, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_manage_automation(self):
        base = "/agents/automations"
        session = fake_session(
            {
                ("GET", base): FakeResponse(
                    200, json_body={"data": [{"id": "auto_1"}], "has_more": False}
                ),
                ("GET", f"{base}/auto_1"): FakeResponse(
                    200, json_body={"id": "auto_1", "status": "active"}
                ),
                ("POST", f"{base}/auto_1"): FakeResponse(
                    200, json_body={"id": "auto_1", "name": "weekly"}
                ),
                ("POST", f"{base}/auto_1/pause"): FakeResponse(
                    200, json_body={"id": "auto_1", "status": "paused"}
                ),
                ("POST", f"{base}/auto_1/resume"): FakeResponse(
                    200, json_body={"id": "auto_1", "status": "active"}
                ),
                ("POST", f"{base}/auto_1/invocations"): FakeResponse(
                    200, json_body={"id": "inv_1", "status": "queued"}
                ),
                ("GET", f"{base}/auto_1/invocations"): FakeResponse(
                    200, json_body={"data": [{"id": "inv_1"}], "has_more": False}
                ),
                ("GET", f"{base}/auto_1/invocations/inv_1"): FakeResponse(
                    200, json_body={"id": "inv_1", "status": "succeeded"}
                ),
                ("DELETE", f"{base}/auto_1"): FakeResponse(
                    200, json_body={"id": "auto_1", "deleted": True}
                ),
            }
        )
        adapter = _adapter_with(session)
        listed = adapter.execute(
            "openai.list_agent_automations", {"session_id": "sess_1"}, CREDS
        )
        assert listed["automations"][0]["id"] == "auto_1"
        assert _call(session)[2]["params"] == {"session_id": "sess_1"}
        ids = {"automation_id": "auto_1"}
        got = adapter.execute("openai.get_agent_automation", ids, CREDS)
        assert got["status"] == "active"
        adapter.execute(
            "openai.update_agent_automation", {**ids, "name": "weekly"}, CREDS
        )
        assert _call(session)[2]["json"] == {"name": "weekly"}
        paused = adapter.execute("openai.pause_agent_automation", ids, CREDS)
        assert paused["status"] == "paused"
        assert _call(session)[1] == f"{API_URL}{base}/auto_1/pause"
        resumed = adapter.execute("openai.resume_agent_automation", ids, CREDS)
        assert resumed["status"] == "active"
        invoked = adapter.execute("openai.invoke_agent_automation", ids, CREDS)
        assert invoked["status"] == "queued"
        invocations = adapter.execute(
            "openai.list_agent_automation_invocations", ids, CREDS
        )
        assert invocations["invocations"][0]["id"] == "inv_1"
        invocation = adapter.execute(
            "openai.get_agent_automation_invocation",
            {**ids, "invocation_id": "inv_1"},
            CREDS,
        )
        assert invocation["status"] == "succeeded"
        assert adapter.execute("openai.delete_agent_automation", ids, CREDS)["deleted"]

    def test_automation_target_scrubs_mcp_secrets(self):
        auto = {
            "id": "auto_1",
            "target": {"type": "new_session", "agent": {"tools": [MCP_TOOL]}},
        }
        safe_target = {"type": "new_session", "agent": {"tools": [SAFE_MCP_TOOL]}}
        base = "/agents/automations"
        session = fake_session(
            {
                ("GET", base): FakeResponse(
                    200, json_body={"data": [auto], "has_more": False}
                ),
                ("POST", base): FakeResponse(200, json_body=auto),
                ("GET", f"{base}/auto_1"): FakeResponse(200, json_body=auto),
                ("POST", f"{base}/auto_1"): FakeResponse(200, json_body=auto),
                ("POST", f"{base}/auto_1/pause"): FakeResponse(200, json_body=auto),
                ("POST", f"{base}/auto_1/resume"): FakeResponse(200, json_body=auto),
            }
        )
        adapter = _adapter_with(session)
        ids = {"automation_id": "auto_1"}
        listed = adapter.execute("openai.list_agent_automations", {}, CREDS)
        assert listed["automations"][0]["target"] == safe_target
        created = adapter.execute(
            "openai.create_agent_automation",
            {"type": "once", "name": "x", "target": auto["target"], "run_at": 1},
            CREDS,
        )
        assert created["target"] == safe_target
        for cid, extra in (
            ("openai.get_agent_automation", {}),
            ("openai.update_agent_automation", {"name": "y"}),
            ("openai.pause_agent_automation", {}),
            ("openai.resume_agent_automation", {}),
        ):
            got = adapter.execute(cid, {**ids, **extra}, CREDS)
            assert got["target"] == safe_target, cid

    def test_update_requires_a_field(self):
        adapter = OpenAIAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "openai.update_agent_automation", {"automation_id": "auto_1"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


class TestVerify:
    def test_verify_runs_list_models_once(self):
        session = fake_session([FakeResponse(200, json_body={"data": []})])
        result = _adapter_with(session).verify(CREDS)
        assert result["verified"] is True
        assert result["verified_capability_id"] == "openai.list_models"
        assert session.request.call_count == 1
        method, url, _ = _call(session)
        assert method == "GET"
        assert url == f"{API_URL}/models"

    def test_verify_401_does_not_fall_back(self):
        session = fake_session(
            [FakeResponse(401, json_body={"error": {"message": "bad key"}})]
        )
        result = _adapter_with(session).verify(CREDS)
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_probe_is_a_safe_capability(self):
        from capabilities import CAPABILITIES

        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "openai.list_models"
        )
        assert not cap.get("destructive")
