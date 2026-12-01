"""Spotify provider adapter — pure business logic, no gRPC/protobuf."""

import re

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    probe_verify,
)

API_BASE = "https://api.spotify.com/v1"

LIBRARY_BATCH = 40
PLAYLIST_ITEMS_MAX = 100
SEARCH_LIMIT_MAX = 10
SEARCH_OFFSET_MAX = 1000
LIBRARY_TYPES = ("track", "album", "episode", "show", "audiobook")
FOLLOW_TYPES = ("artist", "user")
PLAYLIST_TYPES = ("playlist",)

SEARCH_RESULT_KEYS = (
    "tracks",
    "artists",
    "albums",
    "playlists",
    "shows",
    "episodes",
    "audiobooks",
)

_ID_RE = re.compile(r"^[A-Za-z0-9]{1,64}$")
_URI_RE = re.compile(r"^spotify:([a-z]+):([^\s,:/?#]{1,128})$")


class SpotifyAdapter:
    def __init__(self):
        self._http_factory = lambda: HTTPClient(base_url=API_BASE)

    def handlers(self) -> dict:
        return {
            "spotify.get_playback": self._get_playback,
            "spotify.play": self._play,
            "spotify.pause": self._pause,
            "spotify.skip_next": self._skip_next,
            "spotify.skip_previous": self._skip_previous,
            "spotify.get_playlists": self._get_playlists,
            "spotify.get_playlist_tracks": self._get_playlist_tracks,
            "spotify.create_playlist": self._create_playlist,
            "spotify.add_to_playlist": self._add_to_playlist,
            "spotify.remove_from_playlist": self._remove_from_playlist,
            "spotify.search": self._search,
            "spotify.get_saved_tracks": self._get_saved_tracks,
            "spotify.save_tracks": self._save_tracks,
            "spotify.remove_saved_tracks": self._remove_saved_tracks,
            "spotify.list_devices": self._list_devices,
            "spotify.add_to_queue": self._add_to_queue,
            "spotify.get_saved_albums": self._get_saved_albums,
            "spotify.get_top_items": self._get_top_items,
            "spotify.transfer_playback": self._transfer_playback,
            "spotify.get_currently_playing": self._get_currently_playing,
            "spotify.seek": self._seek,
            "spotify.set_repeat": self._set_repeat,
            "spotify.set_volume": self._set_volume,
            "spotify.set_shuffle": self._set_shuffle,
            "spotify.get_recently_played": self._get_recently_played,
            "spotify.get_queue": self._get_queue,
            "spotify.get_album": self._get_album,
            "spotify.get_album_tracks": self._get_album_tracks,
            "spotify.get_artist": self._get_artist,
            "spotify.get_artist_albums": self._get_artist_albums,
            "spotify.get_track": self._get_track,
            "spotify.get_show": self._get_show,
            "spotify.get_show_episodes": self._get_show_episodes,
            "spotify.get_episode": self._get_episode,
            "spotify.get_audiobook": self._get_audiobook,
            "spotify.get_audiobook_chapters": self._get_audiobook_chapters,
            "spotify.get_chapter": self._get_chapter,
            "spotify.get_playlist": self._get_playlist,
            "spotify.update_playlist": self._update_playlist,
            "spotify.reorder_playlist_items": self._reorder_playlist_items,
            "spotify.replace_playlist_items": self._replace_playlist_items,
            "spotify.get_playlist_cover": self._get_playlist_cover,
            "spotify.save_to_library": self._save_to_library,
            "spotify.remove_from_library": self._remove_from_library,
            "spotify.check_saved_items": self._check_saved_items,
            "spotify.follow": self._follow,
            "spotify.unfollow": self._unfollow,
            "spotify.check_following": self._check_following,
            "spotify.follow_playlist": self._follow_playlist,
            "spotify.unfollow_playlist": self._unfollow_playlist,
            "spotify.check_following_playlist": self._check_following_playlist,
            "spotify.get_followed_artists": self._get_followed_artists,
            "spotify.get_saved_shows": self._get_saved_shows,
            "spotify.get_saved_episodes": self._get_saved_episodes,
            "spotify.get_saved_audiobooks": self._get_saved_audiobooks,
            "spotify.get_me": self._get_me,
        }

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handler = self.handlers().get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "spotify.get_me", credentials)

    def _http(self, credentials: dict) -> tuple[HTTPClient, dict]:
        headers = {"Authorization": f"Bearer {credentials['access_token']}"}
        return self._http_factory(), headers

    @classmethod
    def _spotify_id(cls, params: dict, key: str) -> str:
        return cls._valid_id(params.get(key), key)

    @staticmethod
    def _valid_id(value, key: str) -> str:
        if not value:
            raise ExecutionError(BAD_REQUEST, f"{key} is required")
        if not isinstance(value, str) or not _ID_RE.match(value):
            raise ExecutionError(BAD_REQUEST, f"{key} must be a Spotify base62 ID")
        return value

    @staticmethod
    def _uris(params: dict, key: str, allowed: tuple[str, ...]) -> list[str]:
        uris = params.get(key)
        if not uris or not isinstance(uris, list):
            raise ExecutionError(BAD_REQUEST, f"{key} is required")
        for uri in uris:
            match = _URI_RE.match(uri) if isinstance(uri, str) else None
            if not match or match.group(1) not in allowed:
                raise ExecutionError(
                    BAD_REQUEST,
                    f"{key} entries must be Spotify URIs of type {'/'.join(allowed)}",
                )
        return uris

    def _library_write(self, method: str, uris: list[str], credentials: dict) -> None:
        http, headers = self._http(credentials)
        for start in range(0, len(uris), LIBRARY_BATCH):
            batch = uris[start : start + LIBRARY_BATCH]
            http.request(
                method,
                "/me/library",
                headers=headers,
                params={"uris": ",".join(batch)},
            )

    @staticmethod
    def _playlist_uris(params: dict) -> list:
        uris = params.get("uris")
        if not uris:
            raise ExecutionError(BAD_REQUEST, "playlist_id and uris are required")
        if len(uris) > PLAYLIST_ITEMS_MAX:
            raise ExecutionError(
                BAD_REQUEST, f"uris accepts at most {PLAYLIST_ITEMS_MAX} items"
            )
        return uris

    @staticmethod
    def _device_query(params: dict) -> dict:
        query = {}
        if params.get("device_id"):
            query["device_id"] = params["device_id"]
        return query

    @staticmethod
    def _int_param(params: dict, key: str, minimum: int, maximum: int) -> int:
        value = params.get(key)
        if isinstance(value, bool) or not isinstance(value, int):
            raise ExecutionError(BAD_REQUEST, f"{key} must be an integer")
        if not minimum <= value <= maximum:
            raise ExecutionError(
                BAD_REQUEST, f"{key} must be between {minimum} and {maximum}"
            )
        return value

    @staticmethod
    def _page_query(params: dict, extra_keys: tuple[str, ...] = ()) -> dict:
        query = {
            "limit": min(max(int(params.get("limit", 20) or 20), 1), 50),
            "offset": max(int(params.get("offset", 0) or 0), 0),
        }
        for key in ("market", *extra_keys):
            if params.get(key):
                query[key] = params[key]
        return query

    @staticmethod
    def _page_result(data: dict, query: dict) -> dict:
        return {
            "items": data.get("items", []),
            "total": data.get("total", 0),
            "offset": data.get("offset", query.get("offset", 0)),
            "limit": data.get("limit", query.get("limit", 20)),
        }

    def _get_paged(
        self,
        path: str,
        params: dict,
        credentials: dict,
        extra_keys: tuple[str, ...] = (),
    ) -> dict:
        query = self._page_query(params, extra_keys)
        http, headers = self._http(credentials)
        data = self._json_or_empty(http.get(path, headers=headers, params=query))
        return self._page_result(data, query)

    def _get_entity(self, kind: str, params: dict, credentials: dict) -> dict:
        entity_id = self._spotify_id(params, "id")
        query = {"market": params["market"]} if params.get("market") else None
        http, headers = self._http(credentials)
        return http.get_json(f"/{kind}/{entity_id}", headers=headers, params=query)

    def _get_children(
        self,
        kind: str,
        child: str,
        params: dict,
        credentials: dict,
        extra_keys: tuple[str, ...] = (),
    ) -> dict:
        entity_id = self._spotify_id(params, "id")
        return self._get_paged(
            f"/{kind}/{entity_id}/{child}", params, credentials, extra_keys
        )

    def _library_contains(self, uris: list[str], credentials: dict) -> list[dict]:
        http, headers = self._http(credentials)
        results = []
        for start in range(0, len(uris), LIBRARY_BATCH):
            batch = uris[start : start + LIBRARY_BATCH]
            flags = http.get_json(
                "/me/library/contains",
                headers=headers,
                params={"uris": ",".join(batch)},
            )
            results.extend(
                {"uri": uri, "saved": bool(flag)} for uri, flag in zip(batch, flags)
            )
        return results

    @staticmethod
    def _json_or_empty(resp) -> dict:
        # 204 No Content is valid for playback control endpoints.
        if resp.status_code == 204 or not resp.content:
            return {}
        return resp.json()

    # --- Playback ---

    def _get_playback(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        resp = http.get("/me/player", headers=headers)
        data = self._json_or_empty(resp)
        if not data:
            return {"is_playing": False, "device": None, "item": None}

        item = data.get("item")
        track = None
        if item:
            track = {
                "id": item.get("id"),
                "name": item.get("name"),
                "artists": [a["name"] for a in item.get("artists", [])],
                "album": item.get("album", {}).get("name"),
                "duration_ms": item.get("duration_ms"),
            }

        device = data.get("device")
        device_info = None
        if device:
            device_info = {
                "id": device.get("id"),
                "name": device.get("name"),
                "type": device.get("type"),
                "volume_percent": device.get("volume_percent"),
            }

        return {
            "is_playing": data.get("is_playing", False),
            "progress_ms": data.get("progress_ms"),
            "shuffle_state": data.get("shuffle_state"),
            "repeat_state": data.get("repeat_state"),
            "device": device_info,
            "item": track,
        }

    def _play(self, params: dict, credentials: dict) -> dict:
        body = {}
        if params.get("uris"):
            body["uris"] = params["uris"]
        if params.get("context_uri"):
            body["context_uri"] = params["context_uri"]
        if params.get("offset"):
            body["offset"] = params["offset"]

        query = {}
        if params.get("device_id"):
            query["device_id"] = params["device_id"]

        http, headers = self._http(credentials)
        http.put(
            "/me/player/play",
            headers=headers,
            json=body if body else None,
            params=query if query else None,
        )
        return {"status": "playing"}

    def _pause(self, params: dict, credentials: dict) -> dict:
        query = {}
        if params.get("device_id"):
            query["device_id"] = params["device_id"]

        http, headers = self._http(credentials)
        http.put(
            "/me/player/pause",
            headers=headers,
            params=query if query else None,
        )
        return {"status": "paused"}

    def _skip_next(self, params: dict, credentials: dict) -> dict:
        query = {}
        if params.get("device_id"):
            query["device_id"] = params["device_id"]

        http, headers = self._http(credentials)
        http.post(
            "/me/player/next",
            headers=headers,
            params=query if query else None,
        )
        return {"status": "skipped_next"}

    def _skip_previous(self, params: dict, credentials: dict) -> dict:
        query = {}
        if params.get("device_id"):
            query["device_id"] = params["device_id"]

        http, headers = self._http(credentials)
        http.post(
            "/me/player/previous",
            headers=headers,
            params=query if query else None,
        )
        return {"status": "skipped_previous"}

    # --- Playlists ---

    def _get_playlists(self, params: dict, credentials: dict) -> dict:
        query = {
            "limit": params.get("limit", 20),
            "offset": params.get("offset", 0),
        }
        http, headers = self._http(credentials)
        data = http.get_json("/me/playlists", headers=headers, params=query)
        playlists = []
        for p in data.get("items", []):
            playlists.append(
                {
                    "id": p.get("id"),
                    "name": p.get("name"),
                    "description": p.get("description"),
                    "owner": p.get("owner", {}).get("display_name"),
                    "tracks_total": (p.get("items") or p.get("tracks") or {}).get(
                        "total"
                    ),
                    "public": p.get("public"),
                }
            )
        return {
            "items": playlists,
            "total": data.get("total", 0),
            "offset": data.get("offset", 0),
            "limit": data.get("limit", 20),
        }

    def _get_playlist_tracks(self, params: dict, credentials: dict) -> dict:
        playlist_id = self._spotify_id(params, "playlist_id")

        query = self._page_query({**params, "market": None})
        http, headers = self._http(credentials)
        data = http.get_json(
            f"/playlists/{playlist_id}/items",
            headers=headers,
            params=query,
        )
        tracks = []
        for item in data.get("items", []):
            track = item.get("item") or item.get("track")
            if not track:
                continue
            tracks.append(
                {
                    "id": track.get("id"),
                    "name": track.get("name"),
                    "artists": [a["name"] for a in track.get("artists", [])],
                    "album": track.get("album", {}).get("name"),
                    "duration_ms": track.get("duration_ms"),
                    "added_at": item.get("added_at"),
                }
            )
        return {
            "items": tracks,
            "total": data.get("total", 0),
            "offset": data.get("offset", 0),
            "limit": data.get("limit", 20),
        }

    def _create_playlist(self, params: dict, credentials: dict) -> dict:
        if not params.get("name"):
            raise ExecutionError(BAD_REQUEST, "name is required")
        body = {
            "name": params["name"],
            "public": params.get("public", False),
        }
        if params.get("description"):
            body["description"] = params["description"]
        if params.get("collaborative") is not None:
            body["collaborative"] = params["collaborative"]

        http, headers = self._http(credentials)
        data = http.post("/me/playlists", headers=headers, json=body).json()
        return {
            "id": data.get("id"),
            "name": data.get("name"),
            "url": data.get("external_urls", {}).get("spotify"),
        }

    def _add_to_playlist(self, params: dict, credentials: dict) -> dict:
        playlist_id = self._spotify_id(params, "playlist_id")
        uris = self._playlist_uris(params)

        body = {"uris": uris}
        if params.get("position") is not None:
            body["position"] = params["position"]

        http, headers = self._http(credentials)
        data = http.post(
            f"/playlists/{playlist_id}/items",
            headers=headers,
            json=body,
        ).json()
        return {"snapshot_id": data.get("snapshot_id")}

    def _remove_from_playlist(self, params: dict, credentials: dict) -> dict:
        playlist_id = self._spotify_id(params, "playlist_id")
        uris = self._playlist_uris(params)

        body = {"items": [{"uri": uri} for uri in uris]}
        if params.get("snapshot_id"):
            body["snapshot_id"] = params["snapshot_id"]
        http, headers = self._http(credentials)
        data = http.delete(
            f"/playlists/{playlist_id}/items",
            headers=headers,
            json=body,
        ).json()
        return {"snapshot_id": data.get("snapshot_id")}

    # --- Search ---

    def _search(self, params: dict, credentials: dict) -> dict:
        query = params.get("query")
        if not query:
            raise ExecutionError(BAD_REQUEST, "query is required")

        search_type = params.get("type", "track")
        q = {
            "q": query,
            "type": search_type,
            "limit": min(max(int(params.get("limit", 10) or 10), 1), SEARCH_LIMIT_MAX),
            "offset": min(max(int(params.get("offset", 0) or 0), 0), SEARCH_OFFSET_MAX),
        }
        if params.get("market"):
            q["market"] = params["market"]
        if params.get("include_external"):
            q["include_external"] = params["include_external"]

        http, headers = self._http(credentials)
        data = http.get_json("/search", headers=headers, params=q)

        results = {}
        for result_type in SEARCH_RESULT_KEYS:
            if result_type in data:
                items = []
                for item in data[result_type].get("items") or []:
                    if not item:
                        continue
                    entry = {
                        "id": item.get("id"),
                        "name": item.get("name"),
                        "uri": item.get("uri"),
                        "type": item.get("type"),
                    }
                    if item.get("artists"):
                        entry["artists"] = [a["name"] for a in item["artists"]]
                    if item.get("album"):
                        entry["album"] = item["album"].get("name")
                    items.append(entry)
                results[result_type] = {
                    "items": items,
                    "total": data[result_type].get("total", 0),
                }

        return results

    # --- Library ---

    def _get_saved_tracks(self, params: dict, credentials: dict) -> dict:
        query = {
            "limit": params.get("limit", 20),
            "offset": params.get("offset", 0),
        }
        http, headers = self._http(credentials)
        data = http.get_json("/me/tracks", headers=headers, params=query)
        tracks = []
        for item in data.get("items", []):
            track = item.get("track", {})
            tracks.append(
                {
                    "id": track.get("id"),
                    "name": track.get("name"),
                    "artists": [a["name"] for a in track.get("artists", [])],
                    "album": track.get("album", {}).get("name"),
                    "duration_ms": track.get("duration_ms"),
                    "added_at": item.get("added_at"),
                }
            )
        return {
            "items": tracks,
            "total": data.get("total", 0),
            "offset": data.get("offset", 0),
            "limit": data.get("limit", 20),
        }

    def _save_tracks(self, params: dict, credentials: dict) -> dict:
        ids = params.get("ids")
        if not ids:
            raise ExecutionError(BAD_REQUEST, "ids is required")

        uris = [f"spotify:track:{self._valid_id(i, 'ids')}" for i in ids]
        self._library_write("PUT", uris, credentials)
        return {"saved": True, "count": len(ids)}

    def _remove_saved_tracks(self, params: dict, credentials: dict) -> dict:
        ids = params.get("ids")
        if not ids:
            raise ExecutionError(BAD_REQUEST, "ids is required")

        uris = [f"spotify:track:{self._valid_id(i, 'ids')}" for i in ids]
        self._library_write("DELETE", uris, credentials)
        return {"removed": True, "count": len(ids)}

    # --- Devices / queue / library extras ---

    def _list_devices(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        payload = self._json_or_empty(http.get("/me/player/devices", headers=headers))
        return {"devices": payload.get("devices", [])}

    def _add_to_queue(self, params: dict, credentials: dict) -> dict:
        uri = params.get("uri")
        if not uri:
            raise ExecutionError(BAD_REQUEST, "uri is required")
        if params.get("confirm") is not True:
            raise ExecutionError(
                BAD_REQUEST,
                "destructive operation requires confirm=true",
            )
        query: dict = {"uri": uri}
        if params.get("device_id"):
            query["device_id"] = params["device_id"]
        http, headers = self._http(credentials)
        http.post("/me/player/queue", headers=headers, params=query)
        return {"status": "queued"}

    def _get_saved_albums(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        query = {
            "limit": min(max(int(params.get("limit", 20) or 20), 1), 50),
            "offset": max(int(params.get("offset", 0) or 0), 0),
        }
        data = self._json_or_empty(
            http.get("/me/albums", headers=headers, params=query)
        )
        return {
            "items": data.get("items", []),
            "total": data.get("total", 0),
            "offset": data.get("offset", 0),
            "limit": data.get("limit", 20),
        }

    def _get_top_items(self, params: dict, credentials: dict) -> dict:
        item_type = params.get("type") or "tracks"
        if item_type not in ("artists", "tracks"):
            raise ExecutionError(BAD_REQUEST, "type must be 'artists' or 'tracks'")
        time_range = params.get("time_range") or "medium_term"
        if time_range not in ("short_term", "medium_term", "long_term"):
            raise ExecutionError(
                BAD_REQUEST,
                "time_range must be one of short_term/medium_term/long_term",
            )
        http, headers = self._http(credentials)
        query = {
            "time_range": time_range,
            "limit": min(max(int(params.get("limit", 20) or 20), 1), 50),
            "offset": max(int(params.get("offset", 0) or 0), 0),
        }
        data = self._json_or_empty(
            http.get(f"/me/top/{item_type}", headers=headers, params=query)
        )
        return {
            "items": data.get("items", []),
            "total": data.get("total", 0),
            "offset": data.get("offset", 0),
            "limit": data.get("limit", 20),
        }

    # --- Player extras ---

    def _transfer_playback(self, params: dict, credentials: dict) -> dict:
        device_id = params.get("device_id")
        if not device_id:
            raise ExecutionError(BAD_REQUEST, "device_id is required")
        body: dict = {"device_ids": [device_id]}
        if params.get("play") is not None:
            body["play"] = bool(params["play"])
        http, headers = self._http(credentials)
        http.put("/me/player", headers=headers, json=body)
        return {"status": "transferred", "device_id": device_id}

    def _get_currently_playing(self, params: dict, credentials: dict) -> dict:
        query = {"additional_types": "track,episode"}
        if params.get("market"):
            query["market"] = params["market"]
        http, headers = self._http(credentials)
        data = self._json_or_empty(
            http.get("/me/player/currently-playing", headers=headers, params=query)
        )
        if not data:
            return {"is_playing": False, "item": None}
        return {
            "is_playing": data.get("is_playing", False),
            "progress_ms": data.get("progress_ms"),
            "currently_playing_type": data.get("currently_playing_type"),
            "context": data.get("context"),
            "item": data.get("item"),
        }

    def _seek(self, params: dict, credentials: dict) -> dict:
        position_ms = self._int_param(params, "position_ms", 0, 2**31 - 1)
        query = {"position_ms": position_ms, **self._device_query(params)}
        http, headers = self._http(credentials)
        http.put("/me/player/seek", headers=headers, params=query)
        return {"status": "seeked", "position_ms": position_ms}

    def _set_repeat(self, params: dict, credentials: dict) -> dict:
        state = params.get("state")
        if state not in ("track", "context", "off"):
            raise ExecutionError(BAD_REQUEST, "state must be track, context or off")
        query = {"state": state, **self._device_query(params)}
        http, headers = self._http(credentials)
        http.put("/me/player/repeat", headers=headers, params=query)
        return {"status": "repeat_set", "state": state}

    def _set_volume(self, params: dict, credentials: dict) -> dict:
        volume = self._int_param(params, "volume_percent", 0, 100)
        query = {"volume_percent": volume, **self._device_query(params)}
        http, headers = self._http(credentials)
        http.put("/me/player/volume", headers=headers, params=query)
        return {"status": "volume_set", "volume_percent": volume}

    def _set_shuffle(self, params: dict, credentials: dict) -> dict:
        state = params.get("state")
        if not isinstance(state, bool):
            raise ExecutionError(BAD_REQUEST, "state must be true or false")
        query = {"state": "true" if state else "false", **self._device_query(params)}
        http, headers = self._http(credentials)
        http.put("/me/player/shuffle", headers=headers, params=query)
        return {"status": "shuffle_set", "state": state}

    def _get_recently_played(self, params: dict, credentials: dict) -> dict:
        if params.get("after") is not None and params.get("before") is not None:
            raise ExecutionError(BAD_REQUEST, "pass only one of after or before")
        query = {"limit": min(max(int(params.get("limit", 20) or 20), 1), 50)}
        for key in ("after", "before"):
            value = params.get(key)
            if value is not None:
                if isinstance(value, str) and value.isdigit():
                    value = int(value)
                query[key] = self._int_param({key: value}, key, 0, 2**53)
        http, headers = self._http(credentials)
        data = self._json_or_empty(
            http.get("/me/player/recently-played", headers=headers, params=query)
        )
        cursors = data.get("cursors")
        if cursors:
            cursors = {
                key: int(value) if isinstance(value, str) and value.isdigit() else value
                for key, value in cursors.items()
            }
        return {
            "items": data.get("items", []),
            "cursors": cursors,
            "next": data.get("next"),
            "limit": data.get("limit", query["limit"]),
        }

    def _get_queue(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        data = self._json_or_empty(http.get("/me/player/queue", headers=headers))
        return {
            "currently_playing": data.get("currently_playing"),
            "queue": data.get("queue", []),
        }

    # --- Catalog ---

    def _get_album(self, params: dict, credentials: dict) -> dict:
        return self._get_entity("albums", params, credentials)

    def _get_album_tracks(self, params: dict, credentials: dict) -> dict:
        return self._get_children("albums", "tracks", params, credentials)

    def _get_artist(self, params: dict, credentials: dict) -> dict:
        return self._get_entity("artists", {"id": params.get("id")}, credentials)

    def _get_artist_albums(self, params: dict, credentials: dict) -> dict:
        groups = params.get("include_groups")
        if groups:
            allowed = {"album", "single", "appears_on", "compilation"}
            if not isinstance(groups, list) or not set(groups) <= allowed:
                raise ExecutionError(
                    BAD_REQUEST,
                    "include_groups entries must be album/single/appears_on/compilation",
                )
            params = {**params, "include_groups": ",".join(groups)}
        return self._get_children(
            "artists", "albums", params, credentials, ("include_groups",)
        )

    def _get_track(self, params: dict, credentials: dict) -> dict:
        return self._get_entity("tracks", params, credentials)

    def _get_show(self, params: dict, credentials: dict) -> dict:
        return self._get_entity("shows", params, credentials)

    def _get_show_episodes(self, params: dict, credentials: dict) -> dict:
        return self._get_children("shows", "episodes", params, credentials)

    def _get_episode(self, params: dict, credentials: dict) -> dict:
        return self._get_entity("episodes", params, credentials)

    def _get_audiobook(self, params: dict, credentials: dict) -> dict:
        return self._get_entity("audiobooks", params, credentials)

    def _get_audiobook_chapters(self, params: dict, credentials: dict) -> dict:
        return self._get_children("audiobooks", "chapters", params, credentials)

    def _get_chapter(self, params: dict, credentials: dict) -> dict:
        return self._get_entity("chapters", params, credentials)

    # --- Playlist management ---

    def _get_playlist(self, params: dict, credentials: dict) -> dict:
        playlist_id = self._spotify_id(params, "playlist_id")
        query = {"additional_types": "track,episode"}
        for key in ("market", "fields"):
            if params.get(key):
                query[key] = params[key]
        http, headers = self._http(credentials)
        return http.get_json(f"/playlists/{playlist_id}", headers=headers, params=query)

    def _update_playlist(self, params: dict, credentials: dict) -> dict:
        playlist_id = self._spotify_id(params, "playlist_id")
        body = {
            key: params[key]
            for key in ("name", "description", "public", "collaborative")
            if params.get(key) is not None
        }
        if not body:
            raise ExecutionError(
                BAD_REQUEST,
                "pass at least one of name, description, public, collaborative",
            )
        http, headers = self._http(credentials)
        http.put(f"/playlists/{playlist_id}", headers=headers, json=body)
        return {"status": "updated", "playlist_id": playlist_id, **body}

    def _reorder_playlist_items(self, params: dict, credentials: dict) -> dict:
        playlist_id = self._spotify_id(params, "playlist_id")
        body = {
            "range_start": self._int_param(params, "range_start", 0, 2**31 - 1),
            "insert_before": self._int_param(params, "insert_before", 0, 2**31 - 1),
        }
        if params.get("range_length") is not None:
            body["range_length"] = self._int_param(params, "range_length", 1, 2**31 - 1)
        if params.get("snapshot_id"):
            body["snapshot_id"] = params["snapshot_id"]
        http, headers = self._http(credentials)
        data = self._json_or_empty(
            http.put(f"/playlists/{playlist_id}/items", headers=headers, json=body)
        )
        return {"snapshot_id": data.get("snapshot_id")}

    def _replace_playlist_items(self, params: dict, credentials: dict) -> dict:
        playlist_id = self._spotify_id(params, "playlist_id")
        uris = params.get("uris")
        if uris is None:
            raise ExecutionError(BAD_REQUEST, "uris is required")
        if uris:
            self._uris(params, "uris", ("track", "episode"))
        if len(uris) > PLAYLIST_ITEMS_MAX:
            raise ExecutionError(
                BAD_REQUEST, f"uris accepts at most {PLAYLIST_ITEMS_MAX} items"
            )
        http, headers = self._http(credentials)
        data = self._json_or_empty(
            http.put(
                f"/playlists/{playlist_id}/items",
                headers=headers,
                json={"uris": uris},
            )
        )
        return {"snapshot_id": data.get("snapshot_id"), "count": len(uris)}

    def _get_playlist_cover(self, params: dict, credentials: dict) -> dict:
        playlist_id = self._spotify_id(params, "playlist_id")
        http, headers = self._http(credentials)
        resp = http.get(f"/playlists/{playlist_id}/images", headers=headers)
        images = resp.json() if resp.content else []
        return {"images": images or []}

    # --- Library and follows ---

    def _save_to_library(self, params: dict, credentials: dict) -> dict:
        uris = self._uris(params, "uris", LIBRARY_TYPES)
        self._library_write("PUT", uris, credentials)
        return {"saved": True, "count": len(uris)}

    def _remove_from_library(self, params: dict, credentials: dict) -> dict:
        uris = self._uris(params, "uris", LIBRARY_TYPES)
        self._library_write("DELETE", uris, credentials)
        return {"removed": True, "count": len(uris)}

    def _check_saved_items(self, params: dict, credentials: dict) -> dict:
        uris = self._uris(params, "uris", LIBRARY_TYPES)
        return {"results": self._library_contains(uris, credentials)}

    def _follow(self, params: dict, credentials: dict) -> dict:
        uris = self._uris(params, "uris", FOLLOW_TYPES)
        self._library_write("PUT", uris, credentials)
        return {"followed": True, "count": len(uris)}

    def _unfollow(self, params: dict, credentials: dict) -> dict:
        uris = self._uris(params, "uris", FOLLOW_TYPES)
        self._library_write("DELETE", uris, credentials)
        return {"unfollowed": True, "count": len(uris)}

    def _check_following(self, params: dict, credentials: dict) -> dict:
        uris = self._uris(params, "uris", FOLLOW_TYPES)
        return {"results": self._library_contains(uris, credentials)}

    def _follow_playlist(self, params: dict, credentials: dict) -> dict:
        uris = self._uris(params, "uris", PLAYLIST_TYPES)
        self._library_write("PUT", uris, credentials)
        return {"followed": True, "count": len(uris)}

    def _unfollow_playlist(self, params: dict, credentials: dict) -> dict:
        uris = self._uris(params, "uris", PLAYLIST_TYPES)
        self._library_write("DELETE", uris, credentials)
        return {"unfollowed": True, "count": len(uris)}

    def _check_following_playlist(self, params: dict, credentials: dict) -> dict:
        uris = self._uris(params, "uris", PLAYLIST_TYPES)
        return {"results": self._library_contains(uris, credentials)}

    def _get_followed_artists(self, params: dict, credentials: dict) -> dict:
        query = {
            "type": "artist",
            "limit": min(max(int(params.get("limit", 20) or 20), 1), 50),
        }
        if params.get("after"):
            query["after"] = self._valid_id(params["after"], "after")
        http, headers = self._http(credentials)
        data = http.get_json("/me/following", headers=headers, params=query)
        artists = data.get("artists") or {}
        return {
            "items": artists.get("items", []),
            "total": artists.get("total", 0),
            "limit": artists.get("limit", query["limit"]),
            "next_after": (artists.get("cursors") or {}).get("after"),
        }

    def _get_saved_shows(self, params: dict, credentials: dict) -> dict:
        return self._get_paged("/me/shows", {**params, "market": None}, credentials)

    def _get_saved_episodes(self, params: dict, credentials: dict) -> dict:
        return self._get_paged("/me/episodes", params, credentials)

    def _get_saved_audiobooks(self, params: dict, credentials: dict) -> dict:
        return self._get_paged(
            "/me/audiobooks", {**params, "market": None}, credentials
        )

    # --- Users ---

    def _get_me(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        data = http.get_json("/me", headers=headers)
        return {
            "id": data.get("id"),
            "display_name": data.get("display_name"),
            "email": data.get("email"),
            "product": data.get("product"),
            "country": data.get("country"),
            "uri": data.get("uri"),
            "url": (data.get("external_urls") or {}).get("spotify"),
        }
