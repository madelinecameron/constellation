# OpenAI Connector Spec

**Provider ID:** `openai`
**Category:** `CategoryAI`
**Auth flow:** `FlowAPIKey`
**Status:** Spec draft — 2026-05-29

## Summary

OpenAI Platform API as a Constellation connector. Covers the Responses and Conversations APIs, chat completions (including stored completions), legacy completions, embeddings, image generation, text-to-speech, transcription, the (free) moderation endpoint, file CRUD and multipart uploads, batches, vector stores, fine-tuning, evals, code interpreter containers, skills, ChatKit threads, webhook endpoints, custom voices, the Decisions API, content provenance checks, safety cases and alerts, credential vaults, and the Agents API (agents, sessions, environments, templates, automations). There are no OAuth scopes — an `sk-...` key holder can hit every endpoint their plan enables, so cost containment lives at the permissioning layer (model allowlist, `max_tokens` ceiling, image/speech/file scopes default-deny).

## Provider config

```go
"openai": {
    ID:          "openai",
    DisplayName: "OpenAI",
    Description: "Chat completions, embeddings, image / speech / transcription via OpenAI",
    Category:    CategoryAI,
    AuthFlow:    FlowAPIKey,
    APIKeyFields: []FieldSpec{
        {
            Name:        "api_key",
            DocURL:      "https://platform.openai.com/api-keys",
            FormatRegex: `^sk-[A-Za-z0-9_-]{20,}$`,
        },
    },
},
```

The adapter also reads optional `organization` and `project` from credentials and forwards them as `OpenAI-Organization` / `OpenAI-Project` headers. The provider config currently exposes only `api_key`; organization/project scoping is opportunistic — if a user wants per-project keys, OpenAI supports that natively via `sk-proj-...` keys and the connector picks them up.

## Auth setup (operator notes)

No platform setup. The user must:

1. Sign in at https://platform.openai.com/.
2. **Settings → API keys → "Create new secret key."** Format: `sk-...` for org keys, `sk-proj-...` for project-scoped keys. Project-scoped is preferred for cost isolation.
3. Paste the key into the Connect modal.

The connector accepts the standard `sk-` prefix via `FormatRegex: ^sk-[A-Za-z0-9_-]{20,}$` — this matches both `sk-...` and `sk-proj-...` shapes.

## Capabilities

API base: `https://api.openai.com/v1`. Auth: `Authorization: Bearer <key>`, optional `OpenAI-Organization` / `OpenAI-Project`.

