"""Strava connector adapter — pure business logic, no gRPC/proto.

Strava REST API v3. Auth: OAuth 2.0 bearer (access_token); refresh handled by
the backend. Rate limits: 200 req / 15 min and 2000 req / day per app.

Docs: https://developers.strava.com/docs/reference/
"""

import math
import re
from typing import Any

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    probe_verify,
)

from capabilities import ACTIVITY_STREAM_KEYS, ACTIVITY_TAGS, SEGMENT_STREAM_KEYS

API_BASE = "https://www.strava.com/api/v3"


class StravaAdapter:
    def __init__(self):
        self._http_factory = lambda session=None: HTTPClient(
            base_url=API_BASE, session=session
        )

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "strava.get_athlete": self._get_athlete,
            "strava.list_activities": self._list_activities,
            "strava.get_activity": self._get_activity,
            "strava.update_activity": self._update_activity,
            "strava.list_segments": self._list_segments,
            "strava.get_segment": self._get_segment,
            "strava.list_routes": self._list_routes,
            "strava.list_clubs": self._list_clubs,
            "strava.get_athlete_stats": self._get_athlete_stats,
            "strava.get_athlete_zones": self._get_athlete_zones,
            "strava.update_athlete": self._update_athlete,
            "strava.create_activity": self._create_activity,
            "strava.list_activity_comments": self._list_activity_comments,
            "strava.list_activity_kudoers": self._list_activity_kudoers,
            "strava.list_activity_laps": self._list_activity_laps,
            "strava.get_activity_zones": self._get_activity_zones,
            "strava.get_activity_streams": self._get_activity_streams,
            "strava.get_club": self._get_club,
            "strava.get_gear": self._get_gear,
            "strava.get_route": self._get_route,
            "strava.get_route_streams": self._get_route_streams,
            "strava.list_segment_efforts": self._list_segment_efforts,
            "strava.get_segment_effort": self._get_segment_effort,
            "strava.get_segment_effort_streams": self._get_segment_effort_streams,
            "strava.explore_segments": self._explore_segments,
            "strava.star_segment": self._star_segment,
            "strava.get_segment_streams": self._get_segment_streams,
            "strava.get_upload": self._get_upload,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "strava.get_athlete", credentials)

    def _http(self, credentials: dict, retry: bool = True) -> tuple[HTTPClient, dict]:
        token = credentials.get("access_token")
        if not token:
            raise ExecutionError(BAD_REQUEST, "missing access_token in credentials")
        http = self._http_factory()
        if not retry:
            http.max_retries = 0
        return http, {
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
        }

    @staticmethod
    def _page_query(params: dict, default_per_page: int = 30) -> dict:
        query: dict[str, str] = {
            "per_page": str(_clamp(params.get("per_page", default_per_page), 1, 200)),
        }
        page = params.get("page")
        if page is not None:
            query["page"] = str(_clamp(page, 1, 1_000_000))
        return query

    # -- Athlete --------------------------------------------------------------

    def _get_athlete(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        payload = http.get_json("/athlete", headers=headers)
        return {"athlete": payload or {}}

    def _get_athlete_stats(self, params: dict, credentials: dict) -> dict:
        athlete_id = _path_id(params, "athlete_id")
        http, headers = self._http(credentials)
        payload = http.get_json(f"/athletes/{athlete_id}/stats", headers=headers)
        return {"stats": payload or {}}

    def _get_athlete_zones(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        payload = http.get_json("/athlete/zones", headers=headers)
        return {"zones": payload or {}}

    def _update_athlete(self, params: dict, credentials: dict) -> dict:
        weight = _number(_required(params, "weight"), "weight")
        if weight <= 0:
            raise ExecutionError(BAD_REQUEST, "weight must be greater than 0")
        http, headers = self._http(credentials)
        resp = http.put("/athlete", params={"weight": str(weight)}, headers=headers)
        payload = resp.json() if resp.content else {}
        return {"athlete": payload or {}}

    # -- Activities -----------------------------------------------------------

    def _list_activities(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        query = self._page_query(params)
        if params.get("before") is not None:
            query["before"] = str(_integer(params["before"], "before"))
        if params.get("after") is not None:
            query["after"] = str(_integer(params["after"], "after"))
        payload = http.get_json("/athlete/activities", params=query, headers=headers)
        return {"activities": payload or []}

    def _get_activity(self, params: dict, credentials: dict) -> dict:
        activity_id = _path_id(params, "activity_id")
        http, headers = self._http(credentials)
        query: dict[str, str] = {}
        if params.get("include_all_efforts") is not None:
            query["include_all_efforts"] = (
                "true" if params["include_all_efforts"] else "false"
            )
        payload = http.get_json(
            f"/activities/{activity_id}",
            params=query or None,
            headers=headers,
        )
        return {"activity": payload or {}}

    def _update_activity(self, params: dict, credentials: dict) -> dict:
        activity_id = _path_id(params, "activity_id")
        http, headers = self._http(credentials)

        data: dict[str, Any] = {}
        for field in (
            "commute",
            "name",
            "description",
            "gear_id",
            "sport_type",
            "trainer",
            "hide_from_home",
        ):
            if params.get(field) is not None:
                data[field] = params[field]
        if params.get("tags") is not None:
            data["tags"] = _tags(params)

        if not data:
            raise ExecutionError(
                BAD_REQUEST, "update_activity requires at least one field"
            )

        resp = http.request(
            "PUT",
            f"/activities/{activity_id}",
            json=data,
            headers=headers,
        )
        payload = resp.json() if resp.content else {}
        return {"activity": payload or {}}

    def _create_activity(self, params: dict, credentials: dict) -> dict:
        form: dict[str, str] = {
            "name": str(_required(params, "name")),
            "sport_type": str(_required(params, "sport_type")),
            "start_date_local": str(_required(params, "start_date_local")),
            "elapsed_time": str(
                _integer(_required(params, "elapsed_time"), "elapsed_time")
            ),
        }
        if params.get("description") is not None:
            form["description"] = str(params["description"])
        if params.get("distance") is not None:
            form["distance"] = str(_number(params["distance"], "distance"))
        for flag in ("trainer", "commute"):
            if params.get(flag) is not None:
                form[flag] = "1" if params[flag] else "0"
        if params.get("tags") is not None:
            if "commute" in form:
                raise ExecutionError(
                    BAD_REQUEST, "tags cannot be combined with commute"
                )
            for tag, enabled in _tags(params).items():
                form[f"tags[{tag}]"] = "true" if enabled else "false"
        http, headers = self._http(credentials, retry=False)
        resp = http.post("/activities", data=form, headers=headers)
        payload = resp.json() if resp.content else {}
        return {"activity": payload or {}}

    def _list_activity_comments(self, params: dict, credentials: dict) -> dict:
        activity_id = _path_id(params, "activity_id")
        http, headers = self._http(credentials)
        query = {"page_size": str(_clamp(params.get("page_size", 30), 1, 200))}
        if params.get("after_cursor"):
            query["after_cursor"] = str(params["after_cursor"])
        payload = http.get_json(
            f"/activities/{activity_id}/comments", params=query, headers=headers
        )
        return {"comments": payload or []}

    def _list_activity_kudoers(self, params: dict, credentials: dict) -> dict:
        activity_id = _path_id(params, "activity_id")
        http, headers = self._http(credentials)
        query = self._page_query(params)
        payload = http.get_json(
            f"/activities/{activity_id}/kudos", params=query, headers=headers
        )
        return {"athletes": payload or []}

    def _list_activity_laps(self, params: dict, credentials: dict) -> dict:
        activity_id = _path_id(params, "activity_id")
        http, headers = self._http(credentials)
        payload = http.get_json(f"/activities/{activity_id}/laps", headers=headers)
        return {"laps": payload or []}

    def _get_activity_zones(self, params: dict, credentials: dict) -> dict:
        activity_id = _path_id(params, "activity_id")
        http, headers = self._http(credentials)
        payload = http.get_json(f"/activities/{activity_id}/zones", headers=headers)
        return {"zones": payload or []}

    # -- Streams --------------------------------------------------------------

    def _streams(self, path: str, keys: list[str], credentials: dict) -> dict:
        http, headers = self._http(credentials)
        query = {"keys": ",".join(keys), "key_by_type": "true"}
        payload = http.get_json(path, params=query, headers=headers)
        return {"streams": payload or {}}

    def _get_activity_streams(self, params: dict, credentials: dict) -> dict:
        activity_id = _path_id(params, "activity_id")
        keys = _stream_keys(params, ACTIVITY_STREAM_KEYS)
        return self._streams(f"/activities/{activity_id}/streams", keys, credentials)

    def _get_segment_effort_streams(self, params: dict, credentials: dict) -> dict:
        effort_id = _path_id(params, "effort_id")
        keys = _stream_keys(params, ACTIVITY_STREAM_KEYS)
        return self._streams(f"/segment_efforts/{effort_id}/streams", keys, credentials)

    def _get_segment_streams(self, params: dict, credentials: dict) -> dict:
        segment_id = _path_id(params, "segment_id")
        keys = _stream_keys(params, SEGMENT_STREAM_KEYS)
        return self._streams(f"/segments/{segment_id}/streams", keys, credentials)

    def _get_route_streams(self, params: dict, credentials: dict) -> dict:
        route_id = _path_id(params, "route_id")
        http, headers = self._http(credentials)
        payload = http.get_json(f"/routes/{route_id}/streams", headers=headers)
        return {"streams": payload or []}

    # -- Segments -------------------------------------------------------------

    def _list_segments(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        query = self._page_query(params)
        payload = http.get_json("/segments/starred", params=query, headers=headers)
        return {"segments": payload or []}

    def _get_segment(self, params: dict, credentials: dict) -> dict:
        segment_id = _path_id(params, "segment_id")
        http, headers = self._http(credentials)
        payload = http.get_json(f"/segments/{segment_id}", headers=headers)
        return {"segment": payload or {}}

    def _explore_segments(self, params: dict, credentials: dict) -> dict:
        bounds = _required(params, "bounds")
        if not isinstance(bounds, (list, tuple)) or len(bounds) != 4:
            raise ExecutionError(
                BAD_REQUEST,
                "bounds must be [south_lat, west_lng, north_lat, east_lng]",
            )
        query = {"bounds": ",".join(str(_number(b, "bounds")) for b in bounds)}
        activity_type = params.get("activity_type")
        if activity_type is not None:
            if activity_type not in ("running", "riding"):
                raise ExecutionError(
                    BAD_REQUEST, "activity_type must be running or riding"
                )
            query["activity_type"] = activity_type
        for field in ("min_cat", "max_cat"):
            if params.get(field) is not None:
                query[field] = str(_clamp(params[field], 0, 5))
        http, headers = self._http(credentials)
        payload = http.get_json("/segments/explore", params=query, headers=headers)
        return {"segments": (payload or {}).get("segments") or []}

    def _star_segment(self, params: dict, credentials: dict) -> dict:
        segment_id = _path_id(params, "segment_id")
        starred = params.get("starred")
        if not isinstance(starred, bool):
            raise ExecutionError(BAD_REQUEST, "starred must be true or false")
        http, headers = self._http(credentials)
        resp = http.put(
            f"/segments/{segment_id}/starred",
            data={"starred": "true" if starred else "false"},
            headers=headers,
        )
        payload = resp.json() if resp.content else {}
        return {"segment": payload or {}}

    # -- Segment efforts ------------------------------------------------------

    def _list_segment_efforts(self, params: dict, credentials: dict) -> dict:
        segment_id = _path_id(params, "segment_id")
        query = {
            "segment_id": segment_id,
            "per_page": str(_clamp(params.get("per_page", 30), 1, 200)),
        }
        for field in ("start_date_local", "end_date_local"):
            if params.get(field):
                query[field] = str(params[field])
        http, headers = self._http(credentials)
        payload = http.get_json("/segment_efforts", params=query, headers=headers)
        return {"segment_efforts": payload or []}

    def _get_segment_effort(self, params: dict, credentials: dict) -> dict:
        effort_id = _path_id(params, "effort_id")
        http, headers = self._http(credentials)
        payload = http.get_json(f"/segment_efforts/{effort_id}", headers=headers)
        return {"segment_effort": payload or {}}

    # -- Routes ---------------------------------------------------------------

    def _list_routes(self, params: dict, credentials: dict) -> dict:
        athlete_id = _path_id(params, "athlete_id")
        http, headers = self._http(credentials)
        query = self._page_query(params)
        payload = http.get_json(
            f"/athletes/{athlete_id}/routes", params=query, headers=headers
        )
        return {"routes": payload or []}

    def _get_route(self, params: dict, credentials: dict) -> dict:
        route_id = _path_id(params, "route_id")
        http, headers = self._http(credentials)
        payload = http.get_json(f"/routes/{route_id}", headers=headers)
        return {"route": payload or {}}

    # -- Clubs ----------------------------------------------------------------

    def _list_clubs(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        query = self._page_query(params)
        payload = http.get_json("/athlete/clubs", params=query, headers=headers)
        return {"clubs": payload or []}

    def _get_club(self, params: dict, credentials: dict) -> dict:
        club_id = _path_id(params, "club_id")
        http, headers = self._http(credentials)
        payload = http.get_json(f"/clubs/{club_id}", headers=headers)
        return {"club": payload or {}}

    # -- Gear -----------------------------------------------------------------

    def _get_gear(self, params: dict, credentials: dict) -> dict:
        gear_id = _path_id(params, "gear_id")
        http, headers = self._http(credentials)
        payload = http.get_json(f"/gear/{gear_id}", headers=headers)
        return {"gear": payload or {}}

    # -- Uploads --------------------------------------------------------------

    def _get_upload(self, params: dict, credentials: dict) -> dict:
        upload_id = _path_id(params, "upload_id")
        http, headers = self._http(credentials)
        payload = http.get_json(f"/uploads/{upload_id}", headers=headers)
        return {"upload": payload or {}}


# ---- Module helpers ---------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


_PATH_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


def _path_id(params: dict, name: str) -> str:
    value = str(_required(params, name))
    if not _PATH_ID.match(value):
        raise ExecutionError(BAD_REQUEST, f"invalid {name}: {value!r}")
    return value


def _number(value: Any, name: str) -> float:
    if isinstance(value, bool):
        raise ExecutionError(BAD_REQUEST, f"{name} must be a number")
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ExecutionError(BAD_REQUEST, f"{name} must be a number") from None
    if not math.isfinite(number):
        raise ExecutionError(BAD_REQUEST, f"{name} must be a number")
    return number


def _integer(value: Any, name: str) -> int:
    if isinstance(value, bool):
        raise ExecutionError(BAD_REQUEST, f"{name} must be an integer")
    try:
        return int(value)
    except (TypeError, ValueError):
        raise ExecutionError(BAD_REQUEST, f"{name} must be an integer") from None


def _stream_keys(params: dict, allowed: list[str]) -> list[str]:
    keys = params.get("keys")
    if keys is None:
        return list(allowed)
    if not isinstance(keys, list) or not keys:
        raise ExecutionError(BAD_REQUEST, "keys must be a non-empty list")
    unknown = [k for k in keys if k not in allowed]
    if unknown:
        raise ExecutionError(BAD_REQUEST, f"unsupported stream keys: {unknown}")
    return list(dict.fromkeys(keys))


def _tags(params: dict) -> dict[str, bool]:
    tags = params["tags"]
    if not isinstance(tags, dict):
        raise ExecutionError(BAD_REQUEST, "tags must be an object of booleans")
    unknown = [t for t in tags if t not in ACTIVITY_TAGS]
    if unknown:
        raise ExecutionError(BAD_REQUEST, f"unsupported tags: {unknown}")
    return {t: bool(v) for t, v in tags.items()}


def _clamp(value, low: int, high: int) -> int:
    n = int(value) if value is not None else low
    return max(low, min(n, high))
