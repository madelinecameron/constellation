"""LastPass Enterprise Admin API adapter.

Calls the LastPass Enterprise API (https://lastpass.com/enterpriseapi.php).
All requests are POST with JSON body containing company ID, provisioning hash,
and a command name. This is an admin-only integration — no vault contents access.
"""

from datetime import datetime, timezone

from constellation_connector import (
    ExecutionError,
    HTTPClient,
    UPSTREAM_ERROR,
    INVALID_TOKEN,
    BAD_REQUEST,
    probe_verify,
)

API_URL = "https://lastpass.com/enterpriseapi.php"


class _LastPassHTTPClient(HTTPClient):
    """HTTPClient subclass that maps LastPass's body-level ``status: FAIL``.

    LastPass returns HTTP 200 even on logical failures; the real outcome is
    inside the JSON body. Override ``_classify_response`` so error mapping
    matches the rest of the connector ecosystem.
    """

    def _classify_response(self, resp, extra_ok=None):
        outcome = super()._classify_response(resp, extra_ok)
        if outcome is not None:
            return outcome
        try:
            body = resp.json()
        except ValueError:
            return None
        if isinstance(body, dict) and body.get("status") == "FAIL":
            error_msg = body.get("error", ["unknown error"])
            msg = error_msg[0] if isinstance(error_msg, list) else str(error_msg)
            if "authorization" in msg.lower() or "hash" in msg.lower():
                return ExecutionError(INVALID_TOKEN, msg)
            return ExecutionError(UPSTREAM_ERROR, msg)
        return None