| Capability | HTTP | Required scope | Notes |
|---|---|---|---|
| `openai.list_models` | `GET /models` | `openai:read` | Returns `{models: [{id, ...}]}`. Resolver feed for every `model` field. |
| `openai.chat_completion` | `POST /chat/completions` | `openai:chat` | Non-streaming. Forwards sampling, tool, structured-output, reasoning (`max_completion_tokens`, `reasoning_effort`), storage (`store`, `metadata`) and audio params. `stream` pinned to `false`. |
| `openai.create_embedding` | `POST /embeddings` | `openai:embeddings` | Forwards `encoding_format`, `dimensions`. |
| `openai.create_image` | `POST /images/generations` | `openai:images` | DALL-E / `gpt-image-1`. Forwards `n`, `size`, `quality`, `style`, `response_format`. High per-call cost — default-deny scope. |
| `openai.create_speech` | `POST /audio/speech` | `openai:speech` | TTS. Returns `{audio_base64, content_type}`. Per-character cost — default-deny scope. |
| `openai.create_transcription` | `POST /audio/transcriptions` | `openai:transcription` | Whisper. Accepts `file_base64`; uploads multipart. Per-minute cost — default-deny scope. |
| `openai.moderation` | `POST /moderations` | `openai:read` | Free endpoint; classifies against OpenAI's harm taxonomy. |
| `openai.list_files` | `GET /files` | `openai:read` | Filter by `purpose`; pagination via `limit`/`after`/`order`. |
| `openai.upload_file` | `POST /files` | `openai:files` | Storage cost. `purpose` enum: `fine-tune`, `assistants`, `batch`, `vision`, `user_data`, `evals`. Default-deny scope. |
| `openai.get_file` | `GET /files/{file_id}` | `openai:read` | Metadata for a single uploaded file. |
| `openai.delete_file` | `DELETE /files/{file_id}` | `openai:files` | Remove a stored file. Default-deny scope. Destructive: yes — params include `confirm`. |
| `openai.create_batch` | `POST /batches` | `openai:batch` | Submit `{input_file_id (x-enum-from: list_files), endpoint, completion_window, metadata}` — async 24h SLA, 50% discount. Default-deny scope. |
| `openai.get_batch` | `GET /batches/{batch_id}` | `openai:read` | Status + output_file_id polling. |
| `openai.list_batches` | `GET /batches` | `openai:read` | Page through historical batches; `limit`, `after`. |
| `openai.cancel_batch` | `POST /batches/{batch_id}/cancel` | `openai:batch` | Destructive: yes — abort an in-flight batch. Params include `confirm`. |
| `openai.create_response` | `POST /responses` | `openai:responses` | Generate a model response via the Responses API (non-streaming). Supports tools and state. Token costs apply. |
| `openai.get_response` | `GET /responses/{response_id}` | `openai:content` | Get a stored model response by id |
| `openai.delete_response` | `DELETE /responses/{response_id}` | `openai:responses` | Delete a stored model response. Destructive. |
| `openai.cancel_response` | `POST /responses/{response_id}/cancel` | `openai:responses` | Cancel a background response that is still in progress. Destructive. |
| `openai.list_response_input_items` | `GET /responses/{response_id}/input_items` | `openai:content` | List the input items that produced a stored response |
| `openai.count_input_tokens` | `POST /responses/input_tokens` | `openai:read` | Count the input tokens a Responses API request would use (no generation) |
| `openai.compact_response` | `POST /responses/compact` | `openai:responses` | Compact a long conversation into a shorter context for later turns. Token costs apply. |
| `openai.create_conversation` | `POST /conversations` | `openai:conversations` | Create a conversation to hold state across Responses API calls. |
| `openai.get_conversation` | `GET /conversations/{conversation_id}` | `openai:content` | Get a conversation's metadata by id |
| `openai.update_conversation` | `POST /conversations/{conversation_id}` | `openai:conversations` | Replace a conversation's metadata. Destructive. |
| `openai.delete_conversation` | `DELETE /conversations/{conversation_id}` | `openai:conversations` | Delete a conversation (its items are kept). Destructive. |
| `openai.create_conversation_items` | `POST /conversations/{conversation_id}/items` | `openai:conversations` | Append up to 20 items to a conversation. |
| `openai.list_conversation_items` | `GET /conversations/{conversation_id}/items` | `openai:content` | List the items in a conversation |
| `openai.get_conversation_item` | `GET /conversations/{conversation_id}/items/{item_id}` | `openai:content` | Get a single item from a conversation |
| `openai.delete_conversation_item` | `DELETE /conversations/{conversation_id}/items/{item_id}` | `openai:conversations` | Delete a single item from a conversation. Destructive. |
| `openai.list_chat_completions` | `GET /chat/completions` | `openai:content` | List chat completions stored with store=true |
| `openai.get_chat_completion` | `GET /chat/completions/{completion_id}` | `openai:content` | Get a stored chat completion by id |
| `openai.update_chat_completion` | `POST /chat/completions/{completion_id}` | `openai:stored_completions` | Replace the metadata on a stored chat completion. Destructive. |
| `openai.delete_chat_completion` | `DELETE /chat/completions/{completion_id}` | `openai:stored_completions` | Delete a stored chat completion. Destructive. |
| `openai.list_chat_completion_messages` | `GET /chat/completions/{completion_id}/messages` | `openai:content` | List the messages of a stored chat completion |
| `openai.create_completion` | `POST /completions` | `openai:chat` | Generate a legacy text completion from a prompt (non-streaming). Token costs apply. |
| `openai.get_model` | `GET /models/{model}` | `openai:read` | Get details for one model (owner, created time) |
| `openai.delete_model` | `DELETE /models/{model}` | `openai:fine_tuning` | Delete a fine-tuned model owned by your organization. Destructive. |
| `openai.download_file_content` | `GET /files/{file_id}/content` | `openai:content` | Download an uploaded file's bytes as base64 (e.g. batch output JSONL) |
| `openai.create_upload` | `POST /uploads` | `openai:files` | Start a multipart upload for files over 512 MB; add parts, then complete it. |
| `openai.add_upload_part` | `POST /uploads/{upload_id}/parts` | `openai:files` | Add one part (up to 64 MB) to an in-progress upload. |
| `openai.complete_upload` | `POST /uploads/{upload_id}/complete` | `openai:files` | Finish an upload and turn its parts into a usable file. |
| `openai.cancel_upload` | `POST /uploads/{upload_id}/cancel` | `openai:files` | Cancel an upload; no further parts can be added. Destructive. |
| `openai.edit_image` | `POST /images/edits` | `openai:images` | Edit or extend images from a prompt (GPT image models). High per-call cost. |
| `openai.list_vector_stores` | `GET /vector_stores` | `openai:read` | List vector stores used for file search |
| `openai.create_vector_store` | `POST /vector_stores` | `openai:vector_stores` | Create a vector store, optionally seeded with files. Storage cost applies. |
| `openai.get_vector_store` | `GET /vector_stores/{vector_store_id}` | `openai:read` | Get a vector store's status, size, and file counts |
| `openai.update_vector_store` | `POST /vector_stores/{vector_store_id}` | `openai:vector_stores` | Rename a vector store or change its expiry or metadata. Destructive. |
| `openai.delete_vector_store` | `DELETE /vector_stores/{vector_store_id}` | `openai:vector_stores` | Delete a vector store (the underlying files are kept). Destructive. |
| `openai.search_vector_store` | `POST /vector_stores/{vector_store_id}/search` | `openai:content` | Search a vector store for chunks relevant to a query |
| `openai.list_vector_store_files` | `GET /vector_stores/{vector_store_id}/files` | `openai:read` | List files attached to a vector store |
| `openai.create_vector_store_file` | `POST /vector_stores/{vector_store_id}/files` | `openai:vector_stores` | Attach an uploaded file to a vector store and index it. |
| `openai.get_vector_store_file` | `GET /vector_stores/{vector_store_id}/files/{file_id}` | `openai:read` | Get the indexing status of a file in a vector store |
| `openai.update_vector_store_file` | `POST /vector_stores/{vector_store_id}/files/{file_id}` | `openai:vector_stores` | Replace the filterable attributes on a vector store file. Destructive. |
| `openai.delete_vector_store_file` | `DELETE /vector_stores/{vector_store_id}/files/{file_id}` | `openai:vector_stores` | Remove a file from a vector store (the file itself is kept). Destructive. |
| `openai.get_vector_store_file_content` | `GET /vector_stores/{vector_store_id}/files/{file_id}/content` | `openai:content` | Get the parsed text content of a file in a vector store |
| `openai.create_vector_store_file_batch` | `POST /vector_stores/{vector_store_id}/file_batches` | `openai:vector_stores` | Attach several uploaded files to a vector store in one batch. |
| `openai.get_vector_store_file_batch` | `GET /vector_stores/{vector_store_id}/file_batches/{batch_id}` | `openai:read` | Get the status of a vector store file batch |
| `openai.cancel_vector_store_file_batch` | `POST /vector_stores/{vector_store_id}/file_batches/{batch_id}/cancel` | `openai:vector_stores` | Cancel a vector store file batch that is still processing. Destructive. |
| `openai.list_vector_store_file_batch_files` | `GET /vector_stores/{vector_store_id}/file_batches/{batch_id}/files` | `openai:read` | List the files in a vector store file batch |
| `openai.create_fine_tuning_job` | `POST /fine_tuning/jobs` | `openai:fine_tuning` | Start a fine-tuning job from an uploaded training file. Training costs apply. |
| `openai.list_fine_tuning_jobs` | `GET /fine_tuning/jobs` | `openai:read` | List fine-tuning jobs for the organization |
| `openai.get_fine_tuning_job` | `GET /fine_tuning/jobs/{fine_tuning_job_id}` | `openai:read` | Get a fine-tuning job's status and resulting model |
| `openai.cancel_fine_tuning_job` | `POST /fine_tuning/jobs/{fine_tuning_job_id}/cancel` | `openai:fine_tuning` | Cancel a running fine-tuning job. Destructive. |
| `openai.pause_fine_tuning_job` | `POST /fine_tuning/jobs/{fine_tuning_job_id}/pause` | `openai:fine_tuning` | Pause a running fine-tuning job. |
| `openai.resume_fine_tuning_job` | `POST /fine_tuning/jobs/{fine_tuning_job_id}/resume` | `openai:fine_tuning` | Resume a paused fine-tuning job. Training costs resume. |
| `openai.list_fine_tuning_events` | `GET /fine_tuning/jobs/{fine_tuning_job_id}/events` | `openai:read` | List status and metric events for a fine-tuning job |
| `openai.list_fine_tuning_checkpoints` | `GET /fine_tuning/jobs/{fine_tuning_job_id}/checkpoints` | `openai:read` | List model checkpoints saved during a fine-tuning job |
| `openai.run_grader` | `POST /fine_tuning/alpha/graders/run` | `openai:fine_tuning` | Score a model sample with a grader config. Model graders incur token costs. |
| `openai.validate_grader` | `POST /fine_tuning/alpha/graders/validate` | `openai:read` | Check that a grader config is valid without running it |
| `openai.list_evals` | `GET /evals` | `openai:read` | List evaluations defined in the project |
| `openai.create_eval` | `POST /evals` | `openai:evals` | Define an evaluation: a data source schema plus testing criteria. |
| `openai.get_eval` | `GET /evals/{eval_id}` | `openai:read` | Evaluation name, data source config, and testing criteria |
| `openai.update_eval` | `POST /evals/{eval_id}` | `openai:evals` | Rename an evaluation or replace its metadata. Destructive. |
| `openai.delete_eval` | `DELETE /evals/{eval_id}` | `openai:evals` | Permanently delete an evaluation definition. Destructive. |
| `openai.list_eval_runs` | `GET /evals/{eval_id}/runs` | `openai:read` | List runs of an evaluation |
| `openai.create_eval_run` | `POST /evals/{eval_id}/runs` | `openai:evals` | Start a run of an evaluation against a data source. Token costs apply. |
| `openai.get_eval_run` | `GET /evals/{eval_id}/runs/{run_id}` | `openai:read` | Get an eval run's status and result counts |
| `openai.cancel_eval_run` | `POST /evals/{eval_id}/runs/{run_id}/cancel` | `openai:evals` | Cancel an eval run that is still in progress. Destructive. |
| `openai.delete_eval_run` | `DELETE /evals/{eval_id}/runs/{run_id}` | `openai:evals` | Permanently delete one eval run and its results. Destructive. |
| `openai.list_eval_run_output_items` | `GET /evals/{eval_id}/runs/{run_id}/output_items` | `openai:content` | List graded output items of an eval run |
| `openai.get_eval_run_output_item` | `GET /evals/{eval_id}/runs/{run_id}/output_items/{output_item_id}` | `openai:content` | Get one graded output item of an eval run |
| `openai.list_containers` | `GET /containers` | `openai:read` | List code interpreter containers |
| `openai.create_container` | `POST /containers` | `openai:containers` | Create a code interpreter container. Billed per session while active. |
| `openai.get_container` | `GET /containers/{container_id}` | `openai:read` | Get a container's status and expiry |
| `openai.delete_container` | `DELETE /containers/{container_id}` | `openai:containers` | Delete a container and its files. Destructive. |
| `openai.list_container_files` | `GET /containers/{container_id}/files` | `openai:read` | List files inside a container |
| `openai.create_container_file` | `POST /containers/{container_id}/files` | `openai:containers` | Add a file to a container from an uploaded file id or base64 bytes. |
| `openai.get_container_file` | `GET /containers/{container_id}/files/{file_id}` | `openai:read` | Get metadata for a file inside a container |
| `openai.delete_container_file` | `DELETE /containers/{container_id}/files/{file_id}` | `openai:containers` | Delete a file from a container. Destructive. |
| `openai.download_container_file_content` | `GET /containers/{container_id}/files/{file_id}/content` | `openai:content` | Download a container file's bytes as base64 (e.g. generated charts) |
| `openai.list_skills` | `GET /skills` | `openai:read` | List skills with names, descriptions, and default and latest versions |
| `openai.create_skill` | `POST /skills` | `openai:skills` | Upload a new skill from a zip or a set of files. |
| `openai.get_skill` | `GET /skills/{skill_id}` | `openai:read` | Get a skill and its default and latest versions |
| `openai.update_skill` | `POST /skills/{skill_id}` | `openai:skills` | Set which version of a skill is the default. Destructive. |
| `openai.delete_skill` | `DELETE /skills/{skill_id}` | `openai:skills` | Delete a skill and all its versions. Destructive. |
| `openai.download_skill_content` | `GET /skills/{skill_id}/content` | `openai:content` | Download a skill's default version as a base64 zip |
| `openai.create_skill_version` | `POST /skills/{skill_id}/versions` | `openai:skills` | Upload a new immutable version of a skill. |
| `openai.list_skill_versions` | `GET /skills/{skill_id}/versions` | `openai:read` | List a skill's versions with version numbers and creation times |
| `openai.get_skill_version` | `GET /skills/{skill_id}/versions/{version}` | `openai:read` | One skill version's number, name, description, and creation time |
| `openai.delete_skill_version` | `DELETE /skills/{skill_id}/versions/{version}` | `openai:skills` | Permanently delete one version of a skill. Destructive. |
| `openai.download_skill_version_content` | `GET /skills/{skill_id}/versions/{version}/content` | `openai:content` | Download one skill version as a base64 zip |
| `openai.list_chatkit_threads` | `GET /chatkit/threads` | `openai:content` | List ChatKit threads, optionally for one end user |
| `openai.get_chatkit_thread` | `GET /chatkit/threads/{thread_id}` | `openai:content` | ChatKit thread title, status, owner user, and creation time |
| `openai.delete_chatkit_thread` | `DELETE /chatkit/threads/{thread_id}` | `openai:chatkit` | Delete a ChatKit thread with its items and attachments. Destructive. |
| `openai.list_chatkit_thread_items` | `GET /chatkit/threads/{thread_id}/items` | `openai:content` | List the items in a ChatKit thread |
| `openai.cancel_chatkit_session` | `POST /chatkit/sessions/{session_id}/cancel` | `openai:chatkit` | Cancel a ChatKit session so its client secret stops working. Destructive. |
| `openai.list_webhook_endpoints` | `GET /webhook_endpoints` | `openai:read` | List the project's webhook endpoints |
| `openai.create_webhook_endpoint` | `POST /webhook_endpoints` | `openai:webhooks` | Register an HTTPS webhook endpoint (signing secret is not returned). |
| `openai.get_webhook_endpoint` | `GET /webhook_endpoints/{webhook_endpoint_id}` | `openai:read` | Webhook endpoint name, URL, subscribed event types, and signing secret hint |
| `openai.update_webhook_endpoint` | `POST /webhook_endpoints/{webhook_endpoint_id}` | `openai:webhooks` | Change a webhook endpoint's name, URL, or event types. Destructive. |
| `openai.delete_webhook_endpoint` | `DELETE /webhook_endpoints/{webhook_endpoint_id}` | `openai:webhooks` | Delete a webhook endpoint so no further events are delivered to its URL. Destructive. |
| `openai.rotate_webhook_endpoint_secret` | `POST /webhook_endpoints/{webhook_endpoint_id}/rotate_secret` | `openai:webhooks` | Rotate a webhook endpoint's signing secret (new secret is not returned). Destructive. |
| `openai.test_webhook_endpoint` | `POST /webhook_endpoints/{webhook_endpoint_id}/test` | `openai:webhooks` | Send a sample event to a webhook endpoint. |
| `openai.list_webhook_event_types` | `GET /webhook_event_types` | `openai:read` | List the webhook event types the project can subscribe to |
| `openai.list_voice_consents` | `GET /audio/voice_consents` | `openai:read` | List voice consent recordings |
| `openai.create_voice_consent` | `POST /audio/voice_consents` | `openai:voices` | Upload a speaker's consent recording for a custom voice. |
| `openai.get_voice_consent` | `GET /audio/voice_consents/{consent_id}` | `openai:read` | Get a voice consent recording's metadata |
| `openai.update_voice_consent` | `POST /audio/voice_consents/{consent_id}` | `openai:voices` | Rename a voice consent recording. Destructive. |
| `openai.delete_voice_consent` | `DELETE /audio/voice_consents/{consent_id}` | `openai:voices` | Delete a voice consent recording. Destructive. |
| `openai.create_voice` | `POST /audio/voices` | `openai:voices` | Create a custom voice from a text prompt or a consented audio sample. |
| `openai.delete_voice` | `DELETE /audio/voices/{voice_id}` | `openai:voices` | Permanently delete a custom voice made from a prompt or audio sample. Destructive. |
| `openai.create_decision` | `POST /decisions` | `openai:decisions` | Answer predicate, choice, or score questions about an input in one call. Token costs apply. |
| `openai.check_content_provenance` | `POST /content_provenance_checks` | `openai:content` | Check an image or audio file for OpenAI provenance signals |
| `openai.get_safety_case` | `GET /safety/cases/{id}` | `openai:content` | Get a safety case raised against the organization |
| `openai.get_safety_alert` | `GET /safety/alerts/{id}` | `openai:content` | Get a safety alert raised on a project request |
| `openai.list_vaults` | `GET /vaults` | `openai:content` | List credential vaults with names, metadata, and creation times |
| `openai.create_vault` | `POST /vaults` | `openai:vaults` | Create a vault to hold agent credentials. |
| `openai.get_vault` | `GET /vaults/{vault_id}` | `openai:content` | Vault name, metadata, and creation time |
| `openai.update_vault` | `POST /vaults/{vault_id}` | `openai:vaults` | Rename a vault or replace its metadata. Destructive. |
| `openai.delete_vault` | `DELETE /vaults/{vault_id}` | `openai:vaults` | Delete a vault and all its credentials. Destructive. |
| `openai.list_vault_credentials` | `GET /vaults/{vault_id}/credentials` | `openai:content` | List a vault's credentials (secret values are never returned) |
| `openai.create_vault_credential` | `POST /vaults/{vault_id}/credentials` | `openai:vaults` | Store a write-only credential (MCP OAuth, bearer, or env var) in a vault. |
| `openai.get_vault_credential` | `GET /vaults/{vault_id}/credentials/{credential_id}` | `openai:content` | Vault credential name, auth type, and metadata. Secret values are never returned |
| `openai.update_vault_credential` | `POST /vaults/{vault_id}/credentials/{credential_id}` | `openai:vaults` | Rotate a vault credential's secret or replace its metadata. Destructive. |
| `openai.delete_vault_credential` | `DELETE /vaults/{vault_id}/credentials/{credential_id}` | `openai:vaults` | Permanently delete a stored credential from a vault. Destructive. |
| `openai.list_agents` | `GET /agents` | `openai:content` | List saved agents with model and tool settings (MCP secrets removed) |
| `openai.create_agent` | `POST /agents` | `openai:agents` | Create a reusable agent configuration. |
| `openai.get_agent` | `GET /agents/{agent_id}` | `openai:content` | Agent name, model, instructions, tools, and reasoning settings (MCP secrets removed) |
| `openai.update_agent` | `POST /agents/{agent_id}` | `openai:agents` | Update a reusable agent's model, tools, or instructions. Destructive. |
| `openai.delete_agent` | `DELETE /agents/{agent_id}` | `openai:agents` | Permanently delete a saved agent configuration. Destructive. |
| `openai.list_agent_sessions` | `GET /agents/sessions` | `openai:content` | List agent sessions with status, agent config, environment, and usage |
| `openai.create_agent_session` | `POST /agents/sessions` | `openai:agents` | Start a managed agent session, optionally with initial input. Usage costs apply. |
| `openai.get_agent_session` | `GET /agents/sessions/{session_id}` | `openai:content` | Get an agent session's status and required actions |
| `openai.update_agent_session` | `POST /agents/sessions/{session_id}` | `openai:agents` | Change an agent session's model settings or metadata. Destructive. |
| `openai.delete_agent_session` | `DELETE /agents/sessions/{session_id}` | `openai:agents` | Delete an agent session. Running execution must be cancelled first. Destructive. |
| `openai.create_agent_session_events` | `POST /agents/sessions/{session_id}/events` | `openai:agents` | Send messages, tool results, approvals, or a cancel to an agent session. |
| `openai.list_agent_session_items` | `GET /agents/sessions/{session_id}/items` | `openai:content` | List items produced by an agent session's root agent |
| `openai.list_agent_session_traces` | `GET /agents/sessions/{session_id}/traces` | `openai:content` | List an agent session's published turn traces (OTLP JSON) |
| `openai.list_agent_session_turns` | `GET /agents/sessions/{session_id}/turns` | `openai:content` | List the turns of an agent session |
| `openai.get_agent_session_turn` | `GET /agents/sessions/{session_id}/turns/{turn_id}` | `openai:content` | Get an agent session turn's status, usage, and error |
| `openai.list_agent_session_turn_items` | `GET /agents/sessions/{session_id}/turns/{turn_id}/items` | `openai:content` | List the items of one agent session turn |
| `openai.list_agent_session_artifacts` | `GET /agents/sessions/{session_id}/artifacts` | `openai:content` | List files published by an agent session |
| `openai.get_agent_session_artifact` | `GET /agents/sessions/{session_id}/artifacts/{artifact_id}` | `openai:content` | Get a session artifact's path and size |
| `openai.delete_agent_session_artifact` | `DELETE /agents/sessions/{session_id}/artifacts/{artifact_id}` | `openai:agents` | Delete one file artifact produced by an agent session. Destructive. |
| `openai.download_agent_session_artifact_content` | `GET /agents/sessions/{session_id}/artifacts/{artifact_id}/content` | `openai:content` | Download a session artifact's bytes as base64 |
| `openai.list_agent_session_subagents` | `GET /agents/sessions/{session_id}/subagents` | `openai:content` | List the subagents in an agent session |
| `openai.get_agent_session_subagent` | `GET /agents/sessions/{session_id}/subagents/{subagent_id}` | `openai:content` | Get a subagent in an agent session |
| `openai.list_agent_subagent_items` | `GET /agents/sessions/{session_id}/subagents/{subagent_id}/items` | `openai:content` | List a subagent's items across all its turns |
| `openai.list_agent_subagent_turns` | `GET /agents/sessions/{session_id}/subagents/{subagent_id}/turns` | `openai:content` | List a subagent's turns with status, timing, and token usage |
| `openai.get_agent_subagent_turn` | `GET /agents/sessions/{session_id}/subagents/{subagent_id}/turns/{turn_id}` | `openai:content` | One subagent turn's status, timing, and token usage |
| `openai.list_agent_subagent_turn_items` | `GET /agents/sessions/{session_id}/subagents/{subagent_id}/turns/{turn_id}/items` | `openai:content` | List the items of one subagent turn |
| `openai.list_agent_environments` | `GET /agents/environments` | `openai:content` | List prewarmed OpenAI-hosted agent environments |
| `openai.create_agent_environment` | `POST /agents/environments` | `openai:agents` | Prewarm an OpenAI-hosted environment for later sessions. Usage costs apply. |
| `openai.get_agent_environment` | `GET /agents/environments/{environment_id}` | `openai:content` | Get an agent environment's status and installed setup |
| `openai.list_agent_environment_files` | `GET /agents/environments/{environment_id}/files` | `openai:content` | List live files in a connected agent environment |
| `openai.create_agent_environment_file` | `POST /agents/environments/{environment_id}/files` | `openai:agents` | Write a file into a connected agent environment. |
| `openai.list_agent_environment_templates` | `GET /agents/environments/templates` | `openai:content` | List reusable agent environment templates |
| `openai.create_agent_environment_template` | `POST /agents/environments/templates` | `openai:agents` | Save packages, setup commands, network policy, and files as a template. |
| `openai.get_agent_environment_template` | `GET /agents/environments/templates/{environment_template_id}` | `openai:content` | Get an agent environment template (confidential values hidden) |
| `openai.update_agent_environment_template` | `POST /agents/environments/templates/{environment_template_id}` | `openai:agents` | Change an environment template's packages, setup, network, or files. Destructive. |
| `openai.delete_agent_environment_template` | `DELETE /agents/environments/templates/{environment_template_id}` | `openai:agents` | Delete an environment template and its confidential setup inputs. Destructive. |
| `openai.list_agent_automations` | `GET /agents/automations` | `openai:content` | List scheduled agent automations |
| `openai.create_agent_automation` | `POST /agents/automations` | `openai:agents` | Schedule an agent automation (cron or one-time). |
| `openai.get_agent_automation` | `GET /agents/automations/{automation_id}` | `openai:content` | Get an agent automation and its schedule |
| `openai.update_agent_automation` | `POST /agents/automations/{automation_id}` | `openai:agents` | Update an agent automation's name, target, or schedule. Destructive. |
| `openai.delete_agent_automation` | `DELETE /agents/automations/{automation_id}` | `openai:agents` | Delete an agent automation (its target session is kept). Destructive. |
| `openai.pause_agent_automation` | `POST /agents/automations/{automation_id}/pause` | `openai:agents` | Pause an agent automation's scheduled runs. |
| `openai.resume_agent_automation` | `POST /agents/automations/{automation_id}/resume` | `openai:agents` | Resume an agent automation's scheduled runs. |
| `openai.invoke_agent_automation` | `POST /agents/automations/{automation_id}/invocations` | `openai:agents` | Run an agent automation now without changing its schedule. |
| `openai.list_agent_automation_invocations` | `GET /agents/automations/{automation_id}/invocations` | `openai:content` | List runs of an agent automation |
| `openai.get_agent_automation_invocation` | `GET /agents/automations/{automation_id}/invocations/{invocation_id}` | `openai:content` | Get one run of an agent automation |

