"""Fitbit connector adapter — pure business logic, no gRPC/proto.

Fitbit Web API v1. Auth: OAuth2 Bearer token. Base path uses ``-`` for the
current authenticated user. Date params follow ``YYYY-MM-DD``.

Docs: https://dev.fitbit.com/build/reference/web-api/
"""

from typing import Any
from urllib.parse import parse_qsl, urlsplit

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    probe_verify,
)

API_BASE = "https://api.fitbit.com/1/user/-"
SLEEP_API_BASE = "https://api.fitbit.com/1.2/user/-"

_INTRADAY_DETAIL_LEVELS = {"1sec", "1min", "5min", "15min"}
_SORT_VALUES = {"asc", "desc"}
_CURSOR_KEYS = {"beforeDate", "afterDate", "sort", "limit", "offset"}


class FitbitAdapter:
    def __init__(self):
        self._http_factory = lambda session=None: HTTPClient(
            base_url=API_BASE, session=session
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "fitbit.get_profile", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "fitbit.get_profile": self._get_profile,
            "fitbit.get_daily_activity_summary": self._get_daily_activity_summary,
            "fitbit.list_activity_logs": self._list_activity_logs,
            "fitbit.get_sleep_log": self._get_sleep_log,
            "fitbit.list_sleep_logs": self._list_sleep_logs,
            "fitbit.get_heart_rate_intraday": self._get_heart_rate_intraday,
            "fitbit.get_steps_time_series": self._get_steps_time_series,
            "fitbit.get_body_weight": self._get_body_weight,
            "fitbit.log_water": self._log_water,
            "fitbit.list_devices": self._list_devices,
            "fitbit.get_lifetime_stats": self._get_lifetime_stats,
            "fitbit.get_heart_rate_time_series": self._get_heart_rate_time_series,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def _http(self, credentials: dict) -> tuple[HTTPClient, dict]:
        token = credentials.get("access_token")
        if not token:
            raise ExecutionError(BAD_REQUEST, "missing access_token in credentials")
        return self._http_factory(), {
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
        }

    # -- Profile --------------------------------------------------------------

    def _get_profile(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        payload = http.get_json("/profile.json", headers=headers)
        return {"user": payload.get("user", {})}

    # -- Activity -------------------------------------------------------------

    def _get_daily_activity_summary(self, params: dict, credentials: dict) -> dict:
        date = _required_date(params, "date")
        http, headers = self._http(credentials)
        payload = http.get_json(f"/activities/date/{date}.json", headers=headers)
        return {
            "summary": payload.get("summary", {}),
            "goals": payload.get("goals", {}),
            "activities": payload.get("activities", []),
        }

    def _list_activity_logs(self, params: dict, credentials: dict) -> dict:
        url = f"{API_BASE}/activities/list.json"
        query = _list_query(params, url, "list_activity_logs")
        http, headers = self._http(credentials)
        payload = http.get_json(url, params=query, headers=headers)
        return {
            "activities": payload.get("activities", []),
            "pagination": payload.get("pagination", {}),
        }

    def _get_steps_time_series(self, params: dict, credentials: dict) -> dict:
        base_date = _required_date(params, "base_date")
        end_date = _required_date(params, "end_date")
        http, headers = self._http(credentials)
        payload = http.get_json(
            f"/activities/steps/date/{base_date}/{end_date}.json", headers=headers
        )
        return {"steps": payload.get("activities-steps", [])}

    # -- Sleep ----------------------------------------------------------------

    def _get_sleep_log(self, params: dict, credentials: dict) -> dict:
        date = _required_date(params, "date")
        http, headers = self._http(credentials)
        payload = http.get_json(
            f"{SLEEP_API_BASE}/sleep/date/{date}.json", headers=headers
        )
        return {
            "sleep": payload.get("sleep", []),
            "summary": payload.get("summary", {}),
        }

    def _list_sleep_logs(self, params: dict, credentials: dict) -> dict:
        url = f"{SLEEP_API_BASE}/sleep/list.json"
        query = _list_query(params, url, "list_sleep_logs")
        http, headers = self._http(credentials)
        payload = http.get_json(url, params=query, headers=headers)
        return {
            "sleep": payload.get("sleep", []),
            "pagination": payload.get("pagination", {}),
        }

    # -- Heart rate -----------------------------------------------------------

    def _get_heart_rate_intraday(self, params: dict, credentials: dict) -> dict:
        date = _required_date(params, "date")
        detail_level = params.get("detail_level", "1min")
        if detail_level not in _INTRADAY_DETAIL_LEVELS:
            raise ExecutionError(
                BAD_REQUEST,
                f"detail_level must be one of {sorted(_INTRADAY_DETAIL_LEVELS)}",
            )

        path = f"/activities/heart/date/{date}/1d/{detail_level}"
        start_time = params.get("start_time")
        end_time = params.get("end_time")
        if start_time or end_time:
            if not (start_time and end_time):
                raise ExecutionError(
                    BAD_REQUEST, "start_time and end_time must be given together"
                )
            _validate_time(str(start_time), "start_time")
            _validate_time(str(end_time), "end_time")
            path += f"/time/{start_time}/{end_time}"

        http, headers = self._http(credentials)
        payload = http.get_json(f"{path}.json", headers=headers)
        return {
            "activities_heart": payload.get("activities-heart", []),
            "activities_heart_intraday": payload.get("activities-heart-intraday", {}),
        }

    # -- Body -----------------------------------------------------------------

    def _get_body_weight(self, params: dict, credentials: dict) -> dict:
        date = _required_date(params, "date")
        http, headers = self._http(credentials)
        payload = http.get_json(f"/body/log/weight/date/{date}.json", headers=headers)
        return {"weight": payload.get("weight", [])}

    # -- Nutrition (write) ----------------------------------------------------

    def _log_water(self, params: dict, credentials: dict) -> dict:
        date = _required_date(params, "date")
        amount = params.get("amount")
        if amount is None:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: amount")
        try:
            amount_value = float(amount)
        except (TypeError, ValueError) as exc:
            raise ExecutionError(BAD_REQUEST, "amount must be numeric") from exc
        if amount_value <= 0:
            raise ExecutionError(BAD_REQUEST, "amount must be positive")

        unit = params.get("unit", "ml")
        if unit not in {"ml", "fl oz", "cup"}:
            raise ExecutionError(BAD_REQUEST, "unit must be one of: ml, fl oz, cup")

        query: dict[str, str] = {
            "date": date,
            "amount": _format_amount(amount_value),
            "unit": unit,
        }
        http, headers = self._http(credentials)
        payload = http.post_json("/foods/log/water.json", params=query, headers=headers)
        return {"water_log": payload.get("waterLog", {}) if payload else {}}

    # -- Devices --------------------------------------------------------------

    def _list_devices(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        payload = http.request("GET", "/devices.json", headers=headers)
        # /devices.json returns a top-level JSON array — wrap it.
        data: Any = payload.json() if payload.content else []
        if isinstance(data, list):
            return {"devices": data}
        return {"devices": data.get("devices", []) if isinstance(data, dict) else []}

    # -- Lifetime / time-series ----------------------------------------------

    def _get_lifetime_stats(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        payload = http.get_json("/activities.json", headers=headers)
        return {
            "best": payload.get("best", {}),
            "lifetime": payload.get("lifetime", {}),
        }

    def _get_heart_rate_time_series(self, params: dict, credentials: dict) -> dict:
        base_date = _required_date(params, "base_date")
        end_date = _required_date(params, "end_date")
        http, headers = self._http(credentials)
        payload = http.get_json(
            f"/activities/heart/date/{base_date}/{end_date}.json", headers=headers
        )
        return {"activities_heart": payload.get("activities-heart", [])}


# ---- Module helpers ---------------------------------------------------------


def _required_date(params: dict, name: str) -> str:
    value = params.get(name)
    if value in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    value = str(value)
    _validate_date(value, name)
    return value


def _validate_date(value: str, name: str) -> None:
    if value == "today":
        return
    if len(value) != 10 or value[4] != "-" or value[7] != "-":
        raise ExecutionError(BAD_REQUEST, f"{name} must be YYYY-MM-DD (got {value!r})")
    try:
        int(value[0:4])
        int(value[5:7])
        int(value[8:10])
    except ValueError as exc:
        raise ExecutionError(
            BAD_REQUEST, f"{name} must be YYYY-MM-DD (got {value!r})"
        ) from exc


def _validate_time(value: str, name: str) -> None:
    if (
        len(value) != 5
        or value[2] != ":"
        or not (value[:2].isdigit() and value[3:].isdigit())
        or int(value[:2]) > 23
        or int(value[3:]) > 59
    ):
        raise ExecutionError(BAD_REQUEST, f"{name} must be HH:mm (got {value!r})")


def _list_query(params: dict, url: str, name: str) -> dict[str, str]:
    cursor = params.get("cursor")
    if cursor:
        return _cursor_query(str(cursor), url)

    before_date = params.get("before_date")
    after_date = params.get("after_date")
    if not before_date and not after_date:
        raise ExecutionError(
            BAD_REQUEST, f"{name} requires either before_date or after_date"
        )
    if params.get("offset", 0) not in (0, "0"):
        raise ExecutionError(
            BAD_REQUEST, "offset must be 0; pass pagination.next as cursor to page"
        )

    sort = params.get("sort", "desc" if before_date else "asc")
    if sort not in _SORT_VALUES:
        raise ExecutionError(BAD_REQUEST, f"sort must be one of {sorted(_SORT_VALUES)}")

    query: dict[str, str] = {
        "sort": sort,
        "limit": str(_clamp(params.get("limit", 20), 1, 100)),
        "offset": "0",
    }
    if before_date:
        _validate_date(before_date, "before_date")
        query["beforeDate"] = before_date
    if after_date:
        _validate_date(after_date, "after_date")
        query["afterDate"] = after_date
    return query


def _cursor_query(cursor: str, url: str) -> dict[str, str]:
    parsed = urlsplit(cursor)
    if f"{parsed.scheme}://{parsed.netloc}{parsed.path}" != url:
        raise ExecutionError(
            BAD_REQUEST, "cursor must be the pagination.next or previous URL"
        )
    query = dict(parse_qsl(parsed.query))
    if not set(query) <= _CURSOR_KEYS:
        raise ExecutionError(BAD_REQUEST, "cursor has unexpected query parameters")
    return query


def _clamp(value, low: int, high: int) -> int:
    n = int(value) if value is not None else low
    return max(low, min(n, high))


def _format_amount(value: float) -> str:
    if value == int(value):
        return str(int(value))
    return f"{value:g}"