class LastPassAdapter:
    def __init__(self):
        self._http = _LastPassHTTPClient(base_url=API_URL)

    def verify(self, credentials: dict) -> dict:
        return probe_verify(
            self, "lastpass.get_users", credentials, params={"page_size": 1}
        )

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "lastpass.get_users": self._get_users,
            "lastpass.add_user": self._add_user,
            "lastpass.delete_user": self._delete_user,
            "lastpass.get_groups": self._get_groups,
            "lastpass.add_user_to_group": self._add_user_to_group,
            "lastpass.remove_user_from_group": self._remove_user_from_group,
            "lastpass.reset_password": self._reset_password,
            "lastpass.disable_mfa": self._disable_mfa,
            "lastpass.get_activity": self._get_activity,
            "lastpass.get_shared_folders": self._get_shared_folders,
            "lastpass.get_detailed_shared_folders": self._get_detailed_shared_folders,
            "lastpass.update_user": self._update_user,
            "lastpass.reinvite_user": self._reinvite_user,
            "lastpass.disable_user": self._disable_user,
            "lastpass.enable_user": self._enable_user,
            "lastpass.update_user_email": self._update_user_email,
            "lastpass.require_password_change": self._require_password_change,
            "lastpass.destroy_user_sessions": self._destroy_user_sessions,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def _do_request(
        self, cmd: str, credentials: dict, data: dict | list | str | None = None
    ) -> dict:
        """Make a request to the LastPass Enterprise API.

        Auth uses company ID + provisioning hash (API key) in the JSON body.
        """
        company_id = credentials.get("company_id", "")
        api_key = credentials.get("access_token", "")

        if not company_id or not api_key:
            raise ExecutionError(
                INVALID_TOKEN, "missing company_id or api_key in credentials"
            )

        payload = {
            "cid": company_id,
            "provhash": api_key,
            "cmd": cmd,
        }
        if data:
            payload["data"] = data

        resp = self._http.post("", json=payload)
        return resp.json()

    # --- Capability implementations ---

    def _get_users(self, params: dict, credentials: dict) -> dict:
        """Retrieve users in the enterprise account.

        ``page_size``/``page_index`` page upstream via ``pagesize``/``pageindex``
        and ``upstream_total`` carries the tenant total. ``max_results`` is a
        client-side cap; ``truncated`` reports whether it clipped the page.
        """
        cmd = "getuserdata"
        data = {}
        if params.get("username"):
            data["username"] = params["username"]
        if params.get("disabled") is not None:
            data["disabled"] = 1 if params["disabled"] else 0
        data.update(_page_params(params))

        result = self._do_request(cmd, credentials, data if data else None)
        users = result.get("Users", {})

        items = []
        for uid, user in users.items():
            items.append(
                {
                    "user_id": uid,
                    "username": user.get("username", ""),
                    "fullname": user.get("fullname", ""),
                    "created": user.get("created", ""),
                    "last_login": user.get("last_login", ""),
                    "disabled": user.get("disabled", False),
                    "admin": user.get("admin", False),
                    "neverloggedin": user.get("neverloggedin", False),
                    "groups": user.get("groups", []),
                }
            )

        out = _cap(items, params.get("max_results"))
        if "total" in result:
            out["upstream_total"] = result["total"]
        return out

    def _add_user(self, params: dict, credentials: dict) -> dict:
        """Provision a new user by sending an invitation email."""
        username = params.get("username")
        if not username:
            raise ExecutionError(BAD_REQUEST, "username is required")

        data = [{"username": username}]
        if params.get("fullname"):
            data[0]["fullname"] = params["fullname"]
        if params.get("groups"):
            data[0]["groups"] = params["groups"]
        if params.get("attribs"):
            data[0]["attribs"] = params["attribs"]

        self._do_request("batchadd", credentials, data)
        return {"provisioned": True, "username": username}

    def _delete_user(self, params: dict, credentials: dict) -> dict:
        """Deprovision a user (remove from enterprise account)."""
        username = params.get("username")
        if not username:
            raise ExecutionError(BAD_REQUEST, "username is required")

        delete_action = params.get("action", 0)  # 0=deactivate, 1=remove, 2=delete
        self._do_request(
            "deluser",
            credentials,
            {
                "username": username,
                "deleteaction": delete_action,
            },
        )
        return {"deleted": True, "username": username, "action": delete_action}

    def _get_groups(self, params: dict, credentials: dict) -> dict:
        """List all groups in the enterprise account.

        The Enterprise API has no group command; ``getuserdata`` returns a
        ``Groups`` map of group name to member usernames. ``max_results``
        caps the response client-side.
        """
        result = self._do_request("getuserdata", credentials)
        groups = result.get("Groups") or {}

        items = []
        for name, members in groups.items():
            users = members if isinstance(members, list) else []
            items.append(
                {
                    "group_id": name,
                    "name": name,
                    "user_count": len(users),
                    "users": users,
                }
            )

        return _cap(items, params.get("max_results"))

    def _add_user_to_group(self, params: dict, credentials: dict) -> dict:
        """Add a user to a group."""
        username = params.get("username")
        group = params.get("group")
        if not username or not group:
            raise ExecutionError(BAD_REQUEST, "username and group are required")

        self._do_request(
            "batchchangegrp",
            credentials,
            [
                {
                    "username": username,
                    "add": [group],
                }
            ],
        )
        return {"added": True, "username": username, "group": group}

    def _remove_user_from_group(self, params: dict, credentials: dict) -> dict:
        """Remove a user from a group."""
        username = params.get("username")
        group = params.get("group")
        if not username or not group:
            raise ExecutionError(BAD_REQUEST, "username and group are required")

        self._do_request(
            "batchchangegrp",
            credentials,
            [
                {
                    "username": username,
                    "del": [group],
                }
            ],
        )
        return {"removed": True, "username": username, "group": group}

    def _reset_password(self, params: dict, credentials: dict) -> dict:
        """Send a master password reset email to a user."""
        username = params.get("username")
        if not username:
            raise ExecutionError(BAD_REQUEST, "username is required")

        self._do_request("resetpassword", credentials, {"username": username})
        return {"reset": True, "username": username}

    def _disable_mfa(self, params: dict, credentials: dict) -> dict:
        """Disable multifactor authentication for a user."""
        username = params.get("username")
        if not username:
            raise ExecutionError(BAD_REQUEST, "username is required")

        self._do_request("disablemultifactor", credentials, {"username": username})
        return {"mfa_disabled": True, "username": username}

    def _get_activity(self, params: dict, credentials: dict) -> dict:
        """Get audit activity logs.

        When more events exist upstream returns ``next``, an epoch timestamp.
        It is passed through and also formatted as ``next_to_date`` so the
        caller can send it back as ``to_date`` for the next older page.
        ``max_results`` is a client-side cap.
        """
        data = {}
        if params.get("user"):
            data["user"] = params["user"]
        if params.get("from_date"):
            data["from"] = params["from_date"]
        if params.get("to_date"):
            data["to"] = params["to_date"]
        if params.get("search"):
            data["search"] = params["search"]

        result = self._do_request("reporting", credentials, data if data else None)
        events = result.get("data", {})

        items = []
        if isinstance(events, dict):
            for eid, event in events.items():
                items.append(
                    {
                        "event_id": eid,
                        "timestamp": event.get("Time", ""),
                        "username": event.get("Username", ""),
                        "ip_address": event.get("IP_Address", ""),
                        "action": event.get("Action", ""),
                        "data": event.get("Data", ""),
                    }
                )
        elif isinstance(events, list):
            for event in events:
                items.append(
                    {
                        "timestamp": event.get("Time", ""),
                        "username": event.get("Username", ""),
                        "ip_address": event.get("IP_Address", ""),
                        "action": event.get("Action", ""),
                        "data": event.get("Data", ""),
                    }
                )

        out = _cap(items, params.get("max_results"))
        out["next"] = result.get("next")
        out["next_to_date"] = _epoch_to_report_time(result.get("next"))
        return out

    def _get_shared_folders(self, params: dict, credentials: dict) -> dict:
        """List shared folders in the enterprise account.

        Upstream returns the full folder list with no pagination support;
        ``max_results`` caps the response client-side.
        """
        result = self._do_request("getsfdata", credentials, "all")

        items = []
        for fid, folder in _folder_entries(result).items():
            items.append(
                {
                    "folder_id": fid,
                    "name": folder.get("sharedfoldername", ""),
                    "score": folder.get("score", 0),
                    "users": folder.get("users", []),
                }
            )

        return _cap(items, params.get("max_results"))

    def _get_detailed_shared_folders(self, params: dict, credentials: dict) -> dict:
        """List shared folders with each member's permissions and site names.

        ``getdetailedsfdata`` is rate limited upstream and can time out on
        large tenants; ``page_size``/``page_index`` page it server side.
        """
        page = _page_params(params)
        data = {"data": "all", **page} if page else "all"
        result = self._do_request("getdetailedsfdata", credentials, data)

        items = []
        for fid, folder in _folder_entries(result).items():
            items.append(
                {
                    "folder_id": fid,
                    "name": folder.get("sharedfoldername", ""),
                    "score": folder.get("score", 0),
                    "users": [
                        {
                            "username": u.get("username", ""),
                            "readonly": bool(u.get("readonly", False)),
                            "can_share": bool(u.get("give", False)),
                            "can_administer": bool(u.get("can_administer", False)),
                            "sites": u.get("sites", []),
                        }
                        for u in folder.get("users", [])
                        if isinstance(u, dict)
                    ],
                }
            )

        return _cap(items, params.get("max_results"))

    def _update_user(self, params: dict, credentials: dict) -> dict:
        """Update a user's full name or custom directory attributes."""
        username = _require_username(params)
        data = {"username": username}
        if params.get("fullname"):
            data["fullname"] = params["fullname"]
        if params.get("attribs"):
            data["attribs"] = params["attribs"]
        if len(data) == 1:
            raise ExecutionError(BAD_REQUEST, "fullname or attribs is required")

        self._do_request("updateuser", credentials, data)
        return {"updated": True, "username": username}

    def _reinvite_user(self, params: dict, credentials: dict) -> dict:
        """Resend the account activation invitation email to a user."""
        username = _require_username(params)
        self._do_request("reinviteuser", credentials, {"username": username})
        return {"reinvited": True, "username": username}

    def _disable_user(self, params: dict, credentials: dict) -> dict:
        """Disable a user so they can no longer log in."""
        username = _require_username(params)
        self._do_request("disableuser", credentials, [username])
        return {"disabled": True, "username": username}

    def _enable_user(self, params: dict, credentials: dict) -> dict:
        """Re-enable a previously disabled user."""
        username = _require_username(params)
        self._do_request("enableuser", credentials, [username])
        return {"enabled": True, "username": username}

    def _update_user_email(self, params: dict, credentials: dict) -> dict:
        """Change the email address (LastPass username) of a user."""
        username = _require_username(params)
        new_email = params.get("new_email")
        if not new_email:
            raise ExecutionError(BAD_REQUEST, "new_email is required")

        self._do_request(
            "updateemail",
            credentials,
            {"oldemail": username, "newemail": new_email},
        )
        return {"updated": True, "username": username, "new_email": new_email}

    def _require_password_change(self, params: dict, credentials: dict) -> dict:
        """Require a user to change their master password at next login."""
        username = _require_username(params)
        self._do_request(
            "requiremasterpasswordchange", credentials, {"username": username}
        )
        return {"password_change_required": True, "username": username}

    def _destroy_user_sessions(self, params: dict, credentials: dict) -> dict:
        """Log a user out of every active LastPass session."""
        username = _require_username(params)
        self._do_request("destroyusersessions", credentials, {"username": username})
        return {"sessions_destroyed": True, "username": username}


