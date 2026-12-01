"""Zapier NLA (Natural Language Actions) adapter.

Calls the Zapier NLA API to list and execute exposed actions via natural language.
Auth: API key passed via credentials['api_key'], sent as X-API-Key header.
"""

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    UPSTREAM_ERROR,
    path_segment,
    probe_verify,
)

API_BASE = "https://nla.zapier.com/api/v1"


class NLAHTTPClient(HTTPClient):
    """HTTPClient that never follows redirects.

    Zapier shut the NLA API down and every path now redirects to
    mcp.zapier.com. Following that redirect would forward the X-API-Key
    header to another host and end on an HTML login page, so 3xx is
    reported as a terminal error instead.
    """

    def request(self, method, path, **kwargs):
        kwargs.setdefault("allow_redirects", False)
        return super().request(method, path, **kwargs)

    def _classify_response(self, resp, extra_ok=None):
        if 300 <= resp.status_code < 400:
            location = resp.headers.get("Location", "")
            return ExecutionError(
                UPSTREAM_ERROR,
                f"Zapier NLA API shut down (upstream {resp.status_code} to "
                f"{location or 'unknown'}); use Zapier MCP instead",
            )
        return super()._classify_response(resp, extra_ok)


class ZapierNLAAdapter:
    def __init__(self):
        self._http_factory = lambda session=None: NLAHTTPClient(
            base_url=API_BASE, session=session
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "zapier_nla.list_actions", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "zapier_nla.list_actions": self._list_actions,
            "zapier_nla.execute_action": self._execute_action,
            "zapier_nla.preview_action": self._preview_action,
            "zapier_nla.get_execution_log": self._get_execution_log,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def _http(self, credentials: dict) -> tuple[HTTPClient, dict]:
        api_key = credentials.get("api_key", "")
        if not api_key:
            raise ExecutionError(INVALID_TOKEN, "missing api_key in credentials")
        headers = {"X-API-Key": api_key, "Content-Type": "application/json"}
        return self._http_factory(), headers

    def _list_actions(self, params: dict, credentials: dict) -> dict:
        """List exposed Zapier NLA actions for the authenticated user.

        The ``/exposed/`` endpoint is not formally documented as paginated
        (the set is bounded by the user's manual selections in the Zapier
        dashboard), but ``page_size`` and ``cursor`` are passed through if
        the caller supplies them, and ``next_cursor`` is surfaced from the
        response when present.
        """
        http, headers = self._http(credentials)
        query: dict[str, str] = {}
        if params.get("page_size"):
            query["page_size"] = str(params["page_size"])
        if params.get("cursor"):
            query["cursor"] = params["cursor"]
        resp = http.get_json("/exposed/", params=query or None, headers=headers)
        actions = resp.get("results", [])
        return {
            "actions": [
                {
                    "id": action["id"],
                    "description": action.get("description", ""),
                    "params": action.get("params", {}),
                }
                for action in actions
            ],
            "next_cursor": resp.get("next_cursor"),
        }

    def _execute_action(self, params: dict, credentials: dict) -> dict:
        """Execute a Zapier NLA action in 'guess' mode (AI fills parameters)."""
        action_id = params.get("action_id")
        if not action_id:
            raise ExecutionError(BAD_REQUEST, "action_id is required")

        instructions = params.get("instructions", "")
        if not instructions:
            raise ExecutionError(BAD_REQUEST, "instructions is required")

        body = {"instructions": instructions}
        if params.get("preview_only"):
            body["preview_only"] = True

        http, headers = self._http(credentials)
        resp = (
            http.post_json(
                f"/exposed/{path_segment(action_id)}/execute/",
                json=body,
                headers=headers,
            )
            or {}
        )
        return {
            "action_id": action_id,
            "status": resp.get("status", ""),
            "result": resp.get("result", {}),
            "action_used": resp.get("action_used", ""),
            "input_params": resp.get("input_params", {}),
            "review_url": resp.get("review_url", ""),
        }

    def _preview_action(self, params: dict, credentials: dict) -> dict:
        """Preview a Zapier NLA action execution (confirm mode).

        Returns what the action would do without actually executing it.
        """
        action_id = params.get("action_id")
        if not action_id:
            raise ExecutionError(BAD_REQUEST, "action_id is required")

        instructions = params.get("instructions", "")
        if not instructions:
            raise ExecutionError(BAD_REQUEST, "instructions is required")

        body = {"instructions": instructions, "preview_only": True}

        http, headers = self._http(credentials)
        resp = (
            http.post_json(
                f"/exposed/{path_segment(action_id)}/execute/",
                json=body,
                headers=headers,
            )
            or {}
        )
        return {
            "action_id": action_id,
            "status": "preview",
            "input_params": resp.get("input_params", {}),
            "review_url": resp.get("review_url", ""),
            "action_used": resp.get("action_used", ""),
        }

    def _get_execution_log(self, params: dict, credentials: dict) -> dict:
        """Get the execution log for a specific action execution."""
        execution_log_id = params.get("execution_log_id")
        if not execution_log_id:
            raise ExecutionError(BAD_REQUEST, "execution_log_id is required")

        http, headers = self._http(credentials)
        resp = http.get_json(
            f"/execution-log/{path_segment(execution_log_id)}/", headers=headers
        )
        return {
            "id": resp.get("id", ""),
            "action_used": resp.get("action_used", ""),
            "input_params": resp.get("input_params", {}),
            "result": resp.get("result", {}),
            "status": resp.get("status", ""),
        }