`model` on every generation capability is resolver-bound to `openai.list_models`. Operators MUST narrow the runtime enum to an approved subset (e.g. `gpt-4o-mini` only) at the permissioning layer — `list_models` includes every model the key can access (often hundreds, including deprecated `gpt-3.5-turbo-*` variants and fine-tunes).

## Scope options (OAuth only)

N/A — `FlowAPIKey`. The connector partitions capabilities into local "scopes" for the permissioning UI:

| Local scope | Default | Capabilities | Cost profile |
|---|---|---|---|
| `openai:read` | on | metadata `list_*` / `get_*` for models, files, batches, vector stores, fine-tuning, evals, containers, skills, webhooks, and voice consents; `moderation`, `count_input_tokens`, `validate_grader` | Free / metadata |
| `openai:content` | **off** | file, container, skill, and artifact content downloads; `search_vector_store`; `get_vector_store_file_content`; eval output items; stored responses, conversations, and chat completions; ChatKit threads; safety cases and alerts; `check_content_provenance`; every agent, session, environment, template, automation, and vault read | Free; exposes stored user data |
| `openai:chat` | on | `chat_completion`, `create_completion` | Per-token in/out |
| `openai:stored_completions` | **off** | `update_chat_completion`, `delete_chat_completion` | Free; edits or destroys stored completions |
| `openai:responses` | on | `create_response`, `compact_response`, `cancel_response`, `delete_response` | Per-token in/out plus built-in tool fees |
| `openai:conversations` | on | `create_conversation`, `update_conversation`, `delete_conversation`, `create_conversation_items`, `delete_conversation_item` | Free (storage of conversation state) |
| `openai:embeddings` | on | `create_embedding` | Per-token (cheap) |
| `openai:images` | **off** | `create_image`, `edit_image` | Per image; default-deny |
| `openai:speech` | **off** | `create_speech` | Per-character; default-deny |
| `openai:transcription` | **off** | `create_transcription` | Per-minute; default-deny |
| `openai:files` | **off** | `upload_file`, `delete_file`, `create_upload`, `add_upload_part`, `complete_upload`, `cancel_upload` | Storage cost; default-deny |
| `openai:batch` | **off** | `create_batch`, `cancel_batch` | Async 24h SLA, 50% discount; default-deny |
| `openai:vector_stores` | **off** | vector store create/update/delete, file attach/update/remove, file batches | Storage per GB-day; default-deny |
| `openai:fine_tuning` | **off** | `create_fine_tuning_job`, cancel/pause/resume, `run_grader`, `delete_model` | Training cost; default-deny |
| `openai:evals` | **off** | eval create/update/delete, run create/cancel/delete | Runs incur model token cost; default-deny |
| `openai:containers` | **off** | container create/delete, container file add/delete | Per container session; default-deny |
| `openai:skills` | **off** | skill create/update/delete, skill version create/delete | Storage; default-deny |
| `openai:chatkit` | **off** | `delete_chatkit_thread`, `cancel_chatkit_session` | Free; destroys end-user chat history |
| `openai:webhooks` | **off** | webhook endpoint create/update/delete, `rotate_webhook_endpoint_secret`, `test_webhook_endpoint` | Free; redirects event deliveries |
| `openai:voices` | **off** | voice consent create/update/delete, `create_voice`, `delete_voice` | Free; biometric consent data |
| `openai:decisions` | on | `create_decision` | Per-token in/out |
| `openai:vaults` | **off** | vault create/update/delete, vault credential create/update/delete | Free; stores third-party secrets |
| `openai:agents` | **off** | agent, session, environment, template, and automation writes; `create_agent_session_events`; `delete_agent_session_artifact`; `create_agent_environment_file` | Model tokens plus hosted environment time; default-deny |