# ---- Module helpers ---------------------------------------------------------


def _require_username(params: dict) -> str:
    username = params.get("username")
    if not username:
        raise ExecutionError(BAD_REQUEST, "username is required")
    return username


def _page_params(params: dict) -> dict:
    """Map ``page_size``/``page_index`` to LastPass's ``pagesize``/``pageindex``."""
    page = {}
    if params.get("page_index") is not None and params.get("page_size") is None:
        raise ExecutionError(BAD_REQUEST, "page_index requires page_size")
    if params.get("page_size") is not None:
        page["pagesize"] = int(params["page_size"])
        page["pageindex"] = int(params.get("page_index") or 0)
    return page


def _epoch_to_report_time(value) -> str | None:
    """Format an epoch in seconds, milliseconds or microseconds as UTC report time."""
    try:
        ts = int(value)
    except (TypeError, ValueError):
        return None
    if ts <= 0:
        return None
    if ts >= 10**14:
        ts //= 10**6
    elif ts >= 10**11:
        ts //= 10**3
    return datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def _folder_entries(result: dict) -> dict:
    """Return shared folders keyed by ID.

    Accepts both the top-level map keyed by folder ID and a
    ``SharedFolders`` wrapper.
    """
    folders = result.get("SharedFolders")
    if isinstance(folders, dict):
        return folders
    return {k: v for k, v in result.items() if isinstance(v, dict)}


def _cap(items: list, max_results) -> dict:
    """Apply a caller-supplied client-side cap to a fetched list.

    The ``truncated`` flag tells the caller whether the cap clipped it.
    """
    total_available = len(items)
    if max_results is not None:
        try:
            limit = int(max_results)
        except (TypeError, ValueError):
            limit = 0
        if limit > 0 and limit < total_available:
            return {
                "items": items[:limit],
                "total": limit,
                "total_available": total_available,
                "truncated": True,
            }
    return {"items": items, "total": total_available, "truncated": False}
