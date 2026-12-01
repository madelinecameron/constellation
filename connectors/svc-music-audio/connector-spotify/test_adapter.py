"""Tests for SpotifyAdapter — only tests adapter logic with mocked HTTP."""

import pytest
from constellation_connector import BAD_REQUEST, ExecutionError, HTTPClient
from constellation_connector.testing import FakeResponse, fake_session

from adapter import API_BASE, SpotifyAdapter
from capabilities import CAPABILITIES


def _adapter_with(session) -> SpotifyAdapter:
    adapter = SpotifyAdapter()
    bound = session
    adapter._http_factory = lambda: HTTPClient(
        base_url=API_BASE, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _credentials() -> dict:
    return {"access_token": "test-token", "token_type": "Bearer"}


class TestGetPlayback:
    def test_returns_current_track(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "is_playing": True,
                        "progress_ms": 30000,
                        "shuffle_state": False,
                        "repeat_state": "off",
                        "device": {
                            "id": "dev1",
                            "name": "My Speaker",
                            "type": "Speaker",
                            "volume_percent": 50,
                        },
                        "item": {
                            "id": "track1",
                            "name": "Test Song",
                            "artists": [{"name": "Test Artist"}],
                            "album": {"name": "Test Album"},
                            "duration_ms": 200000,
                        },
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute("spotify.get_playback", {}, _credentials())

        assert result["is_playing"] is True
        assert result["item"]["name"] == "Test Song"
        assert result["item"]["artists"] == ["Test Artist"]
        assert result["device"]["name"] == "My Speaker"
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Authorization"] == "Bearer test-token"

    def test_no_active_playback(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)

        result = adapter.execute("spotify.get_playback", {}, _credentials())

        assert result["is_playing"] is False
        assert result["item"] is None


class TestPlaybackControl:
    def test_play(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)

        result = adapter.execute("spotify.play", {}, _credentials())
        assert result["status"] == "playing"

    def test_play_with_uris(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)

        result = adapter.execute(
            "spotify.play",
            {"uris": ["spotify:track:abc123"]},
            _credentials(),
        )
        assert result["status"] == "playing"
        call_kwargs = session.request.call_args.kwargs
        assert call_kwargs["json"]["uris"] == ["spotify:track:abc123"]

    def test_pause(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)

        result = adapter.execute("spotify.pause", {}, _credentials())
        assert result["status"] == "paused"

    def test_skip_next(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)

        result = adapter.execute("spotify.skip_next", {}, _credentials())
        assert result["status"] == "skipped_next"

    def test_skip_previous(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)

        result = adapter.execute("spotify.skip_previous", {}, _credentials())
        assert result["status"] == "skipped_previous"


class TestPlaylists:
    def test_get_playlists(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "items": [
                            {
                                "id": "pl1",
                                "name": "My Playlist",
                                "description": "Test playlist",
                                "owner": {"display_name": "testuser"},
                                "tracks": {"total": 10},
                                "public": False,
                            },
                        ],
                        "total": 1,
                        "offset": 0,
                        "limit": 20,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute("spotify.get_playlists", {}, _credentials())

        assert len(result["items"]) == 1
        assert result["items"][0]["name"] == "My Playlist"
        assert result["items"][0]["tracks_total"] == 10

    def test_get_playlist_tracks(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "items": [
                            {
                                "track": {
                                    "id": "t1",
                                    "name": "Track 1",
                                    "artists": [{"name": "Artist 1"}],
                                    "album": {"name": "Album 1"},
                                    "duration_ms": 180000,
                                },
                                "added_at": "2026-01-01T00:00:00Z",
                            },
                        ],
                        "total": 1,
                        "offset": 0,
                        "limit": 20,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute(
            "spotify.get_playlist_tracks",
            {"playlist_id": "pl1"},
            _credentials(),
        )

        assert len(result["items"]) == 1
        assert result["items"][0]["name"] == "Track 1"
        assert session.request.call_args.args[1] == f"{API_BASE}/playlists/pl1/items"

    def test_get_playlist_tracks_clamps_limit(self):
        session = fake_session([FakeResponse(200, json_body={"items": []})])
        adapter = _adapter_with(session)

        adapter.execute(
            "spotify.get_playlist_tracks",
            {"playlist_id": "pl1", "limit": 100},
            _credentials(),
        )

        params = session.request.call_args.kwargs["params"]
        assert params == {"limit": 50, "offset": 0}

    def test_get_playlist_tracks_reads_item_key(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "items": [
                            {
                                "item": {
                                    "id": "t2",
                                    "name": "New Shape",
                                    "artists": [],
                                    "album": {"name": "A"},
                                },
                                "added_at": "2026-03-01T00:00:00Z",
                            }
                        ],
                        "total": 1,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute(
            "spotify.get_playlist_tracks", {"playlist_id": "pl1"}, _credentials()
        )

        assert result["items"][0]["id"] == "t2"

    def test_get_playlists_reads_items_total(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "items": [{"id": "pl1", "name": "P", "items": {"total": 7}}],
                        "total": 1,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute("spotify.get_playlists", {}, _credentials())

        assert result["items"][0]["tracks_total"] == 7

    def test_create_playlist(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "id": "newpl",
                        "name": "New Playlist",
                        "external_urls": {
                            "spotify": "https://open.spotify.com/playlist/newpl"
                        },
                    },
                ),
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute(
            "spotify.create_playlist",
            {"name": "New Playlist", "description": "A test playlist"},
            _credentials(),
        )

        assert result["id"] == "newpl"
        assert result["name"] == "New Playlist"
        assert result["url"] == "https://open.spotify.com/playlist/newpl"
        assert session.request.call_count == 1
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API_BASE}/me/playlists"
        assert call.kwargs["json"] == {
            "name": "New Playlist",
            "public": False,
            "description": "A test playlist",
        }

    def test_create_collaborative_playlist(self):
        session = fake_session([FakeResponse(201, json_body={"id": "c1"})])
        adapter = _adapter_with(session)

        adapter.execute(
            "spotify.create_playlist",
            {"name": "Shared", "collaborative": True},
            _credentials(),
        )

        assert session.request.call_args.kwargs["json"]["collaborative"] is True

    def test_add_to_playlist(self):
        session = fake_session([FakeResponse(201, json_body={"snapshot_id": "snap1"})])
        adapter = _adapter_with(session)

        result = adapter.execute(
            "spotify.add_to_playlist",
            {"playlist_id": "pl1", "uris": ["spotify:track:abc"]},
            _credentials(),
        )

        assert result["snapshot_id"] == "snap1"
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API_BASE}/playlists/pl1/items"
        assert call.kwargs["json"] == {"uris": ["spotify:track:abc"]}

    def test_playlist_id_rejects_path_characters(self):
        adapter = _adapter_with(fake_session([]))

        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "spotify.add_to_playlist",
                {"playlist_id": "../me", "uris": ["spotify:track:abc"]},
                _credentials(),
            )

        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize(
        "capability", ["spotify.add_to_playlist", "spotify.remove_from_playlist"]
    )
    def test_playlist_writes_reject_over_100_uris(self, capability):
        adapter = _adapter_with(fake_session([]))
        uris = [f"spotify:track:t{i}" for i in range(101)]

        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                capability, {"playlist_id": "pl1", "uris": uris}, _credentials()
            )

        assert exc.value.code == BAD_REQUEST
        assert "100" in exc.value.message

    def test_remove_from_playlist(self):
        session = fake_session([FakeResponse(200, json_body={"snapshot_id": "snap2"})])
        adapter = _adapter_with(session)

        result = adapter.execute(
            "spotify.remove_from_playlist",
            {
                "playlist_id": "pl1",
                "uris": ["spotify:track:abc"],
                "snapshot_id": "snap1",
            },
            _credentials(),
        )

        assert result["snapshot_id"] == "snap2"
        call = session.request.call_args
        assert call.args[0] == "DELETE"
        assert call.args[1] == f"{API_BASE}/playlists/pl1/items"
        assert call.kwargs["json"] == {
            "items": [{"uri": "spotify:track:abc"}],
            "snapshot_id": "snap1",
        }


class TestSearch:
    def test_search_tracks(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "tracks": {
                            "items": [
                                {
                                    "id": "t1",
                                    "name": "Found Track",
                                    "uri": "spotify:track:t1",
                                    "type": "track",
                                    "artists": [{"name": "Some Artist"}],
                                    "album": {"name": "Some Album"},
                                },
                            ],
                            "total": 1,
                        },
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute(
            "spotify.search",
            {"query": "test search", "type": "track"},
            _credentials(),
        )

        assert len(result["tracks"]["items"]) == 1
        assert result["tracks"]["items"][0]["name"] == "Found Track"

    def test_search_clamps_limit_and_offset(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)

        adapter.execute(
            "spotify.search",
            {"query": "x", "limit": 50, "offset": 5000},
            _credentials(),
        )

        params = session.request.call_args.kwargs["params"]
        assert params["limit"] == 10
        assert params["offset"] == 1000

    def test_search_shows_skips_null_items(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "shows": {
                            "items": [
                                None,
                                {"id": "s1", "name": "Pod", "type": "show"},
                            ],
                            "total": 2,
                        },
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute(
            "spotify.search",
            {"query": "pod", "type": "show", "include_external": "audio"},
            _credentials(),
        )

        assert result["shows"]["items"] == [
            {"id": "s1", "name": "Pod", "uri": None, "type": "show"}
        ]
        params = session.request.call_args.kwargs["params"]
        assert params["type"] == "show"
        assert params["include_external"] == "audio"


class TestLibrary:
    def test_get_saved_tracks(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "items": [
                            {
                                "track": {
                                    "id": "t1",
                                    "name": "Saved Track",
                                    "artists": [{"name": "Saved Artist"}],
                                    "album": {"name": "Saved Album"},
                                    "duration_ms": 240000,
                                },
                                "added_at": "2026-01-15T00:00:00Z",
                            },
                        ],
                        "total": 1,
                        "offset": 0,
                        "limit": 20,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute("spotify.get_saved_tracks", {}, _credentials())

        assert len(result["items"]) == 1
        assert result["items"][0]["name"] == "Saved Track"

    def test_save_tracks(self):
        session = fake_session([FakeResponse(200)])
        adapter = _adapter_with(session)

        result = adapter.execute(
            "spotify.save_tracks",
            {"ids": ["track1", "track2"]},
            _credentials(),
        )

        assert result["saved"] is True
        assert result["count"] == 2
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.args[1] == f"{API_BASE}/me/library"
        assert call.kwargs["params"] == {
            "uris": "spotify:track:track1,spotify:track:track2"
        }

    def test_save_tracks_batches_by_forty(self):
        session = fake_session([FakeResponse(200), FakeResponse(200)])
        adapter = _adapter_with(session)
        ids = [f"t{i}" for i in range(50)]

        result = adapter.execute("spotify.save_tracks", {"ids": ids}, _credentials())

        assert result["count"] == 50
        calls = session.request.call_args_list
        assert len(calls) == 2
        assert len(calls[0].kwargs["params"]["uris"].split(",")) == 40
        assert len(calls[1].kwargs["params"]["uris"].split(",")) == 10

    def test_save_tracks_rejects_bad_id(self):
        adapter = _adapter_with(fake_session([]))

        with pytest.raises(ExecutionError) as exc:
            adapter.execute("spotify.save_tracks", {"ids": ["a,b"]}, _credentials())

        assert exc.value.code == BAD_REQUEST

    def test_remove_saved_tracks(self):
        session = fake_session([FakeResponse(200)])
        adapter = _adapter_with(session)

        result = adapter.execute(
            "spotify.remove_saved_tracks",
            {"ids": ["track1"]},
            _credentials(),
        )

        assert result["removed"] is True
        assert result["count"] == 1
        call = session.request.call_args
        assert call.args[0] == "DELETE"
        assert call.args[1] == f"{API_BASE}/me/library"
        assert call.kwargs["params"] == {"uris": "spotify:track:track1"}


class TestErrorHandling:
    def test_401_raises_invalid_token(self):
        session = fake_session([FakeResponse(401)])
        adapter = _adapter_with(session)

        with pytest.raises(Exception) as exc_info:
            adapter.execute("spotify.get_playback", {}, _credentials())

        assert (
            "unauthorized" in str(exc_info.value).lower()
            or "invalid_token" in str(exc_info.value).lower()
        )

    def test_429_raises_rate_limited(self):
        session = fake_session(
            [
                FakeResponse(429, headers={"Retry-After": "0"}),
                FakeResponse(429, headers={"Retry-After": "0"}),
                FakeResponse(429, headers={"Retry-After": "0"}),
                FakeResponse(429, headers={"Retry-After": "0"}),
            ]
        )
        adapter = _adapter_with(session)

        with pytest.raises(Exception) as exc_info:
            adapter.execute("spotify.get_playback", {}, _credentials())

        assert "rate limit" in str(exc_info.value).lower()

    def test_404_raises_not_found(self):
        session = fake_session([FakeResponse(404)])
        adapter = _adapter_with(session)

        with pytest.raises(Exception) as exc_info:
            adapter.execute(
                "spotify.get_playlist_tracks",
                {"playlist_id": "nonexistent"},
                _credentials(),
            )

        assert "not found" in str(exc_info.value).lower()

    def test_unknown_capability(self):
        adapter = SpotifyAdapter()
        with pytest.raises(Exception) as exc_info:
            adapter.execute("spotify.nonexistent", {}, _credentials())

        assert "unknown capability" in str(exc_info.value)

    def test_500_raises_upstream_error(self):
        session = fake_session(
            [
                FakeResponse(500),
                FakeResponse(500),
                FakeResponse(500),
                FakeResponse(500),
            ]
        )
        adapter = _adapter_with(session)

        with pytest.raises(Exception) as exc_info:
            adapter.execute("spotify.get_playback", {}, _credentials())

        assert "upstream" in str(exc_info.value).lower() or "500" in str(exc_info.value)


class TestListDevices:
    def test_list_devices(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "devices": [
                            {
                                "id": "dev1",
                                "name": "My Speaker",
                                "type": "Speaker",
                                "is_active": True,
                                "volume_percent": 50,
                            }
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("spotify.list_devices", {}, _credentials())
        assert result["devices"][0]["id"] == "dev1"


class TestAddToQueue:
    def test_requires_uri(self):
        from constellation_connector import BAD_REQUEST, ExecutionError

        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("spotify.add_to_queue", {"confirm": True}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_requires_confirm(self):
        from constellation_connector import BAD_REQUEST, ExecutionError

        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "spotify.add_to_queue",
                {"uri": "spotify:track:x"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_add_to_queue(self):
        session = fake_session([FakeResponse(204, json_body=None)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "spotify.add_to_queue",
            {
                "uri": "spotify:track:x",
                "device_id": "dev1",
                "confirm": True,
            },
            _credentials(),
        )
        assert result == {"status": "queued"}
        sent = session.request.call_args.kwargs["params"]
        assert sent["uri"] == "spotify:track:x"
        assert sent["device_id"] == "dev1"


class TestGetSavedAlbums:
    def test_get(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "items": [
                            {
                                "added_at": "2024-01-01T00:00:00Z",
                                "album": {"id": "a1", "name": "X"},
                            }
                        ],
                        "total": 1,
                        "offset": 0,
                        "limit": 20,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("spotify.get_saved_albums", {}, _credentials())
        assert result["items"][0]["album"]["id"] == "a1"
        assert result["total"] == 1


class TestGetTopItems:
    def test_invalid_type(self):
        from constellation_connector import BAD_REQUEST, ExecutionError

        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("spotify.get_top_items", {"type": "albums"}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_invalid_time_range(self):
        from constellation_connector import BAD_REQUEST, ExecutionError

        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "spotify.get_top_items",
                {"type": "tracks", "time_range": "wrong"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_tracks(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "items": [{"id": "t1", "name": "Song"}],
                        "total": 1,
                        "offset": 0,
                        "limit": 20,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "spotify.get_top_items",
            {"type": "tracks", "time_range": "short_term"},
            _credentials(),
        )
        assert result["items"][0]["id"] == "t1"
        url = session.request.call_args.args[1]
        assert url.endswith("/me/top/tracks")
        params = session.request.call_args.kwargs["params"]
        assert params["time_range"] == "short_term"


def _last_call(session):
    call = session.request.call_args
    return call.args[0], call.args[1], call.kwargs


class TestPlayerExtras:
    def test_transfer_playback(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)

        result = adapter.execute(
            "spotify.transfer_playback",
            {"device_id": "dev2", "play": True},
            _credentials(),
        )

        assert result == {"status": "transferred", "device_id": "dev2"}
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("PUT", f"{API_BASE}/me/player")
        assert kwargs["json"] == {"device_ids": ["dev2"], "play": True}

    def test_transfer_playback_requires_device(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("spotify.transfer_playback", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_get_currently_playing(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "is_playing": True,
                        "progress_ms": 10,
                        "currently_playing_type": "episode",
                        "context": {"uri": "spotify:show:s1"},
                        "item": {"id": "e1", "type": "episode"},
                        "actions": {"disallows": {}},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute(
            "spotify.get_currently_playing", {"market": "US"}, _credentials()
        )

        assert result["item"]["id"] == "e1"
        assert result["currently_playing_type"] == "episode"
        assert "actions" not in result
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("GET", f"{API_BASE}/me/player/currently-playing")
        assert kwargs["params"] == {"additional_types": "track,episode", "market": "US"}

    def test_get_currently_playing_nothing_active(self):
        adapter = _adapter_with(fake_session([FakeResponse(204)]))
        result = adapter.execute("spotify.get_currently_playing", {}, _credentials())
        assert result == {"is_playing": False, "item": None}

    def test_seek(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)

        result = adapter.execute(
            "spotify.seek", {"position_ms": 25000, "device_id": "d1"}, _credentials()
        )

        assert result == {"status": "seeked", "position_ms": 25000}
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("PUT", f"{API_BASE}/me/player/seek")
        assert kwargs["params"] == {"position_ms": 25000, "device_id": "d1"}

    def test_seek_rejects_negative(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("spotify.seek", {"position_ms": -1}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_set_repeat(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)

        result = adapter.execute(
            "spotify.set_repeat", {"state": "track"}, _credentials()
        )

        assert result == {"status": "repeat_set", "state": "track"}
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("PUT", f"{API_BASE}/me/player/repeat")
        assert kwargs["params"] == {"state": "track"}

    def test_set_repeat_rejects_unknown_state(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("spotify.set_repeat", {"state": "all"}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_set_volume(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)

        result = adapter.execute(
            "spotify.set_volume", {"volume_percent": 40}, _credentials()
        )

        assert result == {"status": "volume_set", "volume_percent": 40}
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("PUT", f"{API_BASE}/me/player/volume")
        assert kwargs["params"] == {"volume_percent": 40}

    def test_set_volume_rejects_out_of_range(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "spotify.set_volume", {"volume_percent": 101}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_set_shuffle(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)

        result = adapter.execute(
            "spotify.set_shuffle", {"state": False, "device_id": "d1"}, _credentials()
        )

        assert result == {"status": "shuffle_set", "state": False}
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("PUT", f"{API_BASE}/me/player/shuffle")
        assert kwargs["params"] == {"state": "false", "device_id": "d1"}

    def test_set_shuffle_requires_bool(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("spotify.set_shuffle", {"state": "yes"}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_get_recently_played(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "items": [{"track": {"id": "t1"}, "played_at": "2026-10-01"}],
                        "cursors": {"after": "1700", "before": "1600"},
                        "next": "https://api.spotify.com/v1/me/player/recently-played?before=1600",
                        "limit": 5,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute(
            "spotify.get_recently_played",
            {"limit": 5, "before": 1700000000000},
            _credentials(),
        )

        assert result["items"][0]["track"]["id"] == "t1"
        assert result["cursors"] == {"after": 1700, "before": 1600}
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("GET", f"{API_BASE}/me/player/recently-played")
        assert kwargs["params"] == {"limit": 5, "before": 1700000000000}

    def test_get_recently_played_accepts_string_cursor(self):
        session = fake_session([FakeResponse(200, json_body={"items": []})])
        adapter = _adapter_with(session)

        adapter.execute(
            "spotify.get_recently_played", {"after": "1700"}, _credentials()
        )

        _, _, kwargs = _last_call(session)
        assert kwargs["params"] == {"limit": 20, "after": 1700}

    def test_get_recently_played_rejects_non_numeric_cursor(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "spotify.get_recently_played", {"after": "abc"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_get_recently_played_rejects_both_cursors(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "spotify.get_recently_played",
                {"after": 1, "before": 2},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_get_queue(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "currently_playing": {"id": "t1"},
                        "queue": [{"id": "t2"}, {"id": "t3"}],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute("spotify.get_queue", {}, _credentials())

        assert result["currently_playing"]["id"] == "t1"
        assert [q["id"] for q in result["queue"]] == ["t2", "t3"]
        method, url, _ = _last_call(session)
        assert (method, url) == ("GET", f"{API_BASE}/me/player/queue")


class TestCatalog:
    @pytest.mark.parametrize(
        "capability,path",
        [
            ("spotify.get_album", "/albums/abc123"),
            ("spotify.get_track", "/tracks/abc123"),
            ("spotify.get_show", "/shows/abc123"),
            ("spotify.get_episode", "/episodes/abc123"),
            ("spotify.get_audiobook", "/audiobooks/abc123"),
            ("spotify.get_chapter", "/chapters/abc123"),
        ],
    )
    def test_get_entity(self, capability, path):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "abc123", "name": "Thing"})]
        )
        adapter = _adapter_with(session)

        result = adapter.execute(
            capability, {"id": "abc123", "market": "SE"}, _credentials()
        )

        assert result == {"id": "abc123", "name": "Thing"}
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("GET", f"{API_BASE}{path}")
        assert kwargs["params"] == {"market": "SE"}

    def test_get_artist_has_no_market(self):
        session = fake_session([FakeResponse(200, json_body={"id": "ar1"})])
        adapter = _adapter_with(session)

        adapter.execute("spotify.get_artist", {"id": "ar1"}, _credentials())

        method, url, kwargs = _last_call(session)
        assert (method, url) == ("GET", f"{API_BASE}/artists/ar1")
        assert kwargs["params"] is None

    @pytest.mark.parametrize(
        "capability,path",
        [
            ("spotify.get_album_tracks", "/albums/x1/tracks"),
            ("spotify.get_show_episodes", "/shows/x1/episodes"),
            ("spotify.get_audiobook_chapters", "/audiobooks/x1/chapters"),
            ("spotify.get_artist_albums", "/artists/x1/albums"),
        ],
    )
    def test_get_children(self, capability, path):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "items": [{"id": "c1"}],
                        "total": 30,
                        "offset": 10,
                        "limit": 5,
                        "href": "ignored",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute(
            capability, {"id": "x1", "limit": 5, "offset": 10}, _credentials()
        )

        assert result == {
            "items": [{"id": "c1"}],
            "total": 30,
            "offset": 10,
            "limit": 5,
        }
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("GET", f"{API_BASE}{path}")
        assert kwargs["params"] == {"limit": 5, "offset": 10}

    def test_artist_albums_include_groups(self):
        session = fake_session([FakeResponse(200, json_body={"items": []})])
        adapter = _adapter_with(session)

        adapter.execute(
            "spotify.get_artist_albums",
            {"id": "x1", "include_groups": ["album", "single"]},
            _credentials(),
        )

        params = session.request.call_args.kwargs["params"]
        assert params["include_groups"] == "album,single"

    def test_artist_albums_rejects_unknown_group(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "spotify.get_artist_albums",
                {"id": "x1", "include_groups": ["mixtape"]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_entity_id_is_validated(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("spotify.get_album", {"id": "abc/../../me"}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_limit_is_clamped(self):
        session = fake_session([FakeResponse(200, json_body={"items": []})])
        adapter = _adapter_with(session)

        adapter.execute(
            "spotify.get_album_tracks", {"id": "x1", "limit": 500}, _credentials()
        )

        assert session.request.call_args.kwargs["params"]["limit"] == 50


class TestPlaylistManagement:
    def test_get_playlist(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "pl1", "name": "Mix"})]
        )
        adapter = _adapter_with(session)

        result = adapter.execute(
            "spotify.get_playlist",
            {"playlist_id": "pl1", "fields": "name,items.total"},
            _credentials(),
        )

        assert result["name"] == "Mix"
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("GET", f"{API_BASE}/playlists/pl1")
        assert kwargs["params"] == {
            "additional_types": "track,episode",
            "fields": "name,items.total",
        }

    def test_update_playlist(self):
        session = fake_session([FakeResponse(200)])
        adapter = _adapter_with(session)

        result = adapter.execute(
            "spotify.update_playlist",
            {"playlist_id": "pl1", "name": "Renamed", "public": False},
            _credentials(),
        )

        assert result == {
            "status": "updated",
            "playlist_id": "pl1",
            "name": "Renamed",
            "public": False,
        }
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("PUT", f"{API_BASE}/playlists/pl1")
        assert kwargs["json"] == {"name": "Renamed", "public": False}

    def test_update_playlist_requires_a_change(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "spotify.update_playlist", {"playlist_id": "pl1"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_reorder_playlist_items(self):
        session = fake_session([FakeResponse(200, json_body={"snapshot_id": "s2"})])
        adapter = _adapter_with(session)

        result = adapter.execute(
            "spotify.reorder_playlist_items",
            {
                "playlist_id": "pl1",
                "range_start": 3,
                "insert_before": 0,
                "range_length": 2,
                "snapshot_id": "s1",
            },
            _credentials(),
        )

        assert result == {"snapshot_id": "s2"}
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("PUT", f"{API_BASE}/playlists/pl1/items")
        assert kwargs["json"] == {
            "range_start": 3,
            "insert_before": 0,
            "range_length": 2,
            "snapshot_id": "s1",
        }

    def test_reorder_requires_positions(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "spotify.reorder_playlist_items",
                {"playlist_id": "pl1", "range_start": 0},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_replace_playlist_items(self):
        session = fake_session([FakeResponse(200, json_body={"snapshot_id": "s3"})])
        adapter = _adapter_with(session)

        result = adapter.execute(
            "spotify.replace_playlist_items",
            {
                "playlist_id": "pl1",
                "uris": ["spotify:track:a1", "spotify:episode:e1"],
            },
            _credentials(),
        )

        assert result == {"snapshot_id": "s3", "count": 2}
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("PUT", f"{API_BASE}/playlists/pl1/items")
        assert kwargs["json"] == {"uris": ["spotify:track:a1", "spotify:episode:e1"]}

    def test_replace_with_empty_list_clears(self):
        session = fake_session([FakeResponse(200, json_body={"snapshot_id": "s4"})])
        adapter = _adapter_with(session)

        result = adapter.execute(
            "spotify.replace_playlist_items",
            {"playlist_id": "pl1", "uris": []},
            _credentials(),
        )

        assert result["count"] == 0
        assert session.request.call_args.kwargs["json"] == {"uris": []}

    def test_replace_rejects_album_uri(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "spotify.replace_playlist_items",
                {"playlist_id": "pl1", "uris": ["spotify:album:a1"]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_get_playlist_cover(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[{"url": "https://i.scdn.co/image/x", "height": 640}],
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute(
            "spotify.get_playlist_cover", {"playlist_id": "pl1"}, _credentials()
        )

        assert result["images"][0]["url"] == "https://i.scdn.co/image/x"
        method, url, _ = _last_call(session)
        assert (method, url) == ("GET", f"{API_BASE}/playlists/pl1/images")


class TestLibraryAndFollows:
    @pytest.mark.parametrize(
        "capability,method,uri,flag",
        [
            ("spotify.save_to_library", "PUT", "spotify:album:al1", "saved"),
            ("spotify.remove_from_library", "DELETE", "spotify:show:sh1", "removed"),
            ("spotify.follow", "PUT", "spotify:artist:ar1", "followed"),
            ("spotify.unfollow", "DELETE", "spotify:user:some.user", "unfollowed"),
            ("spotify.follow_playlist", "PUT", "spotify:playlist:pl1", "followed"),
            (
                "spotify.unfollow_playlist",
                "DELETE",
                "spotify:playlist:pl1",
                "unfollowed",
            ),
        ],
    )
    def test_library_writes(self, capability, method, uri, flag):
        session = fake_session([FakeResponse(200)])
        adapter = _adapter_with(session)

        result = adapter.execute(capability, {"uris": [uri]}, _credentials())

        assert result == {flag: True, "count": 1}
        sent_method, url, kwargs = _last_call(session)
        assert (sent_method, url) == (method, f"{API_BASE}/me/library")
        assert kwargs["params"] == {"uris": uri}

    @pytest.mark.parametrize(
        "capability,uri",
        [
            ("spotify.save_to_library", "spotify:artist:ar1"),
            ("spotify.follow", "spotify:track:t1"),
            ("spotify.follow_playlist", "spotify:album:a1"),
            ("spotify.check_saved_items", "spotify:track:a,b"),
            ("spotify.save_to_library", "not-a-uri"),
        ],
    )
    def test_rejects_wrong_uri_type(self, capability, uri):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, {"uris": [uri]}, _credentials())
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize(
        "capability,uris",
        [
            ("spotify.check_saved_items", ["spotify:track:t1", "spotify:album:a1"]),
            ("spotify.check_following", ["spotify:artist:a1", "spotify:user:u1"]),
            (
                "spotify.check_following_playlist",
                ["spotify:playlist:p1", "spotify:playlist:p2"],
            ),
        ],
    )
    def test_library_contains(self, capability, uris):
        session = fake_session([FakeResponse(200, json_body=[True, False])])
        adapter = _adapter_with(session)

        result = adapter.execute(capability, {"uris": uris}, _credentials())

        assert result == {
            "results": [
                {"uri": uris[0], "saved": True},
                {"uri": uris[1], "saved": False},
            ]
        }
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("GET", f"{API_BASE}/me/library/contains")
        assert kwargs["params"] == {"uris": ",".join(uris)}

    def test_contains_batches(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=[True] * 40),
                FakeResponse(200, json_body=[False] * 5),
            ]
        )
        adapter = _adapter_with(session)
        uris = [f"spotify:track:t{i}" for i in range(45)]

        result = adapter.execute(
            "spotify.check_saved_items", {"uris": uris}, _credentials()
        )

        assert len(result["results"]) == 45
        assert result["results"][39]["saved"] is True
        assert result["results"][40] == {"uri": "spotify:track:t40", "saved": False}
        assert session.request.call_count == 2

    def test_get_followed_artists(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "artists": {
                            "items": [{"id": "ar1"}],
                            "total": 3,
                            "limit": 1,
                            "cursors": {"after": "ar1"},
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute(
            "spotify.get_followed_artists",
            {"limit": 1, "after": "ar0"},
            _credentials(),
        )

        assert result == {
            "items": [{"id": "ar1"}],
            "total": 3,
            "limit": 1,
            "next_after": "ar1",
        }
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("GET", f"{API_BASE}/me/following")
        assert kwargs["params"] == {"type": "artist", "limit": 1, "after": "ar0"}

    @pytest.mark.parametrize(
        "capability,path,market",
        [
            ("spotify.get_saved_shows", "/me/shows", False),
            ("spotify.get_saved_episodes", "/me/episodes", True),
            ("spotify.get_saved_audiobooks", "/me/audiobooks", False),
        ],
    )
    def test_saved_lists(self, capability, path, market):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"items": [{"added_at": "x"}], "total": 1, "limit": 10},
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute(
            capability, {"limit": 10, "market": "DE"}, _credentials()
        )

        assert result == {
            "items": [{"added_at": "x"}],
            "total": 1,
            "offset": 0,
            "limit": 10,
        }
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("GET", f"{API_BASE}{path}")
        expected = {"limit": 10, "offset": 0}
        if market:
            expected["market"] = "DE"
        assert kwargs["params"] == expected


class TestUsers:
    def test_get_me(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "u1",
                        "display_name": "User One",
                        "product": "premium",
                        "uri": "spotify:user:u1",
                        "external_urls": {
                            "spotify": "https://open.spotify.com/user/u1"
                        },
                        "images": [],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute("spotify.get_me", {}, _credentials())

        assert result == {
            "id": "u1",
            "display_name": "User One",
            "email": None,
            "product": "premium",
            "country": None,
            "uri": "spotify:user:u1",
            "url": "https://open.spotify.com/user/u1",
        }
        method, url, _ = _last_call(session)
        assert (method, url) == ("GET", f"{API_BASE}/me")

    def test_verify_uses_get_me_once(self):
        session = fake_session([FakeResponse(200, json_body={"id": "u1"})])
        adapter = _adapter_with(session)

        result = adapter.verify(_credentials())

        assert result["verified"] is True
        assert result["verified_capability_id"] == "spotify.get_me"
        assert session.request.call_count == 1
        assert session.request.call_args.args[:2] == ("GET", f"{API_BASE}/me")

    def test_verify_401_is_invalid_token_without_fallback(self):
        session = fake_session([FakeResponse(401)])
        adapter = _adapter_with(session)

        result = adapter.verify(_credentials())

        assert result["verified"] is False
        assert result["error_code"] == "INVALID_TOKEN"
        assert session.request.call_count == 1

    def test_verify_probe_is_declared_and_not_destructive(self):
        cap = next(c for c in CAPABILITIES if c["capability_id"] == "spotify.get_me")
        assert not cap.get("destructive")


class TestCapabilityDeclarations:
    def test_every_capability_has_a_handler(self):
        declared = {c["capability_id"] for c in CAPABILITIES}
        assert declared == set(SpotifyAdapter().handlers())

    def test_get_me_declares_optional_profile_scopes(self):
        cap = next(c for c in CAPABILITIES if c["capability_id"] == "spotify.get_me")
        options = {o["scope"]: o for o in cap["scope_options"]}
        assert set(options) == {"user-read-email", "user-read-private"}
        assert all(not o["default"] for o in options.values())

    def test_ids_are_unique(self):
        ids = [c["capability_id"] for c in CAPABILITIES]
        assert len(ids) == len(set(ids))

    def test_enum_from_targets_exist(self):
        known = {c["capability_id"] for c in CAPABILITIES}

        def walk(node):
            if isinstance(node, dict):
                if "x-enum-from" in node:
                    assert node["x-enum-from"] in known
                for value in node.values():
                    walk(value)

        for cap in CAPABILITIES:
            walk(cap["parameter_schema"])

    def test_every_scoped_capability_is_under_its_scope_option(self):
        listed: dict[str, set] = {}
        for cap in CAPABILITIES:
            for option in cap.get("scope_options", []):
                listed.setdefault(option["scope"], set()).update(option["capabilities"])
        for cap in CAPABILITIES:
            for scope in cap["required_scopes"]:
                assert cap["capability_id"] in listed.get(scope, set()), (
                    cap["capability_id"],
                    scope,
                )

    def test_param_descriptions_are_short_ui_copy(self):
        for cap in CAPABILITIES:
            for name, prop in cap["parameter_schema"].get("properties", {}).items():
                desc = prop.get("description", "")
                assert len(desc) <= 100, (cap["capability_id"], name)
                assert "—" not in desc and "–" not in desc

    def test_write_capabilities_are_not_read(self):
        writes = {
            "play",
            "pause",
            "skip_next",
            "skip_previous",
            "add_to_queue",
            "transfer_playback",
            "seek",
            "set_repeat",
            "set_volume",
            "set_shuffle",
            "create_playlist",
            "add_to_playlist",
            "remove_from_playlist",
            "update_playlist",
            "reorder_playlist_items",
            "replace_playlist_items",
            "save_tracks",
            "remove_saved_tracks",
            "save_to_library",
            "remove_from_library",
            "follow",
            "unfollow",
            "follow_playlist",
            "unfollow_playlist",
        }
        for cap in CAPABILITIES:
            short = cap["capability_id"].removeprefix("spotify.")
            assert (cap["effect"] != "read") is (short in writes), short