These are local labels — OpenAI itself has no scope concept on standard API keys.

## Verify method

**Probe:** `openai.list_models` (`GET https://api.openai.com/v1/models`), run once with no params. It is the cheapest authenticated read (no inference cost). OpenAI has no public `/me` endpoint. A failed probe is the verify result; nothing else is tried.

**Credentials exercised:** the stored API key in `Authorization: Bearer`. If an `OpenAI-Organization` header is configured for an org-scoped key, it's also sent on verify — surfaces org typos at connect time rather than first capability call.

**Status mapping:**
- 200 → `verified=true`.
- 401 (`invalid_api_key`) → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 403 → `INVALID_TOKEN` (org disabled or key revoked).
- 429 → `RATE_LIMITED` (transient; OpenAI returns `retry-after-ms`). Note: 429 from OpenAI also covers quota-exhausted scenarios — adapter could distinguish via `x-ratelimit-remaining-requests` but verify should treat both as transient.
- 5xx → `UPSTREAM_ERROR` (transient).

## Provider notes

- **Model availability is plan-, tier-, and project-dependent.** `list_models` is the only source of truth — a `gpt-4o`-shaped string is not guaranteed to work even if it looks valid. Operators should pin allowlists from `list_models` output, not from docs.
- **Rate limits are tier-based.** Free tier (Tier 0) is very tight (~3 RPM on chat); Tier 5 is essentially uncapped. 429 returns `x-ratelimit-*` headers and `Retry-After` — adapter should surface as `ErrRateLimited`.
- **`max_tokens` is optional but recommended.** Without it, OpenAI uses the model's max context as the implicit ceiling — surface as a permissioning concern in the connector's setup helper.
- **`response_format`** drives JSON mode and structured outputs (`{type: "json_schema", json_schema: ...}`). Pass-through; agents will use both.
- **Tool calling is opaque pass-through.** `tools`/`tool_choice` shapes vary; tool execution happens upstream.
- **Streaming is not supported in v1.** `stream` is pinned to `false`. SSE will land in a follow-up wiring a streaming port.
- **TTS / Whisper return non-JSON.** TTS returns audio bytes (adapter wraps as `{audio_base64, content_type}`); transcription with `response_format: text|srt|vtt` returns plain text (adapter wraps as `{text}`). Watch for downstream callers expecting JSON.
- **`OpenAI-Organization` / `OpenAI-Project` headers.** Optional; the adapter forwards them if present in credentials. Useful when an `sk-...` org key needs to be scoped to a specific project for billing attribution.
- **No bulk usage endpoint here.** Usage / cost queries live at `api.openai.com/v1/organization/usage` (admin key only) — out of scope for this connector.
- **Region.** Single global endpoint at `api.openai.com`. Azure OpenAI is a different provider entirely.

