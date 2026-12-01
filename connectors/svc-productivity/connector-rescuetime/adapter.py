"""RescueTime connector adapter — pure business logic, no gRPC/proto.

RescueTime Analytic Data API. Auth: ``?key=<api_token>`` on every request
(the API does not honor ``Authorization`` headers). Default response format
is XML — every request adds ``format=json``.

Docs: https://www.rescuetime.com/anapi/manage
"""

import re
from datetime import datetime, timezone
from typing import Any

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    NOT_FOUND,
    probe_verify,
)

API_BASE = "https://www.rescuetime.com/anapi"
SOURCE_NAME = "constellation"

_LOCAL_DATETIME_RE = re.compile(
    r"^(\d{4}-\d{2}-\d{2})[T ](\d{2}:\d{2})(:\d{2})?(\.\d+)?(Z|[+-]\d{2}:?\d{2})?$"
)


class RescueTimeAdapter:
    def __init__(self):
        self._http_factory = lambda session=None: HTTPClient(
            base_url=API_BASE, session=session
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "rescuetime.get_summary", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "rescuetime.get_summary": self._get_summary,
            "rescuetime.list_activities": self._list_activities,
            "rescuetime.get_productivity_breakdown": self._get_productivity_breakdown,
            "rescuetime.get_categories_breakdown": self._get_categories_breakdown,
            "rescuetime.get_activities_breakdown": self._get_activities_breakdown,
            "rescuetime.get_overview_breakdown": self._get_overview_breakdown,
            "rescuetime.get_document_breakdown": self._get_document_breakdown,
            "rescuetime.get_efficiency": self._get_efficiency,
            "rescuetime.list_alerts": self._list_alerts,
            "rescuetime.list_alert_definitions": self._list_alert_definitions,
            "rescuetime.list_highlights": self._list_highlights,
            "rescuetime.create_highlight": self._create_highlight,
            "rescuetime.list_offline_time": self._list_offline_time,
            "rescuetime.log_offline_time": self._log_offline_time,
            "rescuetime.start_focustime": self._start_focustime,
            "rescuetime.end_focustime": self._end_focustime,
            "rescuetime.list_focustime_sessions": self._list_focustime_sessions,
            "rescuetime.list_focustime_started": self._list_focustime_started,
            "rescuetime.list_focustime_ended": self._list_focustime_ended,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    # -- HTTP plumbing -------------------------------------------------------

    def _http(self, credentials: dict) -> tuple[HTTPClient, dict, dict]:
        key = credentials.get("api_key")
        if not key:
            raise ExecutionError(BAD_REQUEST, "missing api_key in credentials")
        # RescueTime requires the key in the query string and ignores
        # Authorization headers. ``format=json`` is mandatory — the default
        # is XML which our SDK does not parse.
        base_query = {"key": key, "format": "json"}
        headers = {"Accept": "application/json"}
        return self._http_factory(), base_query, headers

    def _merged_query(self, base_query: dict, extra: dict | None) -> dict:
        # Returns a new dict combining the auth/format query params with the
        # caller's extras. Keeping ``key`` out of the path means logging
        # middleware that records URLs only sees query params, never embedded
        # credentials in the route itself.
        merged = dict(base_query)
        if extra:
            for k, v in extra.items():
                if v is None:
                    continue
                merged[k] = v
        return merged

    # -- Summary / Daily feed ------------------------------------------------

    def _get_summary(self, params: dict, credentials: dict) -> dict:
        http, base_query, headers = self._http(credentials)
        payload = http.get_json(
            "/daily_summary_feed",
            params=self._merged_query(base_query, None),
            headers=headers,
        )
        return {"days": payload or []}

    # -- /data endpoints -----------------------------------------------------

    def _data_call(
        self,
        params: dict,
        credentials: dict,
        *,
        restrict_kind: str | None,
        extra_keys: tuple[str, ...] = (),
    ) -> dict:
        http, base_query, headers = self._http(credentials)
        query: dict[str, Any] = {}
        if restrict_kind is not None:
            query["restrict_kind"] = restrict_kind
        # ``perspective`` defaults to "rank" upstream; pass through if set.
        if params.get("perspective"):
            query["perspective"] = params["perspective"]
        if params.get("resolution_time"):
            query["resolution_time"] = params["resolution_time"]
        # ``begin`` / ``end`` are exposed on the typed breakdowns; the raw
        # list_activities uses ``restrict_begin`` / ``restrict_end``.
        if params.get("begin"):
            query["restrict_begin"] = params["begin"]
        if params.get("end"):
            query["restrict_end"] = params["end"]
        for k in (
            "restrict_begin",
            "restrict_end",
            "restrict_thing",
            "restrict_thingy",
            "restrict_source_type",
            "restrict_schedule_id",
        ) + extra_keys:
            if params.get(k) is not None:
                query[k] = params[k]
        # list_activities passes its own ``restrict_kind`` through.
        if restrict_kind is None and params.get("restrict_kind"):
            query["restrict_kind"] = params["restrict_kind"]
        payload = http.get_json(
            "/data",
            params=self._merged_query(base_query, query),
            headers=headers,
        )
        return _reshape_data(payload)

    def _list_activities(self, params: dict, credentials: dict) -> dict:
        return self._data_call(params, credentials, restrict_kind=None)

    def _get_productivity_breakdown(self, params: dict, credentials: dict) -> dict:
        return self._data_call(params, credentials, restrict_kind="productivity")

    def _get_categories_breakdown(self, params: dict, credentials: dict) -> dict:
        return self._data_call(params, credentials, restrict_kind="category")

    def _get_activities_breakdown(self, params: dict, credentials: dict) -> dict:
        return self._data_call(params, credentials, restrict_kind="activity")

    def _get_overview_breakdown(self, params: dict, credentials: dict) -> dict:
        return self._data_call(params, credentials, restrict_kind="overview")

    def _get_document_breakdown(self, params: dict, credentials: dict) -> dict:
        return self._data_call(params, credentials, restrict_kind="document")

    def _get_efficiency(self, params: dict, credentials: dict) -> dict:
        # Upstream only accepts restrict_kind=efficiency with perspective=interval.
        return self._data_call(
            {**params, "perspective": "interval"},
            credentials,
            restrict_kind="efficiency",
        )

    # -- Alerts / Highlights -------------------------------------------------

    def _alerts_feed(self, params: dict, credentials: dict, op: str) -> Any:
        http, base_query, headers = self._http(credentials)
        query: dict[str, Any] = {"op": op}
        if params.get("alert_id") is not None:
            query["alert_id"] = _int_param(params, "alert_id")
        return http.get_json(
            "/alerts_feed",
            params=self._merged_query(base_query, query),
            headers=headers,
        )

    def _list_alerts(self, params: dict, credentials: dict) -> dict:
        return {"alerts": self._alerts_feed(params, credentials, "status") or []}

    def _list_alert_definitions(self, params: dict, credentials: dict) -> dict:
        return {"alerts": self._alerts_feed(params, credentials, "list") or []}

    def _list_highlights(self, params: dict, credentials: dict) -> dict:
        http, base_query, headers = self._http(credentials)
        payload = http.get_json(
            "/highlights_feed",
            params=self._merged_query(base_query, None),
            headers=headers,
        )
        return {"highlights": payload or []}

    def _create_highlight(self, params: dict, credentials: dict) -> dict:
        description = _required(params, "description")
        http, base_query, headers = self._http(credentials)
        # /highlights_post takes its fields in the query string with no body.
        highlight = {
            "highlight_date": params.get("date")
            or datetime.now(timezone.utc).date().isoformat(),
            "description": str(description)[:255],
            "source": params.get("source") or SOURCE_NAME,
        }
        resp = http.post(
            "/highlights_post",
            params=self._merged_query(base_query, highlight),
            headers=headers,
        )
        body = _safe_json(resp)
        return {"ok": True, "highlight": body or highlight}

    # -- Offline time --------------------------------------------------------

    def _list_offline_time(self, params: dict, credentials: dict) -> dict:
        http, base_query, headers = self._http(credentials)
        extra: dict[str, Any] = {}
        for k in ("start_time", "end_time"):
            if params.get(k):
                extra[k] = params[k]
        try:
            payload = http.get_json(
                "/offline_time_feed",
                params=self._merged_query(base_query, extra),
                headers=headers,
            )
        except ExecutionError as exc:
            if exc.code != NOT_FOUND:
                raise
            raise ExecutionError(
                NOT_FOUND,
                "RescueTime no longer serves /offline_time_feed; use "
                "rescuetime.list_activities with restrict_source_type=offline",
            ) from exc
        return {"offline_time": payload or []}

    def _log_offline_time(self, params: dict, credentials: dict) -> dict:
        start_time = _required(params, "start_time")
        activity_name = _required(params, "activity_name")
        end_time = params.get("end_time")
        duration = params.get("duration")
        if not end_time and duration is None:
            raise ExecutionError(BAD_REQUEST, "provide either end_time or duration")
        body: dict[str, Any] = {
            "start_time": _offline_timestamp("start_time", start_time),
            "activity_name": str(activity_name)[:255],
        }
        if end_time:
            body["end_time"] = _offline_timestamp("end_time", end_time)
        else:
            minutes = _int_param(params, "duration")
            if not 1 <= minutes <= 240:
                raise ExecutionError(
                    BAD_REQUEST, "duration must be between 1 and 240 minutes"
                )
            body["duration"] = minutes
        if params.get("activity_details") is not None:
            body["activity_details"] = str(params["activity_details"])[:255]
        http, base_query, headers = self._http(credentials)
        resp = http.post(
            "/offline_time_post",
            params=self._merged_query(base_query, None),
            json=body,
            headers=headers,
        )
        return {"ok": True, "offline_time": _safe_json(resp) or body}

    # -- FocusTime -----------------------------------------------------------

    _FOCUSTIME_DURATIONS = {
        -1,
        15,
        30,
        45,
        60,
        75,
        90,
        105,
        120,
        150,
        180,
        240,
        300,
        360,
        420,
        480,
    }

    def _start_focustime(self, params: dict, credentials: dict) -> dict:
        if "duration" not in params or params["duration"] is None:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: duration")
        duration = int(params["duration"])
        if duration not in self._FOCUSTIME_DURATIONS:
            raise ExecutionError(
                BAD_REQUEST,
                "duration must be one of -1, 15, 30, 45, 60, 75, 90, 105, 120, "
                "150, 180, 240, 300, 360, 420, 480",
            )
        http, base_query, headers = self._http(credentials)
        # Endpoint takes ``duration`` as a query parameter.
        resp = http.post(
            "/start_focustime",
            params=self._merged_query(base_query, {"duration": str(duration)}),
            headers=headers,
        )
        body = _safe_json(resp) or {}
        started_at = body.get("started_at") or _now_iso()
        result: dict[str, Any] = {"ok": True, "started_at": started_at}
        if "expires_at" in body:
            result["expires_at"] = body["expires_at"]
        return result

    def _end_focustime(self, params: dict, credentials: dict) -> dict:
        http, base_query, headers = self._http(credentials)
        http.post(
            "/end_focustime",
            params=self._merged_query(base_query, None),
            headers=headers,
        )
        return {"ok": True}

    def _list_focustime_sessions(self, params: dict, credentials: dict) -> dict:
        started = self._focustime_feed(credentials, "/focustime_started_feed")
        ended = self._focustime_feed(credentials, "/focustime_ended_feed")
        return {"sessions": _merge_focustime(started, ended)}

    def _focustime_feed(self, credentials: dict, path: str) -> list:
        http, base_query, headers = self._http(credentials)
        payload = http.get_json(
            path,
            params=self._merged_query(base_query, None),
            headers=headers,
        )
        return payload or []

    def _list_focustime_started(self, params: dict, credentials: dict) -> dict:
        return {"events": self._focustime_feed(credentials, "/focustime_started_feed")}

    def _list_focustime_ended(self, params: dict, credentials: dict) -> dict:
        return {"events": self._focustime_feed(credentials, "/focustime_ended_feed")}


# ---- Module helpers ---------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _int_param(params: dict, name: str) -> int:
    value = params[name]
    if isinstance(value, bool):
        raise ExecutionError(BAD_REQUEST, f"{name} must be an integer")
    try:
        return int(value)
    except (TypeError, ValueError):
        raise ExecutionError(BAD_REQUEST, f"{name} must be an integer") from None


def _offline_timestamp(name: str, value: Any) -> str:
    """Convert to the ``YYYY-MM-DD HH:MM:SS`` form /offline_time_post expects.

    Upstream reads the value in the account timezone, so any offset is dropped
    rather than converted.
    """
    match = _LOCAL_DATETIME_RE.match(str(value).strip())
    if not match:
        raise ExecutionError(BAD_REQUEST, f"{name} must look like YYYY-MM-DD HH:MM:SS")
    date, hour_minute, seconds = match.group(1), match.group(2), match.group(3)
    return f"{date} {hour_minute}{seconds or ':00'}"


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _safe_json(resp) -> Any:
    if not getattr(resp, "content", None):
        return None
    try:
        return resp.json()
    except ValueError:
        return None


def _reshape_data(payload: Any) -> dict:
    """Reshape RescueTime ``/data`` responses from positional rows to objects.

    Upstream returns ``{"row_headers": [...], "rows": [[...], ...]}``. Agents
    don't know the column order, so map each row to a dict keyed by header.
    """
    if not isinstance(payload, dict):
        return {"rows": []}
    headers = payload.get("row_headers") or []
    rows = payload.get("rows") or []
    reshaped = []
    for row in rows:
        if not isinstance(row, (list, tuple)):
            continue
        item = {}
        for i, header in enumerate(headers):
            item[str(header)] = row[i] if i < len(row) else None
        reshaped.append(item)
    out: dict[str, Any] = {"rows": reshaped}
    if payload.get("notes"):
        out["notes"] = payload["notes"]
    if payload.get("row_headers"):
        out["row_headers"] = payload["row_headers"]
    return out


def _merge_focustime(started: list, ended: list) -> list:
    """Pair started/ended FocusTime feed entries into sessions.

    The two endpoints are independent feeds. Pair by timestamp order; if a
    session has no matching ``ended`` row (still running) ``ended_at`` is
    None.
    """

    def ts(entry: Any) -> str:
        if isinstance(entry, dict):
            return str(
                entry.get("created_at")
                or entry.get("started_at")
                or entry.get("triggered_at")
                or ""
            )
        return ""

    starts = sorted([e for e in (started or []) if isinstance(e, dict)], key=ts)
    ends = sorted([e for e in (ended or []) if isinstance(e, dict)], key=ts)
    sessions = []
    for i, s in enumerate(starts):
        started_at = ts(s) or None
        ended_at = ts(ends[i]) if i < len(ends) else None
        duration_minutes = (
            s.get("duration") if isinstance(s.get("duration"), int) else None
        )
        sessions.append(
            {
                "started_at": started_at,
                "ended_at": ended_at,
                "duration_minutes": duration_minutes,
            }
        )
    return sessions
