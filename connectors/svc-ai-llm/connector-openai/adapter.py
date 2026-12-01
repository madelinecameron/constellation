"""OpenAI connector adapter — pure business logic, no gRPC/proto."""

import base64
import re
import uuid

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    probe_verify,
    scrub,
)

API_URL = "https://api.openai.com/v1"

_PATH_SEGMENT = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]*$")

_RESPONSE_FIELDS = (
    "model",
    "input",
    "instructions",
    "previous_response_id",
    "conversation",
    "prompt",
    "tools",
    "tool_choice",
    "parallel_tool_calls",
    "max_output_tokens",
    "max_tool_calls",
    "temperature",
    "top_p",
    "top_logprobs",
    "text",
    "reasoning",
    "truncation",
    "include",
    "store",
    "metadata",
    "background",
    "service_tier",
    "safety_identifier",
    "prompt_cache_key",
    "prompt_cache_retention",
)

_AGENT_FIELDS = (
    "name",
    "model",
    "metadata",
    "reasoning",
    "text",
    "service_tier",
    "instructions",
    "tools",
    "multi_agent",
    "compaction",
)

_TEMPLATE_FIELDS = (
    "name",
    "packages",
    "setup_commands",
    "network",
    "desktop",
    "env",
    "capability_directories",
    "skills",
    "plugins",
    "files",
)

_AUTOMATION_FIELDS = ("name", "target", "metadata", "expression", "timezone", "run_at")