## Coverage notes

- **Responses API.** `create_response` pins `stream` to `false`; use `background: true` plus `get_response` for long runs. MCP tool `authorization` and `headers` are stripped from returned `tools` so bearer secrets never reach the agent.
- **Image edits** use the JSON body form (`images: [{image_url}|{file_id}]`), so inputs are URLs, data URLs, or uploaded file ids rather than multipart bytes.
- **Downloads** (`download_file_content`, `download_container_file_content`) return `{content_base64, content_type}`.
- **Uploads API** covers files over 512 MB in 64 MB parts, each sent as base64 in one call.
- **Idempotency keys.** Only `POST /agents/environments` and `POST /agents/sessions/{id}/events` accept `Idempotency-Key`. `create_agent_environment` and `create_agent_session_events` take an optional `idempotency_key` and generate a UUID when it is omitted, so HTTPClient retries never double-submit. Other create calls have no idempotency support upstream.
- **Credential scrubbing.** `create_webhook_endpoint` and `rotate_webhook_endpoint_secret` drop `signing_secret` (only `signing_secret_hint` is returned). `cancel_chatkit_session` drops the ephemeral `client_secret`. Vault credential responses drop any `token`, `access_token`, `refresh_token`, `client_secret`, or `value` under `auth`. Agent and agent session responses strip MCP tool `authorization` and `headers`, like the Responses API.
- **ChatKit** calls send `OpenAI-Beta: chatkit_beta=v1`.
- **Agents and vaults** calls (agents, sessions, environments, templates, automations, vaults, vault credentials) send `OpenAI-Beta: agents=v1`. Automation payloads strip MCP tool secrets from an inline `target.agent`.
- **Skills** upload as one zip (`zip_base64`) or as a file list (`files: [{path, content_base64}]`, sent as multipart `files[]`). Skill and skill version content download as a base64 zip.
- **Custom voices.** `create_voice` sends JSON for prompt-based voices and multipart when `audio_sample_base64` plus `consent` are given.
- **Agent sessions** pin `stream` to `false`. `create_agent_session_events` returns `{session_id, accepted: true}` for the upstream 202. `list_agent_environment_files` pages with the opaque `next` token passed back as `page`.

## Excluded

- **Admin API** (`/organization/*`, `/projects/{id}/roles`, groups, users, invites, audit logs, certificates, usage, costs, admin keys, project API keys and service accounts). Requires an admin key (`sk-admin-...`), a different credential from the project key this connector holds.
- **Fine-tuning checkpoint permissions** (`/fine_tuning/checkpoints/{id}/permissions`). Requires an admin key.
- **Assistants and Threads** (`/assistants`, `/threads/*`). Deprecated and sunset in favor of Responses and Conversations.
- **Deprecated endpoints:** `/images/variations`, `/audio/translations`, `/videos/*` (Sora 2 video API).
- **Realtime and Live** (`/realtime/*`, `/live/sessions/*`). WebRTC, WebSocket, and SIP call control; ephemeral client secrets mint credentials for a browser session the connector cannot drive.
- **Streaming** on any endpoint. The connector contract is unary.
- **`GET /agents/sessions/{id}/events`**. Server-sent event stream only. Use `list_agent_session_items` and `list_agent_session_turns` to read session output.
- **`POST /chatkit/sessions`**. Its only output is an ephemeral `client_secret` for a browser ChatKit widget. Returning it would hand the agent a credential, and scrubbing it makes the call useless.