class OpenAIAdapter:
    def __init__(self):
        self._http_factory = lambda session=None: HTTPClient(
            base_url=API_URL, session=session
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "openai.list_models", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "openai.list_models": self._list_models,
            "openai.chat_completion": self._chat_completion,
            "openai.create_embedding": self._create_embedding,
            "openai.create_image": self._create_image,
            "openai.create_speech": self._create_speech,
            "openai.create_transcription": self._create_transcription,
            "openai.moderation": self._moderation,
            "openai.list_files": self._list_files,
            "openai.upload_file": self._upload_file,
            "openai.get_file": self._get_file,
            "openai.delete_file": self._delete_file,
            "openai.create_batch": self._create_batch,
            "openai.get_batch": self._get_batch,
            "openai.list_batches": self._list_batches,
            "openai.cancel_batch": self._cancel_batch,
            "openai.create_response": self._create_response,
            "openai.get_response": self._get_response,
            "openai.delete_response": self._delete_response,
            "openai.cancel_response": self._cancel_response,
            "openai.list_response_input_items": self._list_response_input_items,
            "openai.count_input_tokens": self._count_input_tokens,
            "openai.compact_response": self._compact_response,
            "openai.create_conversation": self._create_conversation,
            "openai.get_conversation": self._get_conversation,
            "openai.update_conversation": self._update_conversation,
            "openai.delete_conversation": self._delete_conversation,
            "openai.create_conversation_items": self._create_conversation_items,
            "openai.list_conversation_items": self._list_conversation_items,
            "openai.get_conversation_item": self._get_conversation_item,
            "openai.delete_conversation_item": self._delete_conversation_item,
            "openai.list_chat_completions": self._list_chat_completions,
            "openai.get_chat_completion": self._get_chat_completion,
            "openai.update_chat_completion": self._update_chat_completion,
            "openai.delete_chat_completion": self._delete_chat_completion,
            "openai.list_chat_completion_messages": self._list_chat_completion_messages,
            "openai.create_completion": self._create_completion,
            "openai.get_model": self._get_model,
            "openai.delete_model": self._delete_model,
            "openai.download_file_content": self._download_file_content,
            "openai.create_upload": self._create_upload,
            "openai.add_upload_part": self._add_upload_part,
            "openai.complete_upload": self._complete_upload,
            "openai.cancel_upload": self._cancel_upload,
            "openai.edit_image": self._edit_image,
            "openai.list_vector_stores": self._list_vector_stores,
            "openai.create_vector_store": self._create_vector_store,
            "openai.get_vector_store": self._get_vector_store,
            "openai.update_vector_store": self._update_vector_store,
            "openai.delete_vector_store": self._delete_vector_store,
            "openai.search_vector_store": self._search_vector_store,
            "openai.list_vector_store_files": self._list_vector_store_files,
            "openai.create_vector_store_file": self._create_vector_store_file,
            "openai.get_vector_store_file": self._get_vector_store_file,
            "openai.update_vector_store_file": self._update_vector_store_file,
            "openai.delete_vector_store_file": self._delete_vector_store_file,
            "openai.get_vector_store_file_content": self._get_vector_store_file_content,
            "openai.create_vector_store_file_batch": self._create_vector_store_file_batch,
            "openai.get_vector_store_file_batch": self._get_vector_store_file_batch,
            "openai.cancel_vector_store_file_batch": self._cancel_vector_store_file_batch,
            "openai.list_vector_store_file_batch_files": self._list_vector_store_file_batch_files,
            "openai.create_fine_tuning_job": self._create_fine_tuning_job,
            "openai.list_fine_tuning_jobs": self._list_fine_tuning_jobs,
            "openai.get_fine_tuning_job": self._get_fine_tuning_job,
            "openai.cancel_fine_tuning_job": self._cancel_fine_tuning_job,
            "openai.pause_fine_tuning_job": self._pause_fine_tuning_job,
            "openai.resume_fine_tuning_job": self._resume_fine_tuning_job,
            "openai.list_fine_tuning_events": self._list_fine_tuning_events,
            "openai.list_fine_tuning_checkpoints": self._list_fine_tuning_checkpoints,
            "openai.run_grader": self._run_grader,
            "openai.validate_grader": self._validate_grader,
            "openai.list_evals": self._list_evals,
            "openai.create_eval": self._create_eval,
            "openai.get_eval": self._get_eval,
            "openai.update_eval": self._update_eval,
            "openai.delete_eval": self._delete_eval,
            "openai.list_eval_runs": self._list_eval_runs,
            "openai.create_eval_run": self._create_eval_run,
            "openai.get_eval_run": self._get_eval_run,
            "openai.cancel_eval_run": self._cancel_eval_run,
            "openai.delete_eval_run": self._delete_eval_run,
            "openai.list_eval_run_output_items": self._list_eval_run_output_items,
            "openai.get_eval_run_output_item": self._get_eval_run_output_item,
            "openai.list_containers": self._list_containers,
            "openai.create_container": self._create_container,
            "openai.get_container": self._get_container,
            "openai.delete_container": self._delete_container,
            "openai.list_container_files": self._list_container_files,
            "openai.create_container_file": self._create_container_file,
            "openai.get_container_file": self._get_container_file,
            "openai.delete_container_file": self._delete_container_file,
            "openai.download_container_file_content": self._download_container_file_content,
            "openai.list_skills": self._list_skills,
            "openai.create_skill": self._create_skill,
            "openai.get_skill": self._get_skill,
            "openai.update_skill": self._update_skill,
            "openai.delete_skill": self._delete_skill,
            "openai.download_skill_content": self._download_skill_content,
            "openai.create_skill_version": self._create_skill_version,
            "openai.list_skill_versions": self._list_skill_versions,
            "openai.get_skill_version": self._get_skill_version,
            "openai.delete_skill_version": self._delete_skill_version,
            "openai.download_skill_version_content": self._download_skill_version_content,
            "openai.list_chatkit_threads": self._list_chatkit_threads,
            "openai.get_chatkit_thread": self._get_chatkit_thread,
            "openai.delete_chatkit_thread": self._delete_chatkit_thread,
            "openai.list_chatkit_thread_items": self._list_chatkit_thread_items,
            "openai.cancel_chatkit_session": self._cancel_chatkit_session,
            "openai.list_webhook_endpoints": self._list_webhook_endpoints,
            "openai.create_webhook_endpoint": self._create_webhook_endpoint,
            "openai.get_webhook_endpoint": self._get_webhook_endpoint,
            "openai.update_webhook_endpoint": self._update_webhook_endpoint,
            "openai.delete_webhook_endpoint": self._delete_webhook_endpoint,
            "openai.rotate_webhook_endpoint_secret": self._rotate_webhook_endpoint_secret,
            "openai.test_webhook_endpoint": self._test_webhook_endpoint,
            "openai.list_webhook_event_types": self._list_webhook_event_types,
            "openai.list_voice_consents": self._list_voice_consents,
            "openai.create_voice_consent": self._create_voice_consent,
            "openai.get_voice_consent": self._get_voice_consent,
            "openai.update_voice_consent": self._update_voice_consent,
            "openai.delete_voice_consent": self._delete_voice_consent,
            "openai.create_voice": self._create_voice,
            "openai.delete_voice": self._delete_voice,
            "openai.create_decision": self._create_decision,
            "openai.check_content_provenance": self._check_content_provenance,
            "openai.get_safety_case": self._get_safety_case,
            "openai.get_safety_alert": self._get_safety_alert,
            "openai.list_vaults": self._list_vaults,
            "openai.create_vault": self._create_vault,
            "openai.get_vault": self._get_vault,
            "openai.update_vault": self._update_vault,
            "openai.delete_vault": self._delete_vault,
            "openai.list_vault_credentials": self._list_vault_credentials,
            "openai.create_vault_credential": self._create_vault_credential,
            "openai.get_vault_credential": self._get_vault_credential,
            "openai.update_vault_credential": self._update_vault_credential,
            "openai.delete_vault_credential": self._delete_vault_credential,
            "openai.list_agents": self._list_agents,
            "openai.create_agent": self._create_agent,
            "openai.get_agent": self._get_agent,
            "openai.update_agent": self._update_agent,
            "openai.delete_agent": self._delete_agent,
            "openai.list_agent_sessions": self._list_agent_sessions,
            "openai.create_agent_session": self._create_agent_session,
            "openai.get_agent_session": self._get_agent_session,
            "openai.update_agent_session": self._update_agent_session,
            "openai.delete_agent_session": self._delete_agent_session,
            "openai.create_agent_session_events": self._create_agent_session_events,
            "openai.list_agent_session_items": self._list_agent_session_items,
            "openai.list_agent_session_traces": self._list_agent_session_traces,
            "openai.list_agent_session_turns": self._list_agent_session_turns,
            "openai.get_agent_session_turn": self._get_agent_session_turn,
            "openai.list_agent_session_turn_items": self._list_agent_session_turn_items,
            "openai.list_agent_session_artifacts": self._list_agent_session_artifacts,
            "openai.get_agent_session_artifact": self._get_agent_session_artifact,
            "openai.delete_agent_session_artifact": self._delete_agent_session_artifact,
            "openai.download_agent_session_artifact_content": self._download_agent_session_artifact_content,
            "openai.list_agent_session_subagents": self._list_agent_session_subagents,
            "openai.get_agent_session_subagent": self._get_agent_session_subagent,
            "openai.list_agent_subagent_items": self._list_agent_subagent_items,
            "openai.list_agent_subagent_turns": self._list_agent_subagent_turns,
            "openai.get_agent_subagent_turn": self._get_agent_subagent_turn,
            "openai.list_agent_subagent_turn_items": self._list_agent_subagent_turn_items,
            "openai.list_agent_environments": self._list_agent_environments,
            "openai.create_agent_environment": self._create_agent_environment,
            "openai.get_agent_environment": self._get_agent_environment,
            "openai.list_agent_environment_files": self._list_agent_environment_files,
            "openai.create_agent_environment_file": self._create_agent_environment_file,
            "openai.list_agent_environment_templates": self._list_agent_environment_templates,
            "openai.create_agent_environment_template": self._create_agent_environment_template,
            "openai.get_agent_environment_template": self._get_agent_environment_template,
            "openai.update_agent_environment_template": self._update_agent_environment_template,
            "openai.delete_agent_environment_template": self._delete_agent_environment_template,
            "openai.list_agent_automations": self._list_agent_automations,
            "openai.create_agent_automation": self._create_agent_automation,
            "openai.get_agent_automation": self._get_agent_automation,
            "openai.update_agent_automation": self._update_agent_automation,
            "openai.delete_agent_automation": self._delete_agent_automation,
            "openai.pause_agent_automation": self._pause_agent_automation,
            "openai.resume_agent_automation": self._resume_agent_automation,
            "openai.invoke_agent_automation": self._invoke_agent_automation,
            "openai.list_agent_automation_invocations": self._list_agent_automation_invocations,
            "openai.get_agent_automation_invocation": self._get_agent_automation_invocation,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def _http(
        self, credentials: dict, json_body: bool = False
    ) -> tuple[HTTPClient, dict]:
        api_key = credentials.get("api_key") or credentials.get("access_token")
        if not api_key:
            raise ExecutionError(INVALID_TOKEN, "api_key is required in credentials")
        headers = {"Authorization": f"Bearer {api_key}"}
        if credentials.get("organization"):
            headers["OpenAI-Organization"] = credentials["organization"]
        if credentials.get("project"):
            headers["OpenAI-Project"] = credentials["project"]
        if json_body:
            headers["Content-Type"] = "application/json"
        return self._http_factory(), headers

    @staticmethod
    def _require(params: dict, *keys: str) -> None:
        missing = [k for k in keys if params.get(k) in (None, "", [], {})]
        if missing:
            raise ExecutionError(BAD_REQUEST, f"{', '.join(missing)} required")

    @staticmethod
    def _seg(params: dict, key: str) -> str:
        value = params.get(key)
        if not value:
            raise ExecutionError(BAD_REQUEST, f"{key} is required")
        value = str(value)
        if ".." in value or not _PATH_SEGMENT.match(value):
            raise ExecutionError(BAD_REQUEST, f"{key} has invalid characters")
        return value

    @staticmethod
    def _pick(params: dict, keys) -> dict:
        return {k: params[k] for k in keys if params.get(k) is not None}

    @staticmethod
    def _page_query(params: dict, keys=("limit", "after", "order")) -> dict | None:
        query: dict = {}
        for key in keys:
            value = params.get(key)
            if value is None or value == "":
                continue
            if key == "limit":
                query[key] = int(value)
            elif isinstance(value, list):
                query[f"{key}[]"] = value
            else:
                query[key] = value
        return query or None

    @staticmethod
    def _listing(payload, key: str) -> dict:
        if not isinstance(payload, dict):
            return {key: [], "has_more": False}
        return {
            key: payload.get("data", []),
            "has_more": payload.get("has_more", False),
        }

    @staticmethod
    def _scrub_response(payload):
        if not isinstance(payload, dict) or not isinstance(payload.get("tools"), list):
            return payload
        # MCP tool configs can echo `authorization` and `headers` bearer secrets.
        tools = [
            {k: v for k, v in t.items() if k not in ("authorization", "headers")}
            if isinstance(t, dict)
            else t
            for t in payload["tools"]
        ]
        return {**payload, "tools": tools}

    @staticmethod
    def _download(resp) -> dict:
        return {
            "content_base64": base64.b64encode(resp.content).decode("ascii"),
            "content_type": resp.headers.get(
                "Content-Type", "application/octet-stream"
            ),
        }

    @staticmethod
    def _b64(params: dict, key: str) -> bytes:
        try:
            return base64.b64decode(params[key], validate=True)
        except (ValueError, TypeError) as exc:
            raise ExecutionError(BAD_REQUEST, f"{key} is not valid base64: {exc}")

    # ── Capabilities ──────────────────────────────────────────────

    def _list_models(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        payload = http.get_json("/models", headers=headers)
        return {"models": payload.get("data", []) if isinstance(payload, dict) else []}

    def _chat_completion(self, params: dict, credentials: dict) -> dict:
        model = params.get("model")
        messages = params.get("messages")
        if not model or not messages:
            raise ExecutionError(BAD_REQUEST, "model and messages are required")

        body: dict = {"model": model, "messages": messages, "stream": False}
        for key in (
            "temperature",
            "max_tokens",
            "tools",
            "tool_choice",
            "response_format",
            "top_p",
            "max_completion_tokens",
            "reasoning_effort",
            "verbosity",
            "n",
            "stop",
            "seed",
            "presence_penalty",
            "frequency_penalty",
            "logprobs",
            "top_logprobs",
            "logit_bias",
            "parallel_tool_calls",
            "store",
            "metadata",
            "service_tier",
            "safety_identifier",
            "prompt_cache_key",
            "prompt_cache_retention",
            "modalities",
            "audio",
            "prediction",
            "web_search_options",
        ):
            if key in params and params[key] is not None:
                body[key] = params[key]

        http, headers = self._http(credentials, json_body=True)
        return http.post_json("/chat/completions", headers=headers, json=body)

    def _create_embedding(self, params: dict, credentials: dict) -> dict:
        model = params.get("model")
        input_value = params.get("input")
        if not model or input_value is None:
            raise ExecutionError(BAD_REQUEST, "model and input are required")

        body: dict = {"model": model, "input": input_value}
        if params.get("encoding_format"):
            body["encoding_format"] = params["encoding_format"]
        if params.get("dimensions"):
            body["dimensions"] = params["dimensions"]

        http, headers = self._http(credentials, json_body=True)
        return http.post_json("/embeddings", headers=headers, json=body)

    def _create_image(self, params: dict, credentials: dict) -> dict:
        prompt = params.get("prompt")
        if not prompt:
            raise ExecutionError(BAD_REQUEST, "prompt is required")

        body: dict = {"prompt": prompt}
        for key in ("model", "n", "size", "quality", "style", "response_format"):
            if key in params and params[key] is not None:
                body[key] = params[key]

        http, headers = self._http(credentials, json_body=True)
        return http.post_json("/images/generations", headers=headers, json=body)

    def _create_speech(self, params: dict, credentials: dict) -> dict:
        model = params.get("model")
        input_text = params.get("input")
        voice = params.get("voice")
        if not model or not input_text or not voice:
            raise ExecutionError(BAD_REQUEST, "model, input, and voice are required")

        body: dict = {"model": model, "input": input_text, "voice": voice}
        for key in ("response_format", "speed"):
            if key in params and params[key] is not None:
                body[key] = params[key]

        http, headers = self._http(credentials, json_body=True)
        resp = http.post("/audio/speech", headers=headers, json=body)
        return {
            "audio_base64": base64.b64encode(resp.content).decode("ascii"),
            "content_type": resp.headers.get("Content-Type", "audio/mpeg"),
        }

    def _create_transcription(self, params: dict, credentials: dict) -> dict:
        model = params.get("model")
        file_b64 = params.get("file_base64")
        filename = params.get("filename", "audio.mp3")
        if not model or not file_b64:
            raise ExecutionError(BAD_REQUEST, "model and file_base64 are required")

        try:
            file_bytes = base64.b64decode(file_b64)
        except (ValueError, TypeError) as exc:
            raise ExecutionError(BAD_REQUEST, f"file_base64 is not valid base64: {exc}")

        files = {"file": (filename, file_bytes)}
        data = {"model": model}
        for key in ("language", "prompt", "response_format", "temperature"):
            if key in params and params[key] is not None:
                data[key] = str(params[key])

        # Multipart upload — do not set Content-Type; let requests set the boundary.
        http, headers = self._http(credentials)
        resp = http.post(
            "/audio/transcriptions", headers=headers, files=files, data=data
        )
        content_type = resp.headers.get("Content-Type", "")
        if "application/json" in content_type:
            return resp.json()
        return {"text": resp.text}

    def _moderation(self, params: dict, credentials: dict) -> dict:
        input_value = params.get("input")
        if input_value is None:
            raise ExecutionError(BAD_REQUEST, "input is required")

        body: dict = {"input": input_value}
        if params.get("model"):
            body["model"] = params["model"]

        http, headers = self._http(credentials, json_body=True)
        return http.post_json("/moderations", headers=headers, json=body)

    def _list_files(self, params: dict, credentials: dict) -> dict:
        query: dict = {}
        if params.get("purpose"):
            query["purpose"] = params["purpose"]
        if params.get("limit") is not None:
            query["limit"] = int(params["limit"])
        if params.get("after"):
            query["after"] = params["after"]
        if params.get("order"):
            query["order"] = params["order"]

        http, headers = self._http(credentials)
        payload = http.get_json("/files", headers=headers, params=query or None)
        return {
            "files": payload.get("data", []) if isinstance(payload, dict) else [],
            "has_more": payload.get("has_more", False)
            if isinstance(payload, dict)
            else False,
        }

    def _upload_file(self, params: dict, credentials: dict) -> dict:
        purpose = params.get("purpose")
        file_b64 = params.get("file_base64")
        filename = params.get("filename")
        if not purpose or not file_b64 or not filename:
            raise ExecutionError(
                BAD_REQUEST, "purpose, file_base64, and filename are required"
            )

        try:
            file_bytes = base64.b64decode(file_b64)
        except (ValueError, TypeError) as exc:
            raise ExecutionError(BAD_REQUEST, f"file_base64 is not valid base64: {exc}")

        files = {"file": (filename, file_bytes)}
        data = {"purpose": purpose}
        for key, value in (params.get("expires_after") or {}).items():
            data[f"expires_after[{key}]"] = str(value)

        # Multipart upload — do not set Content-Type; let requests set the boundary.
        http, headers = self._http(credentials)
        return http.post_json("/files", headers=headers, files=files, data=data)

    def _get_file(self, params: dict, credentials: dict) -> dict:
        file_id = self._seg(params, "file_id")
        http, headers = self._http(credentials)
        return http.get_json(f"/files/{file_id}", headers=headers)

    def _delete_file(self, params: dict, credentials: dict) -> dict:
        file_id = self._seg(params, "file_id")
        http, headers = self._http(credentials)
        return http.delete(f"/files/{file_id}", headers=headers).json()

    def _create_batch(self, params: dict, credentials: dict) -> dict:
        input_file_id = params.get("input_file_id")
        endpoint = params.get("endpoint")
        if not input_file_id or not endpoint:
            raise ExecutionError(BAD_REQUEST, "input_file_id and endpoint are required")

        body: dict = {
            "input_file_id": input_file_id,
            "endpoint": endpoint,
            "completion_window": params.get("completion_window", "24h"),
        }
        if params.get("metadata") is not None:
            body["metadata"] = params["metadata"]

        http, headers = self._http(credentials, json_body=True)
        return http.post_json("/batches", headers=headers, json=body)

    def _get_batch(self, params: dict, credentials: dict) -> dict:
        batch_id = self._seg(params, "batch_id")
        http, headers = self._http(credentials)
        return http.get_json(f"/batches/{batch_id}", headers=headers)

    def _list_batches(self, params: dict, credentials: dict) -> dict:
        query: dict = {}
        if params.get("limit") is not None:
            query["limit"] = int(params["limit"])
        if params.get("after"):
            query["after"] = params["after"]
        http, headers = self._http(credentials)
        payload = http.get_json("/batches", headers=headers, params=query or None)
        return {
            "batches": payload.get("data", []) if isinstance(payload, dict) else [],
            "has_more": payload.get("has_more", False)
            if isinstance(payload, dict)
            else False,
        }

    def _cancel_batch(self, params: dict, credentials: dict) -> dict:
        batch_id = self._seg(params, "batch_id")
        http, headers = self._http(credentials, json_body=True)
        return http.post_json(f"/batches/{batch_id}/cancel", headers=headers, json={})

    # ── Responses ─────────────────────────────────────────────────

    def _create_response(self, params: dict, credentials: dict) -> dict:
        if not params.get("model") and not params.get("prompt"):
            raise ExecutionError(BAD_REQUEST, "model or prompt is required")
        body = self._pick(params, _RESPONSE_FIELDS)
        body["stream"] = False
        http, headers = self._http(credentials, json_body=True)
        return self._scrub_response(
            http.post_json("/responses", headers=headers, json=body)
        )

    def _get_response(self, params: dict, credentials: dict) -> dict:
        response_id = self._seg(params, "response_id")
        http, headers = self._http(credentials)
        payload = http.get_json(
            f"/responses/{response_id}",
            headers=headers,
            params=self._page_query(params, ("include",)),
        )
        return self._scrub_response(payload)

    def _delete_response(self, params: dict, credentials: dict) -> dict:
        response_id = self._seg(params, "response_id")
        http, headers = self._http(credentials)
        return http.delete(f"/responses/{response_id}", headers=headers).json()

    def _cancel_response(self, params: dict, credentials: dict) -> dict:
        response_id = self._seg(params, "response_id")
        http, headers = self._http(credentials, json_body=True)
        return self._scrub_response(
            http.post_json(f"/responses/{response_id}/cancel", headers=headers, json={})
        )

    def _list_response_input_items(self, params: dict, credentials: dict) -> dict:
        response_id = self._seg(params, "response_id")
        http, headers = self._http(credentials)
        payload = http.get_json(
            f"/responses/{response_id}/input_items",
            headers=headers,
            params=self._page_query(params, ("limit", "after", "order", "include")),
        )
        return self._listing(payload, "items")

    def _count_input_tokens(self, params: dict, credentials: dict) -> dict:
        body = self._pick(
            params,
            (
                "model",
                "input",
                "instructions",
                "previous_response_id",
                "conversation",
                "tools",
                "tool_choice",
                "parallel_tool_calls",
                "text",
                "reasoning",
                "truncation",
            ),
        )
        if not body:
            raise ExecutionError(BAD_REQUEST, "at least one input field is required")
        http, headers = self._http(credentials, json_body=True)
        return http.post_json("/responses/input_tokens", headers=headers, json=body)

    def _compact_response(self, params: dict, credentials: dict) -> dict:
        self._require(params, "model")
        body = self._pick(
            params,
            (
                "model",
                "input",
                "previous_response_id",
                "instructions",
                "prompt_cache_key",
                "prompt_cache_retention",
                "service_tier",
            ),
        )
        http, headers = self._http(credentials, json_body=True)
        return http.post_json("/responses/compact", headers=headers, json=body)

    # ── Conversations ─────────────────────────────────────────────

    def _create_conversation(self, params: dict, credentials: dict) -> dict:
        body = self._pick(params, ("items", "metadata"))
        http, headers = self._http(credentials, json_body=True)
        return http.post_json("/conversations", headers=headers, json=body)

    def _get_conversation(self, params: dict, credentials: dict) -> dict:
        conversation_id = self._seg(params, "conversation_id")
        http, headers = self._http(credentials)
        return http.get_json(f"/conversations/{conversation_id}", headers=headers)

    def _update_conversation(self, params: dict, credentials: dict) -> dict:
        conversation_id = self._seg(params, "conversation_id")
        self._require(params, "metadata")
        http, headers = self._http(credentials, json_body=True)
        return http.post_json(
            f"/conversations/{conversation_id}",
            headers=headers,
            json={"metadata": params["metadata"]},
        )

    def _delete_conversation(self, params: dict, credentials: dict) -> dict:
        conversation_id = self._seg(params, "conversation_id")
        http, headers = self._http(credentials)
        return http.delete(f"/conversations/{conversation_id}", headers=headers).json()

    def _create_conversation_items(self, params: dict, credentials: dict) -> dict:
        conversation_id = self._seg(params, "conversation_id")
        self._require(params, "items")
        http, headers = self._http(credentials, json_body=True)
        payload = http.post_json(
            f"/conversations/{conversation_id}/items",
            headers=headers,
            json={"items": params["items"]},
            params=self._page_query(params, ("include",)),
        )
        return self._listing(payload, "items")

    def _list_conversation_items(self, params: dict, credentials: dict) -> dict:
        conversation_id = self._seg(params, "conversation_id")
        http, headers = self._http(credentials)
        payload = http.get_json(
            f"/conversations/{conversation_id}/items",
            headers=headers,
            params=self._page_query(params, ("limit", "after", "order", "include")),
        )
        return self._listing(payload, "items")

    def _get_conversation_item(self, params: dict, credentials: dict) -> dict:
        conversation_id = self._seg(params, "conversation_id")
        item_id = self._seg(params, "item_id")
        http, headers = self._http(credentials)
        return http.get_json(
            f"/conversations/{conversation_id}/items/{item_id}",
            headers=headers,
            params=self._page_query(params, ("include",)),
        )

    def _delete_conversation_item(self, params: dict, credentials: dict) -> dict:
        conversation_id = self._seg(params, "conversation_id")
        item_id = self._seg(params, "item_id")
        http, headers = self._http(credentials)
        return http.delete(
            f"/conversations/{conversation_id}/items/{item_id}", headers=headers
        ).json()

    # ── Stored chat completions, legacy completions, models ──────

    def _list_chat_completions(self, params: dict, credentials: dict) -> dict:
        query = self._page_query(params, ("model", "limit", "after", "order")) or {}
        for key, value in (params.get("metadata") or {}).items():
            query[f"metadata[{key}]"] = value
        http, headers = self._http(credentials)
        payload = http.get_json(
            "/chat/completions", headers=headers, params=query or None
        )
        return self._listing(payload, "chat_completions")

    def _get_chat_completion(self, params: dict, credentials: dict) -> dict:
        completion_id = self._seg(params, "completion_id")
        http, headers = self._http(credentials)
        return http.get_json(f"/chat/completions/{completion_id}", headers=headers)

    def _update_chat_completion(self, params: dict, credentials: dict) -> dict:
        completion_id = self._seg(params, "completion_id")
        self._require(params, "metadata")
        http, headers = self._http(credentials, json_body=True)
        return http.post_json(
            f"/chat/completions/{completion_id}",
            headers=headers,
            json={"metadata": params["metadata"]},
        )

    def _delete_chat_completion(self, params: dict, credentials: dict) -> dict:
        completion_id = self._seg(params, "completion_id")
        http, headers = self._http(credentials)
        return http.delete(f"/chat/completions/{completion_id}", headers=headers).json()

    def _list_chat_completion_messages(self, params: dict, credentials: dict) -> dict:
        completion_id = self._seg(params, "completion_id")
        http, headers = self._http(credentials)
        payload = http.get_json(
            f"/chat/completions/{completion_id}/messages",
            headers=headers,
            params=self._page_query(params),
        )
        return self._listing(payload, "messages")

    def _create_completion(self, params: dict, credentials: dict) -> dict:
        self._require(params, "model", "prompt")
        body = self._pick(
            params,
            (
                "model",
                "prompt",
                "suffix",
                "max_tokens",
                "temperature",
                "top_p",
                "n",
                "stop",
                "presence_penalty",
                "frequency_penalty",
                "logprobs",
                "echo",
                "best_of",
                "seed",
                "logit_bias",
                "user",
            ),
        )
        body["stream"] = False
        http, headers = self._http(credentials, json_body=True)
        return http.post_json("/completions", headers=headers, json=body)

    def _get_model(self, params: dict, credentials: dict) -> dict:
        model = self._seg(params, "model")
        http, headers = self._http(credentials)
        return http.get_json(f"/models/{model}", headers=headers)

    def _delete_model(self, params: dict, credentials: dict) -> dict:
        model = self._seg(params, "model")
        http, headers = self._http(credentials)
        return http.delete(f"/models/{model}", headers=headers).json()

    # ── File content, uploads, image edits ───────────────────────

    def _download_file_content(self, params: dict, credentials: dict) -> dict:
        file_id = self._seg(params, "file_id")
        http, headers = self._http(credentials)
        return self._download(http.get(f"/files/{file_id}/content", headers=headers))

    def _create_upload(self, params: dict, credentials: dict) -> dict:
        self._require(params, "filename", "purpose", "bytes", "mime_type")
        body = self._pick(
            params, ("filename", "purpose", "bytes", "mime_type", "expires_after")
        )
        body["bytes"] = int(body["bytes"])
        http, headers = self._http(credentials, json_body=True)
        return http.post_json("/uploads", headers=headers, json=body)

    def _add_upload_part(self, params: dict, credentials: dict) -> dict:
        upload_id = self._seg(params, "upload_id")
        self._require(params, "data_base64")
        files = {"data": ("part", self._b64(params, "data_base64"))}
        http, headers = self._http(credentials)
        return http.post_json(
            f"/uploads/{upload_id}/parts", headers=headers, files=files
        )

    def _complete_upload(self, params: dict, credentials: dict) -> dict:
        upload_id = self._seg(params, "upload_id")
        self._require(params, "part_ids")
        body = self._pick(params, ("part_ids", "md5"))
        http, headers = self._http(credentials, json_body=True)
        return http.post_json(
            f"/uploads/{upload_id}/complete", headers=headers, json=body
        )

    def _cancel_upload(self, params: dict, credentials: dict) -> dict:
        upload_id = self._seg(params, "upload_id")
        http, headers = self._http(credentials, json_body=True)
        return http.post_json(f"/uploads/{upload_id}/cancel", headers=headers, json={})

    def _edit_image(self, params: dict, credentials: dict) -> dict:
        self._require(params, "prompt", "images")
        body = self._pick(
            params,
            (
                "model",
                "prompt",
                "images",
                "mask",
                "n",
                "size",
                "quality",
                "background",
                "input_fidelity",
                "output_format",
                "output_compression",
                "moderation",
                "safety_identifier",
            ),
        )
        http, headers = self._http(credentials, json_body=True)
        return http.post_json("/images/edits", headers=headers, json=body)

    # ── Vector stores ─────────────────────────────────────────────

    def _list_vector_stores(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        payload = http.get_json(
            "/vector_stores",
            headers=headers,
            params=self._page_query(params, ("limit", "after", "before", "order")),
        )
        return self._listing(payload, "vector_stores")

    def _create_vector_store(self, params: dict, credentials: dict) -> dict:
        body = self._pick(
            params,
            (
                "name",
                "description",
                "file_ids",
                "expires_after",
                "chunking_strategy",
                "metadata",
            ),
        )
        http, headers = self._http(credentials, json_body=True)
        return http.post_json("/vector_stores", headers=headers, json=body)

    def _get_vector_store(self, params: dict, credentials: dict) -> dict:
        store_id = self._seg(params, "vector_store_id")
        http, headers = self._http(credentials)
        return http.get_json(f"/vector_stores/{store_id}", headers=headers)

    def _update_vector_store(self, params: dict, credentials: dict) -> dict:
        store_id = self._seg(params, "vector_store_id")
        body = self._pick(params, ("name", "expires_after", "metadata"))
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "name, expires_after, or metadata is required"
            )
        http, headers = self._http(credentials, json_body=True)
        return http.post_json(f"/vector_stores/{store_id}", headers=headers, json=body)

    def _delete_vector_store(self, params: dict, credentials: dict) -> dict:
        store_id = self._seg(params, "vector_store_id")
        http, headers = self._http(credentials)
        return http.delete(f"/vector_stores/{store_id}", headers=headers).json()

    def _search_vector_store(self, params: dict, credentials: dict) -> dict:
        store_id = self._seg(params, "vector_store_id")
        self._require(params, "query")
        body = self._pick(
            params,
            ("query", "max_num_results", "filters", "ranking_options", "rewrite_query"),
        )
        http, headers = self._http(credentials, json_body=True)
        payload = http.post_json(
            f"/vector_stores/{store_id}/search", headers=headers, json=body
        )
        return self._listing(payload, "results")

    def _list_vector_store_files(self, params: dict, credentials: dict) -> dict:
        store_id = self._seg(params, "vector_store_id")
        http, headers = self._http(credentials)
        payload = http.get_json(
            f"/vector_stores/{store_id}/files",
            headers=headers,
            params=self._page_query(
                params, ("limit", "after", "before", "order", "filter")
            ),
        )
        return self._listing(payload, "files")

    def _create_vector_store_file(self, params: dict, credentials: dict) -> dict:
        store_id = self._seg(params, "vector_store_id")
        self._require(params, "file_id")
        body = self._pick(params, ("file_id", "chunking_strategy", "attributes"))
        http, headers = self._http(credentials, json_body=True)
        return http.post_json(
            f"/vector_stores/{store_id}/files", headers=headers, json=body
        )

    def _get_vector_store_file(self, params: dict, credentials: dict) -> dict:
        store_id = self._seg(params, "vector_store_id")
        file_id = self._seg(params, "file_id")
        http, headers = self._http(credentials)
        return http.get_json(
            f"/vector_stores/{store_id}/files/{file_id}", headers=headers
        )

    def _update_vector_store_file(self, params: dict, credentials: dict) -> dict:
        store_id = self._seg(params, "vector_store_id")
        file_id = self._seg(params, "file_id")
        if params.get("attributes") is None:
            raise ExecutionError(BAD_REQUEST, "attributes is required")
        http, headers = self._http(credentials, json_body=True)
        return http.post_json(
            f"/vector_stores/{store_id}/files/{file_id}",
            headers=headers,
            json={"attributes": params["attributes"]},
        )

    def _delete_vector_store_file(self, params: dict, credentials: dict) -> dict:
        store_id = self._seg(params, "vector_store_id")
        file_id = self._seg(params, "file_id")
        http, headers = self._http(credentials)
        return http.delete(
            f"/vector_stores/{store_id}/files/{file_id}", headers=headers
        ).json()

    def _get_vector_store_file_content(self, params: dict, credentials: dict) -> dict:
        store_id = self._seg(params, "vector_store_id")
        file_id = self._seg(params, "file_id")
        http, headers = self._http(credentials)
        payload = http.get_json(
            f"/vector_stores/{store_id}/files/{file_id}/content", headers=headers
        )
        return self._listing(payload, "content")

    def _create_vector_store_file_batch(self, params: dict, credentials: dict) -> dict:
        store_id = self._seg(params, "vector_store_id")
        if not params.get("file_ids") and not params.get("files"):
            raise ExecutionError(BAD_REQUEST, "file_ids or files is required")
        body = self._pick(
            params, ("file_ids", "files", "chunking_strategy", "attributes")
        )
        http, headers = self._http(credentials, json_body=True)
        return http.post_json(
            f"/vector_stores/{store_id}/file_batches", headers=headers, json=body
        )

    def _get_vector_store_file_batch(self, params: dict, credentials: dict) -> dict:
        store_id = self._seg(params, "vector_store_id")
        batch_id = self._seg(params, "batch_id")
        http, headers = self._http(credentials)
        return http.get_json(
            f"/vector_stores/{store_id}/file_batches/{batch_id}", headers=headers
        )

    def _cancel_vector_store_file_batch(self, params: dict, credentials: dict) -> dict:
        store_id = self._seg(params, "vector_store_id")
        batch_id = self._seg(params, "batch_id")
        http, headers = self._http(credentials, json_body=True)
        return http.post_json(
            f"/vector_stores/{store_id}/file_batches/{batch_id}/cancel",
            headers=headers,
            json={},
        )

    def _list_vector_store_file_batch_files(
        self, params: dict, credentials: dict
    ) -> dict:
        store_id = self._seg(params, "vector_store_id")
        batch_id = self._seg(params, "batch_id")
        http, headers = self._http(credentials)
        payload = http.get_json(
            f"/vector_stores/{store_id}/file_batches/{batch_id}/files",
            headers=headers,
            params=self._page_query(
                params, ("limit", "after", "before", "order", "filter")
            ),
        )
        return self._listing(payload, "files")

    # ── Fine-tuning ───────────────────────────────────────────────

    def _create_fine_tuning_job(self, params: dict, credentials: dict) -> dict:
        self._require(params, "model", "training_file")
        body = self._pick(
            params,
            (
                "model",
                "training_file",
                "validation_file",
                "suffix",
                "seed",
                "method",
                "hyperparameters",
                "integrations",
                "metadata",
            ),
        )
        http, headers = self._http(credentials, json_body=True)
        return http.post_json("/fine_tuning/jobs", headers=headers, json=body)

    def _list_fine_tuning_jobs(self, params: dict, credentials: dict) -> dict:
        query = self._page_query(params, ("limit", "after")) or {}
        for key, value in (params.get("metadata") or {}).items():
            query[f"metadata[{key}]"] = value
        http, headers = self._http(credentials)
        payload = http.get_json(
            "/fine_tuning/jobs", headers=headers, params=query or None
        )
        return self._listing(payload, "jobs")

    def _get_fine_tuning_job(self, params: dict, credentials: dict) -> dict:
        job_id = self._seg(params, "fine_tuning_job_id")
        http, headers = self._http(credentials)
        return http.get_json(f"/fine_tuning/jobs/{job_id}", headers=headers)

    def _fine_tuning_action(self, params: dict, credentials: dict, action: str):
        job_id = self._seg(params, "fine_tuning_job_id")
        http, headers = self._http(credentials, json_body=True)
        return http.post_json(
            f"/fine_tuning/jobs/{job_id}/{action}", headers=headers, json={}
        )

    def _cancel_fine_tuning_job(self, params: dict, credentials: dict) -> dict:
        return self._fine_tuning_action(params, credentials, "cancel")

    def _pause_fine_tuning_job(self, params: dict, credentials: dict) -> dict:
        return self._fine_tuning_action(params, credentials, "pause")

    def _resume_fine_tuning_job(self, params: dict, credentials: dict) -> dict:
        return self._fine_tuning_action(params, credentials, "resume")

    def _list_fine_tuning_events(self, params: dict, credentials: dict) -> dict:
        job_id = self._seg(params, "fine_tuning_job_id")
        http, headers = self._http(credentials)
        payload = http.get_json(
            f"/fine_tuning/jobs/{job_id}/events",
            headers=headers,
            params=self._page_query(params, ("limit", "after")),
        )
        return self._listing(payload, "events")

    def _list_fine_tuning_checkpoints(self, params: dict, credentials: dict) -> dict:
        job_id = self._seg(params, "fine_tuning_job_id")
        http, headers = self._http(credentials)
        payload = http.get_json(
            f"/fine_tuning/jobs/{job_id}/checkpoints",
            headers=headers,
            params=self._page_query(params, ("limit", "after")),
        )
        return self._listing(payload, "checkpoints")

    def _run_grader(self, params: dict, credentials: dict) -> dict:
        self._require(params, "grader", "model_sample")
        body = self._pick(params, ("grader", "model_sample", "item"))
        http, headers = self._http(credentials, json_body=True)
        return http.post_json(
            "/fine_tuning/alpha/graders/run", headers=headers, json=body
        )

    def _validate_grader(self, params: dict, credentials: dict) -> dict:
        self._require(params, "grader")
        http, headers = self._http(credentials, json_body=True)
        return http.post_json(
            "/fine_tuning/alpha/graders/validate",
            headers=headers,
            json={"grader": params["grader"]},
        )

    # ── Evals ─────────────────────────────────────────────────────

    def _list_evals(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        payload = http.get_json(
            "/evals",
            headers=headers,
            params=self._page_query(params, ("limit", "after", "order", "order_by")),
        )
        return self._listing(payload, "evals")

    def _create_eval(self, params: dict, credentials: dict) -> dict:
        self._require(params, "data_source_config", "testing_criteria")
        body = self._pick(
            params, ("name", "data_source_config", "testing_criteria", "metadata")
        )
        http, headers = self._http(credentials, json_body=True)
        return http.post_json("/evals", headers=headers, json=body)

    def _get_eval(self, params: dict, credentials: dict) -> dict:
        eval_id = self._seg(params, "eval_id")
        http, headers = self._http(credentials)
        return http.get_json(f"/evals/{eval_id}", headers=headers)

    def _update_eval(self, params: dict, credentials: dict) -> dict:
        eval_id = self._seg(params, "eval_id")
        body = self._pick(params, ("name", "metadata"))
        if not body:
            raise ExecutionError(BAD_REQUEST, "name or metadata is required")
        http, headers = self._http(credentials, json_body=True)
        return http.post_json(f"/evals/{eval_id}", headers=headers, json=body)

    def _delete_eval(self, params: dict, credentials: dict) -> dict:
        eval_id = self._seg(params, "eval_id")
        http, headers = self._http(credentials)
        return http.delete(f"/evals/{eval_id}", headers=headers).json()

    def _list_eval_runs(self, params: dict, credentials: dict) -> dict:
        eval_id = self._seg(params, "eval_id")
        http, headers = self._http(credentials)
        payload = http.get_json(
            f"/evals/{eval_id}/runs",
            headers=headers,
            params=self._page_query(params, ("limit", "after", "order", "status")),
        )
        return self._listing(payload, "runs")

    def _create_eval_run(self, params: dict, credentials: dict) -> dict:
        eval_id = self._seg(params, "eval_id")
        self._require(params, "data_source")
        body = self._pick(params, ("name", "data_source", "metadata"))
        http, headers = self._http(credentials, json_body=True)
        return http.post_json(f"/evals/{eval_id}/runs", headers=headers, json=body)

    def _get_eval_run(self, params: dict, credentials: dict) -> dict:
        eval_id = self._seg(params, "eval_id")
        run_id = self._seg(params, "run_id")
        http, headers = self._http(credentials)
        return http.get_json(f"/evals/{eval_id}/runs/{run_id}", headers=headers)

    def _cancel_eval_run(self, params: dict, credentials: dict) -> dict:
        eval_id = self._seg(params, "eval_id")
        run_id = self._seg(params, "run_id")
        http, headers = self._http(credentials, json_body=True)
        return http.post_json(
            f"/evals/{eval_id}/runs/{run_id}/cancel", headers=headers, json={}
        )

    def _delete_eval_run(self, params: dict, credentials: dict) -> dict:
        eval_id = self._seg(params, "eval_id")
        run_id = self._seg(params, "run_id")
        http, headers = self._http(credentials)
        return http.delete(f"/evals/{eval_id}/runs/{run_id}", headers=headers).json()

    def _list_eval_run_output_items(self, params: dict, credentials: dict) -> dict:
        eval_id = self._seg(params, "eval_id")
        run_id = self._seg(params, "run_id")
        http, headers = self._http(credentials)
        payload = http.get_json(
            f"/evals/{eval_id}/runs/{run_id}/output_items",
            headers=headers,
            params=self._page_query(params, ("limit", "after", "order", "status")),
        )
        return self._listing(payload, "output_items")

    def _get_eval_run_output_item(self, params: dict, credentials: dict) -> dict:
        eval_id = self._seg(params, "eval_id")
        run_id = self._seg(params, "run_id")
        item_id = self._seg(params, "output_item_id")
        http, headers = self._http(credentials)
        return http.get_json(
            f"/evals/{eval_id}/runs/{run_id}/output_items/{item_id}", headers=headers
        )

    # ── Containers ────────────────────────────────────────────────

    def _list_containers(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        payload = http.get_json(
            "/containers",
            headers=headers,
            params=self._page_query(params, ("limit", "after", "order", "name")),
        )
        return self._listing(payload, "containers")

    def _create_container(self, params: dict, credentials: dict) -> dict:
        self._require(params, "name")
        body = self._pick(
            params,
            (
                "name",
                "file_ids",
                "expires_after",
                "memory_limit",
                "skills",
                "network_policy",
            ),
        )
        http, headers = self._http(credentials, json_body=True)
        return http.post_json("/containers", headers=headers, json=body)

    def _get_container(self, params: dict, credentials: dict) -> dict:
        container_id = self._seg(params, "container_id")
        http, headers = self._http(credentials)
        return http.get_json(f"/containers/{container_id}", headers=headers)

    def _delete_container(self, params: dict, credentials: dict) -> dict:
        container_id = self._seg(params, "container_id")
        http, headers = self._http(credentials)
        resp = http.delete(f"/containers/{container_id}", headers=headers)
        return resp.json() if resp.content else {"id": container_id, "deleted": True}

    def _list_container_files(self, params: dict, credentials: dict) -> dict:
        container_id = self._seg(params, "container_id")
        http, headers = self._http(credentials)
        payload = http.get_json(
            f"/containers/{container_id}/files",
            headers=headers,
            params=self._page_query(params),
        )
        return self._listing(payload, "files")

    def _create_container_file(self, params: dict, credentials: dict) -> dict:
        container_id = self._seg(params, "container_id")
        path = f"/containers/{container_id}/files"
        if params.get("file_id"):
            http, headers = self._http(credentials, json_body=True)
            return http.post_json(
                path, headers=headers, json={"file_id": params["file_id"]}
            )
        self._require(params, "file_base64", "filename")
        files = {"file": (params["filename"], self._b64(params, "file_base64"))}
        http, headers = self._http(credentials)
        return http.post_json(path, headers=headers, files=files)

    def _get_container_file(self, params: dict, credentials: dict) -> dict:
        container_id = self._seg(params, "container_id")
        file_id = self._seg(params, "file_id")
        http, headers = self._http(credentials)
        return http.get_json(
            f"/containers/{container_id}/files/{file_id}", headers=headers
        )

    def _delete_container_file(self, params: dict, credentials: dict) -> dict:
        container_id = self._seg(params, "container_id")
        file_id = self._seg(params, "file_id")
        http, headers = self._http(credentials)
        resp = http.delete(
            f"/containers/{container_id}/files/{file_id}", headers=headers
        )
        return resp.json() if resp.content else {"id": file_id, "deleted": True}

    def _download_container_file_content(self, params: dict, credentials: dict) -> dict:
        container_id = self._seg(params, "container_id")
        file_id = self._seg(params, "file_id")
        http, headers = self._http(credentials)
        return self._download(
            http.get(
                f"/containers/{container_id}/files/{file_id}/content", headers=headers
            )
        )

    # ── Skills ────────────────────────────────────────────────────

    def _skill_files(self, params: dict) -> list:
        if params.get("zip_base64"):
            name = params.get("filename") or "skill.zip"
            return [("files", (name, self._b64(params, "zip_base64")))]
        entries = params.get("files") or []
        if not entries:
            raise ExecutionError(BAD_REQUEST, "zip_base64 or files is required")
        files = []
        for entry in entries:
            if not isinstance(entry, dict) or not entry.get("path"):
                raise ExecutionError(BAD_REQUEST, "each file needs path")
            files.append(
                ("files[]", (entry["path"], self._b64(entry, "content_base64")))
            )
        return files

    def _list_skills(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        payload = http.get_json(
            "/skills", headers=headers, params=self._page_query(params)
        )
        return self._listing(payload, "skills")

    def _create_skill(self, params: dict, credentials: dict) -> dict:
        files = self._skill_files(params)
        http, headers = self._http(credentials)
        return http.post_json("/skills", headers=headers, files=files)

    def _get_skill(self, params: dict, credentials: dict) -> dict:
        skill_id = self._seg(params, "skill_id")
        http, headers = self._http(credentials)
        return http.get_json(f"/skills/{skill_id}", headers=headers)

    def _update_skill(self, params: dict, credentials: dict) -> dict:
        skill_id = self._seg(params, "skill_id")
        self._require(params, "default_version")
        http, headers = self._http(credentials, json_body=True)
        return http.post_json(
            f"/skills/{skill_id}",
            headers=headers,
            json={"default_version": str(params["default_version"])},
        )

    def _delete_skill(self, params: dict, credentials: dict) -> dict:
        skill_id = self._seg(params, "skill_id")
        http, headers = self._http(credentials)
        return http.delete(f"/skills/{skill_id}", headers=headers).json()

    def _download_skill_content(self, params: dict, credentials: dict) -> dict:
        skill_id = self._seg(params, "skill_id")
        http, headers = self._http(credentials)
        return self._download(http.get(f"/skills/{skill_id}/content", headers=headers))

    def _create_skill_version(self, params: dict, credentials: dict) -> dict:
        skill_id = self._seg(params, "skill_id")
        files = self._skill_files(params)
        data = {}
        if params.get("default") is not None:
            data["default"] = "true" if params["default"] else "false"
        http, headers = self._http(credentials)
        return http.post_json(
            f"/skills/{skill_id}/versions",
            headers=headers,
            files=files,
            data=data or None,
        )

    def _list_skill_versions(self, params: dict, credentials: dict) -> dict:
        skill_id = self._seg(params, "skill_id")
        http, headers = self._http(credentials)
        payload = http.get_json(
            f"/skills/{skill_id}/versions",
            headers=headers,
            params=self._page_query(params),
        )
        return self._listing(payload, "versions")

    def _get_skill_version(self, params: dict, credentials: dict) -> dict:
        skill_id = self._seg(params, "skill_id")
        version = self._seg(params, "version")
        http, headers = self._http(credentials)
        return http.get_json(f"/skills/{skill_id}/versions/{version}", headers=headers)

    def _delete_skill_version(self, params: dict, credentials: dict) -> dict:
        skill_id = self._seg(params, "skill_id")
        version = self._seg(params, "version")
        http, headers = self._http(credentials)
        return http.delete(
            f"/skills/{skill_id}/versions/{version}", headers=headers
        ).json()

    def _download_skill_version_content(self, params: dict, credentials: dict) -> dict:
        skill_id = self._seg(params, "skill_id")
        version = self._seg(params, "version")
        http, headers = self._http(credentials)
        return self._download(
            http.get(f"/skills/{skill_id}/versions/{version}/content", headers=headers)
        )

    # ── ChatKit ───────────────────────────────────────────────────

    def _chatkit_http(self, credentials: dict, json_body: bool = False):
        http, headers = self._http(credentials, json_body=json_body)
        headers["OpenAI-Beta"] = "chatkit_beta=v1"
        return http, headers

    def _list_chatkit_threads(self, params: dict, credentials: dict) -> dict:
        http, headers = self._chatkit_http(credentials)
        payload = http.get_json(
            "/chatkit/threads",
            headers=headers,
            params=self._page_query(
                params, ("limit", "after", "before", "order", "user")
            ),
        )
        return self._listing(payload, "threads")

    def _get_chatkit_thread(self, params: dict, credentials: dict) -> dict:
        thread_id = self._seg(params, "thread_id")
        http, headers = self._chatkit_http(credentials)
        return http.get_json(f"/chatkit/threads/{thread_id}", headers=headers)

    def _delete_chatkit_thread(self, params: dict, credentials: dict) -> dict:
        thread_id = self._seg(params, "thread_id")
        http, headers = self._chatkit_http(credentials)
        return http.delete(f"/chatkit/threads/{thread_id}", headers=headers).json()

    def _list_chatkit_thread_items(self, params: dict, credentials: dict) -> dict:
        thread_id = self._seg(params, "thread_id")
        http, headers = self._chatkit_http(credentials)
        payload = http.get_json(
            f"/chatkit/threads/{thread_id}/items",
            headers=headers,
            params=self._page_query(params, ("limit", "after", "before", "order")),
        )
        return self._listing(payload, "items")

    def _cancel_chatkit_session(self, params: dict, credentials: dict) -> dict:
        session_id = self._seg(params, "session_id")
        http, headers = self._chatkit_http(credentials, json_body=True)
        payload = http.post_json(
            f"/chatkit/sessions/{session_id}/cancel", headers=headers, json={}
        )
        # client_secret is the ephemeral ChatKit session credential.
        return scrub.drop(payload, ["client_secret"])

    # ── Webhook endpoints ─────────────────────────────────────────

    def _list_webhook_endpoints(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        payload = http.get_json(
            "/webhook_endpoints",
            headers=headers,
            params=self._page_query(params, ("limit", "after")),
        )
        return self._listing(payload, "webhook_endpoints")

    def _create_webhook_endpoint(self, params: dict, credentials: dict) -> dict:
        self._require(params, "name", "url", "event_types")
        body = self._pick(params, ("name", "url", "event_types"))
        http, headers = self._http(credentials, json_body=True)
        payload = http.post_json("/webhook_endpoints", headers=headers, json=body)
        # signing_secret verifies deliveries; only signing_secret_hint is kept.
        return scrub.drop(payload, ["signing_secret"])

    def _get_webhook_endpoint(self, params: dict, credentials: dict) -> dict:
        endpoint_id = self._seg(params, "webhook_endpoint_id")
        http, headers = self._http(credentials)
        return http.get_json(f"/webhook_endpoints/{endpoint_id}", headers=headers)

    def _update_webhook_endpoint(self, params: dict, credentials: dict) -> dict:
        endpoint_id = self._seg(params, "webhook_endpoint_id")
        body = self._pick(params, ("name", "url", "event_types"))
        if not body:
            raise ExecutionError(BAD_REQUEST, "name, url, or event_types is required")
        http, headers = self._http(credentials, json_body=True)
        return http.post_json(
            f"/webhook_endpoints/{endpoint_id}", headers=headers, json=body
        )

    def _delete_webhook_endpoint(self, params: dict, credentials: dict) -> dict:
        endpoint_id = self._seg(params, "webhook_endpoint_id")
        http, headers = self._http(credentials)
        return http.delete(f"/webhook_endpoints/{endpoint_id}", headers=headers).json()

    def _rotate_webhook_endpoint_secret(self, params: dict, credentials: dict) -> dict:
        endpoint_id = self._seg(params, "webhook_endpoint_id")
        body = self._pick(params, ("keep_old_secret_active_for_24_hours",))
        http, headers = self._http(credentials, json_body=True)
        payload = http.post_json(
            f"/webhook_endpoints/{endpoint_id}/rotate_secret",
            headers=headers,
            json=body,
        )
        # signing_secret verifies deliveries; only signing_secret_hint is kept.
        return scrub.drop(payload, ["signing_secret"])

    def _test_webhook_endpoint(self, params: dict, credentials: dict) -> dict:
        endpoint_id = self._seg(params, "webhook_endpoint_id")
        self._require(params, "event_type")
        http, headers = self._http(credentials, json_body=True)
        return http.post_json(
            f"/webhook_endpoints/{endpoint_id}/test",
            headers=headers,
            json={"event_type": params["event_type"]},
        )

    def _list_webhook_event_types(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        payload = http.get_json("/webhook_event_types", headers=headers)
        return {
            "event_types": payload.get("data", []) if isinstance(payload, dict) else []
        }

    # ── Custom voices ─────────────────────────────────────────────

    def _list_voice_consents(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        payload = http.get_json(
            "/audio/voice_consents",
            headers=headers,
            params=self._page_query(params, ("limit", "after")),
        )
        return self._listing(payload, "voice_consents")

    def _create_voice_consent(self, params: dict, credentials: dict) -> dict:
        self._require(params, "name", "language", "recording_base64", "filename")
        files = {
            "recording": (params["filename"], self._b64(params, "recording_base64"))
        }
        data = {"name": params["name"], "language": params["language"]}
        http, headers = self._http(credentials)
        return http.post_json(
            "/audio/voice_consents", headers=headers, files=files, data=data
        )

    def _get_voice_consent(self, params: dict, credentials: dict) -> dict:
        consent_id = self._seg(params, "consent_id")
        http, headers = self._http(credentials)
        return http.get_json(f"/audio/voice_consents/{consent_id}", headers=headers)

    def _update_voice_consent(self, params: dict, credentials: dict) -> dict:
        consent_id = self._seg(params, "consent_id")
        self._require(params, "name")
        http, headers = self._http(credentials, json_body=True)
        return http.post_json(
            f"/audio/voice_consents/{consent_id}",
            headers=headers,
            json={"name": params["name"]},
        )

    def _delete_voice_consent(self, params: dict, credentials: dict) -> dict:
        consent_id = self._seg(params, "consent_id")
        http, headers = self._http(credentials)
        return http.delete(
            f"/audio/voice_consents/{consent_id}", headers=headers
        ).json()

    def _create_voice(self, params: dict, credentials: dict) -> dict:
        self._require(params, "name")
        if params.get("audio_sample_base64"):
            self._require(params, "consent", "filename")
            files = {
                "audio_sample": (
                    params["filename"],
                    self._b64(params, "audio_sample_base64"),
                )
            }
            data = {
                "type": "audio_sample",
                "name": params["name"],
                "consent": params["consent"],
            }
            http, headers = self._http(credentials)
            return http.post_json(
                "/audio/voices", headers=headers, files=files, data=data
            )
        self._require(params, "prompt")
        body = {"type": "prompt"}
        body.update(self._pick(params, ("name", "prompt", "script_hint", "model")))
        http, headers = self._http(credentials, json_body=True)
        return http.post_json("/audio/voices", headers=headers, json=body)

    def _delete_voice(self, params: dict, credentials: dict) -> dict:
        voice_id = self._seg(params, "voice_id")
        http, headers = self._http(credentials)
        return http.delete(f"/audio/voices/{voice_id}", headers=headers).json()

    # ── Decisions, provenance, safety ─────────────────────────────

    def _create_decision(self, params: dict, credentials: dict) -> dict:
        self._require(params, "model", "input", "questions")
        body = self._pick(
            params,
            (
                "model",
                "input",
                "questions",
                "safety_identifier",
                "prompt_cache_key",
                "prompt_cache_options",
            ),
        )
        http, headers = self._http(credentials, json_body=True)
        return http.post_json("/decisions", headers=headers, json=body)

    def _check_content_provenance(self, params: dict, credentials: dict) -> dict:
        self._require(params, "file_base64", "filename")
        files = {"file": (params["filename"], self._b64(params, "file_base64"))}
        http, headers = self._http(credentials)
        return http.post_json(
            "/content_provenance_checks", headers=headers, files=files
        )

    def _get_safety_case(self, params: dict, credentials: dict) -> dict:
        case_id = self._seg(params, "case_id")
        http, headers = self._http(credentials)
        return http.get_json(f"/safety/cases/{case_id}", headers=headers)

    def _get_safety_alert(self, params: dict, credentials: dict) -> dict:
        alert_id = self._seg(params, "alert_id")
        http, headers = self._http(credentials)
        return http.get_json(f"/safety/alerts/{alert_id}", headers=headers)

    # ── Vaults ────────────────────────────────────────────────────

    def _filtered_page_query(self, params: dict, keys) -> dict | None:
        query = self._page_query(params, keys) or {}
        for key, value in (params.get("metadata") or {}).items():
            query[f"metadata[{key}]"] = value
        return query or None

    @staticmethod
    def _scrub_credential(payload):
        if not isinstance(payload, dict) or not isinstance(payload.get("auth"), dict):
            return payload
        # Vault secrets are write-only upstream; drop them if ever echoed.
        auth = scrub.drop(
            payload["auth"],
            ["token", "access_token", "refresh_token", "client_secret", "value"],
        )
        return {**payload, "auth": auth}

    def _agents_http(self, credentials: dict, json_body: bool = False):
        http, headers = self._http(credentials, json_body=json_body)
        headers["OpenAI-Beta"] = "agents=v1"
        return http, headers

    def _list_vaults(self, params: dict, credentials: dict) -> dict:
        http, headers = self._agents_http(credentials)
        payload = http.get_json(
            "/vaults",
            headers=headers,
            params=self._filtered_page_query(
                params, ("limit", "after", "order", "status")
            ),
        )
        return self._listing(payload, "vaults")

    def _create_vault(self, params: dict, credentials: dict) -> dict:
        body = self._pick(params, ("name", "metadata"))
        http, headers = self._agents_http(credentials, json_body=True)
        return http.post_json("/vaults", headers=headers, json=body)

    def _get_vault(self, params: dict, credentials: dict) -> dict:
        vault_id = self._seg(params, "vault_id")
        http, headers = self._agents_http(credentials)
        return http.get_json(f"/vaults/{vault_id}", headers=headers)

    def _update_vault(self, params: dict, credentials: dict) -> dict:
        vault_id = self._seg(params, "vault_id")
        body = self._pick(params, ("name", "metadata"))
        if not body:
            raise ExecutionError(BAD_REQUEST, "name or metadata is required")
        http, headers = self._agents_http(credentials, json_body=True)
        return http.post_json(f"/vaults/{vault_id}", headers=headers, json=body)

    def _delete_vault(self, params: dict, credentials: dict) -> dict:
        vault_id = self._seg(params, "vault_id")
        http, headers = self._agents_http(credentials)
        return http.delete(f"/vaults/{vault_id}", headers=headers).json()

    def _list_vault_credentials(self, params: dict, credentials: dict) -> dict:
        vault_id = self._seg(params, "vault_id")
        http, headers = self._agents_http(credentials)
        payload = http.get_json(
            f"/vaults/{vault_id}/credentials",
            headers=headers,
            params=self._filtered_page_query(
                params, ("limit", "after", "order", "status")
            ),
        )
        listing = self._listing(payload, "credentials")
        listing["credentials"] = [
            self._scrub_credential(c) for c in listing["credentials"]
        ]
        return listing

    def _create_vault_credential(self, params: dict, credentials: dict) -> dict:
        vault_id = self._seg(params, "vault_id")
        self._require(params, "name", "auth")
        body = self._pick(params, ("name", "auth", "metadata"))
        http, headers = self._agents_http(credentials, json_body=True)
        return self._scrub_credential(
            http.post_json(
                f"/vaults/{vault_id}/credentials", headers=headers, json=body
            )
        )

    def _get_vault_credential(self, params: dict, credentials: dict) -> dict:
        vault_id = self._seg(params, "vault_id")
        credential_id = self._seg(params, "credential_id")
        http, headers = self._agents_http(credentials)
        return self._scrub_credential(
            http.get_json(
                f"/vaults/{vault_id}/credentials/{credential_id}", headers=headers
            )
        )

    def _update_vault_credential(self, params: dict, credentials: dict) -> dict:
        vault_id = self._seg(params, "vault_id")
        credential_id = self._seg(params, "credential_id")
        body = self._pick(params, ("auth", "metadata"))
        if not body:
            raise ExecutionError(BAD_REQUEST, "auth or metadata is required")
        http, headers = self._agents_http(credentials, json_body=True)
        return self._scrub_credential(
            http.post_json(
                f"/vaults/{vault_id}/credentials/{credential_id}",
                headers=headers,
                json=body,
            )
        )

    def _delete_vault_credential(self, params: dict, credentials: dict) -> dict:
        vault_id = self._seg(params, "vault_id")
        credential_id = self._seg(params, "credential_id")
        http, headers = self._agents_http(credentials)
        return http.delete(
            f"/vaults/{vault_id}/credentials/{credential_id}", headers=headers
        ).json()

    # ── Agents ────────────────────────────────────────────────────

    def _scrub_agent_session(self, payload):
        if not isinstance(payload, dict) or "agent" not in payload:
            return payload
        return {**payload, "agent": self._scrub_response(payload.get("agent"))}

    @staticmethod
    def _idempotency_headers(params: dict, headers: dict) -> dict:
        key = params.get("idempotency_key") or str(uuid.uuid4())
        return {**headers, "Idempotency-Key": str(key)}

    def _agent_list(
        self,
        path: str,
        key: str,
        params: dict,
        credentials: dict,
        keys=("limit", "after", "order"),
    ) -> dict:
        http, headers = self._agents_http(credentials)
        payload = http.get_json(
            path, headers=headers, params=self._filtered_page_query(params, keys)
        )
        return self._listing(payload, key)

    def _list_agents(self, params: dict, credentials: dict) -> dict:
        listing = self._agent_list("/agents", "agents", params, credentials)
        listing["agents"] = [self._scrub_response(a) for a in listing["agents"]]
        return listing

    def _create_agent(self, params: dict, credentials: dict) -> dict:
        self._require(params, "model")
        body = self._pick(params, _AGENT_FIELDS)
        http, headers = self._agents_http(credentials, json_body=True)
        return self._scrub_response(
            http.post_json("/agents", headers=headers, json=body)
        )

    def _get_agent(self, params: dict, credentials: dict) -> dict:
        agent_id = self._seg(params, "agent_id")
        http, headers = self._agents_http(credentials)
        return self._scrub_response(
            http.get_json(f"/agents/{agent_id}", headers=headers)
        )

    def _update_agent(self, params: dict, credentials: dict) -> dict:
        agent_id = self._seg(params, "agent_id")
        body = self._pick(params, _AGENT_FIELDS)
        if not body:
            raise ExecutionError(BAD_REQUEST, "at least one agent field is required")
        http, headers = self._agents_http(credentials, json_body=True)
        return self._scrub_response(
            http.post_json(f"/agents/{agent_id}", headers=headers, json=body)
        )

    def _delete_agent(self, params: dict, credentials: dict) -> dict:
        agent_id = self._seg(params, "agent_id")
        http, headers = self._agents_http(credentials)
        return http.delete(f"/agents/{agent_id}", headers=headers).json()

    def _list_agent_sessions(self, params: dict, credentials: dict) -> dict:
        listing = self._agent_list(
            "/agents/sessions",
            "sessions",
            params,
            credentials,
            ("limit", "after", "order", "agent_id"),
        )
        listing["sessions"] = [
            self._scrub_agent_session(s) for s in listing["sessions"]
        ]
        return listing

    def _create_agent_session(self, params: dict, credentials: dict) -> dict:
        self._require(params, "environment")
        if not params.get("agent") and not params.get("agent_id"):
            raise ExecutionError(BAD_REQUEST, "agent or agent_id is required")
        body = self._pick(
            params,
            ("agent", "agent_id", "environment", "vault_ids", "input", "metadata"),
        )
        body["stream"] = False
        http, headers = self._agents_http(credentials, json_body=True)
        return self._scrub_agent_session(
            http.post_json("/agents/sessions", headers=headers, json=body)
        )

    def _get_agent_session(self, params: dict, credentials: dict) -> dict:
        session_id = self._seg(params, "session_id")
        http, headers = self._agents_http(credentials)
        return self._scrub_agent_session(
            http.get_json(f"/agents/sessions/{session_id}", headers=headers)
        )

    def _update_agent_session(self, params: dict, credentials: dict) -> dict:
        session_id = self._seg(params, "session_id")
        body = self._pick(params, ("agent", "metadata"))
        if not body:
            raise ExecutionError(BAD_REQUEST, "agent or metadata is required")
        http, headers = self._agents_http(credentials, json_body=True)
        return self._scrub_agent_session(
            http.post_json(f"/agents/sessions/{session_id}", headers=headers, json=body)
        )

    def _delete_agent_session(self, params: dict, credentials: dict) -> dict:
        session_id = self._seg(params, "session_id")
        http, headers = self._agents_http(credentials)
        return http.delete(f"/agents/sessions/{session_id}", headers=headers).json()

    def _create_agent_session_events(self, params: dict, credentials: dict) -> dict:
        session_id = self._seg(params, "session_id")
        self._require(params, "events")
        http, headers = self._agents_http(credentials, json_body=True)
        headers = self._idempotency_headers(params, headers)
        payload = http.post_json(
            f"/agents/sessions/{session_id}/events",
            headers=headers,
            json={"events": params["events"]},
        )
        return payload or {"session_id": session_id, "accepted": True}

    def _session_path(self, params: dict, *parts: str) -> str:
        segments = [self._seg(params, "session_id")]
        segments += [self._seg(params, p) if p.endswith("_id") else p for p in parts]
        return "/agents/sessions/" + "/".join(segments)

    def _list_agent_session_items(self, params: dict, credentials: dict) -> dict:
        path = self._session_path(params, "items")
        return self._agent_list(path, "items", params, credentials)

    def _list_agent_session_traces(self, params: dict, credentials: dict) -> dict:
        path = self._session_path(params, "traces")
        return self._agent_list(path, "traces", params, credentials)

    def _list_agent_session_turns(self, params: dict, credentials: dict) -> dict:
        path = self._session_path(params, "turns")
        return self._agent_list(path, "turns", params, credentials)

    def _get_agent_session_turn(self, params: dict, credentials: dict) -> dict:
        path = self._session_path(params, "turns", "turn_id")
        http, headers = self._agents_http(credentials)
        return http.get_json(path, headers=headers)

    def _list_agent_session_turn_items(self, params: dict, credentials: dict) -> dict:
        path = self._session_path(params, "turns", "turn_id", "items")
        return self._agent_list(path, "items", params, credentials)

    def _list_agent_session_artifacts(self, params: dict, credentials: dict) -> dict:
        path = self._session_path(params, "artifacts")
        return self._agent_list(
            path,
            "artifacts",
            params,
            credentials,
            ("limit", "after", "order", "environment_id"),
        )

    def _get_agent_session_artifact(self, params: dict, credentials: dict) -> dict:
        path = self._session_path(params, "artifacts", "artifact_id")
        http, headers = self._agents_http(credentials)
        return http.get_json(path, headers=headers)

    def _delete_agent_session_artifact(self, params: dict, credentials: dict) -> dict:
        path = self._session_path(params, "artifacts", "artifact_id")
        http, headers = self._agents_http(credentials)
        return http.delete(path, headers=headers).json()

    def _download_agent_session_artifact_content(
        self, params: dict, credentials: dict
    ) -> dict:
        path = self._session_path(params, "artifacts", "artifact_id", "content")
        http, headers = self._agents_http(credentials)
        return self._download(http.get(path, headers=headers))

    def _list_agent_session_subagents(self, params: dict, credentials: dict) -> dict:
        path = self._session_path(params, "subagents")
        return self._agent_list(path, "subagents", params, credentials)

    def _get_agent_session_subagent(self, params: dict, credentials: dict) -> dict:
        path = self._session_path(params, "subagents", "subagent_id")
        http, headers = self._agents_http(credentials)
        return http.get_json(path, headers=headers)

    def _list_agent_subagent_items(self, params: dict, credentials: dict) -> dict:
        path = self._session_path(params, "subagents", "subagent_id", "items")
        return self._agent_list(path, "items", params, credentials)

    def _list_agent_subagent_turns(self, params: dict, credentials: dict) -> dict:
        path = self._session_path(params, "subagents", "subagent_id", "turns")
        return self._agent_list(path, "turns", params, credentials)

    def _get_agent_subagent_turn(self, params: dict, credentials: dict) -> dict:
        path = self._session_path(
            params, "subagents", "subagent_id", "turns", "turn_id"
        )
        http, headers = self._agents_http(credentials)
        return http.get_json(path, headers=headers)

    def _list_agent_subagent_turn_items(self, params: dict, credentials: dict) -> dict:
        path = self._session_path(
            params, "subagents", "subagent_id", "turns", "turn_id", "items"
        )
        return self._agent_list(path, "items", params, credentials)

    # ── Agent environments ────────────────────────────────────────

    def _list_agent_environments(self, params: dict, credentials: dict) -> dict:
        return self._agent_list(
            "/agents/environments",
            "environments",
            params,
            credentials,
            ("limit", "after", "order", "type"),
        )

    def _create_agent_environment(self, params: dict, credentials: dict) -> dict:
        self._require(params, "environment")
        body = self._pick(params, ("environment", "vault_ids"))
        http, headers = self._agents_http(credentials, json_body=True)
        headers = self._idempotency_headers(params, headers)
        return http.post_json("/agents/environments", headers=headers, json=body)

    def _get_agent_environment(self, params: dict, credentials: dict) -> dict:
        environment_id = self._seg(params, "environment_id")
        http, headers = self._agents_http(credentials)
        return http.get_json(f"/agents/environments/{environment_id}", headers=headers)

    def _list_agent_environment_files(self, params: dict, credentials: dict) -> dict:
        environment_id = self._seg(params, "environment_id")
        http, headers = self._agents_http(credentials)
        payload = http.get_json(
            f"/agents/environments/{environment_id}/files",
            headers=headers,
            params=self._page_query(params, ("path", "limit", "order", "page")),
        )
        listing = self._listing(payload, "files")
        listing["next"] = payload.get("next") if isinstance(payload, dict) else None
        return listing

    def _create_agent_environment_file(self, params: dict, credentials: dict) -> dict:
        environment_id = self._seg(params, "environment_id")
        self._require(params, "path")
        if params.get("file_id"):
            body = {"type": "file_id", "file_id": params["file_id"]}
        elif params.get("data_base64"):
            self._b64(params, "data_base64")
            body = {"type": "inline", "data": params["data_base64"]}
        else:
            raise ExecutionError(BAD_REQUEST, "file_id or data_base64 is required")
        body["path"] = params["path"]
        http, headers = self._agents_http(credentials, json_body=True)
        return http.post_json(
            f"/agents/environments/{environment_id}/files", headers=headers, json=body
        )

    def _list_agent_environment_templates(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._agent_list(
            "/agents/environments/templates", "templates", params, credentials
        )

    def _create_agent_environment_template(
        self, params: dict, credentials: dict
    ) -> dict:
        body = self._pick(params, _TEMPLATE_FIELDS)
        http, headers = self._agents_http(credentials, json_body=True)
        return http.post_json(
            "/agents/environments/templates", headers=headers, json=body
        )

    def _get_agent_environment_template(self, params: dict, credentials: dict) -> dict:
        template_id = self._seg(params, "environment_template_id")
        http, headers = self._agents_http(credentials)
        return http.get_json(
            f"/agents/environments/templates/{template_id}", headers=headers
        )

    def _update_agent_environment_template(
        self, params: dict, credentials: dict
    ) -> dict:
        template_id = self._seg(params, "environment_template_id")
        body = self._pick(params, _TEMPLATE_FIELDS)
        if not body:
            raise ExecutionError(BAD_REQUEST, "at least one template field is required")
        http, headers = self._agents_http(credentials, json_body=True)
        return http.post_json(
            f"/agents/environments/templates/{template_id}", headers=headers, json=body
        )

    def _delete_agent_environment_template(
        self, params: dict, credentials: dict
    ) -> dict:
        template_id = self._seg(params, "environment_template_id")
        http, headers = self._agents_http(credentials)
        return http.delete(
            f"/agents/environments/templates/{template_id}", headers=headers
        ).json()

    # ── Agent automations ─────────────────────────────────────────

    def _scrub_automation(self, payload):
        if not isinstance(payload, dict) or not isinstance(payload.get("target"), dict):
            return payload
        target = payload["target"]
        if "agent" not in target:
            return payload
        agent = self._scrub_response(target["agent"])
        return {**payload, "target": {**target, "agent": agent}}

    def _list_agent_automations(self, params: dict, credentials: dict) -> dict:
        listing = self._agent_list(
            "/agents/automations",
            "automations",
            params,
            credentials,
            ("limit", "after", "order", "session_id"),
        )
        listing["automations"] = [
            self._scrub_automation(a) for a in listing["automations"]
        ]
        return listing

    def _create_agent_automation(self, params: dict, credentials: dict) -> dict:
        self._require(params, "type", "name", "target")
        if params["type"] == "periodic":
            self._require(params, "expression", "timezone")
        elif params["type"] == "once":
            self._require(params, "run_at")
        else:
            raise ExecutionError(BAD_REQUEST, "type must be periodic or once")
        body = self._pick(params, ("type",) + _AUTOMATION_FIELDS)
        http, headers = self._agents_http(credentials, json_body=True)
        return self._scrub_automation(
            http.post_json("/agents/automations", headers=headers, json=body)
        )

    def _get_agent_automation(self, params: dict, credentials: dict) -> dict:
        automation_id = self._seg(params, "automation_id")
        http, headers = self._agents_http(credentials)
        return self._scrub_automation(
            http.get_json(f"/agents/automations/{automation_id}", headers=headers)
        )

    def _update_agent_automation(self, params: dict, credentials: dict) -> dict:
        automation_id = self._seg(params, "automation_id")
        body = self._pick(params, _AUTOMATION_FIELDS)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one automation field is required"
            )
        http, headers = self._agents_http(credentials, json_body=True)
        return self._scrub_automation(
            http.post_json(
                f"/agents/automations/{automation_id}", headers=headers, json=body
            )
        )

    def _delete_agent_automation(self, params: dict, credentials: dict) -> dict:
        automation_id = self._seg(params, "automation_id")
        http, headers = self._agents_http(credentials)
        return http.delete(
            f"/agents/automations/{automation_id}", headers=headers
        ).json()

    def _automation_action(self, params: dict, credentials: dict, action: str):
        automation_id = self._seg(params, "automation_id")
        http, headers = self._agents_http(credentials, json_body=True)
        return http.post_json(
            f"/agents/automations/{automation_id}/{action}", headers=headers, json={}
        )

    def _pause_agent_automation(self, params: dict, credentials: dict) -> dict:
        return self._scrub_automation(
            self._automation_action(params, credentials, "pause")
        )

    def _resume_agent_automation(self, params: dict, credentials: dict) -> dict:
        return self._scrub_automation(
            self._automation_action(params, credentials, "resume")
        )

    def _invoke_agent_automation(self, params: dict, credentials: dict) -> dict:
        return self._automation_action(params, credentials, "invocations")

    def _list_agent_automation_invocations(
        self, params: dict, credentials: dict
    ) -> dict:
        automation_id = self._seg(params, "automation_id")
        return self._agent_list(
            f"/agents/automations/{automation_id}/invocations",
            "invocations",
            params,
            credentials,
        )

    def _get_agent_automation_invocation(self, params: dict, credentials: dict) -> dict:
        automation_id = self._seg(params, "automation_id")
        invocation_id = self._seg(params, "invocation_id")
        http, headers = self._agents_http(credentials)
        return http.get_json(
            f"/agents/automations/{automation_id}/invocations/{invocation_id}",
            headers=headers,
        )
