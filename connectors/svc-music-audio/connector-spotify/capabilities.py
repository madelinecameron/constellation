"""Spotify capability declarations — plain dicts, converted to proto by the package."""

CAPABILITIES = [
    # --- Playback ---
    {
        "capability_id": "spotify.get_playback",
        "provider": "spotify",
        "description": "Get the current playback state including track, device, and progress",
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": ["user-read-playback-state"],
        "scope_options": [
            {
                "scope": "user-read-playback-state",
                "label": "View playback state",
                "capabilities": [
                    "spotify.get_playback",
                    "spotify.list_devices",
                    "spotify.get_queue",
                ],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "spotify.play",
        "provider": "spotify",
        "destructive": True,
        "description": "Start or resume playback, optionally with specific tracks or context",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "uris": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Spotify URIs to play (e.g. ['spotify:track:...'])",
                },
                "context_uri": {
                    "type": "string",
                    "description": "Spotify URI of context to play (album, artist, playlist)",
                },
                "offset": {
                    "type": "object",
                    "description": 'Where in the context to start (e.g. {"position": 0})',
                },
                "device_id": {
                    "type": "string",
                    "description": "Target device ID",
                    "x-enum-from": "spotify.list_devices",
                },
            },
        },
        "required_scopes": ["user-modify-playback-state"],
        "scope_options": [
            {
                "scope": "user-modify-playback-state",
                "label": "Control playback (play, pause, skip)",
                "capabilities": [
                    "spotify.play",
                    "spotify.pause",
                    "spotify.skip_next",
                    "spotify.skip_previous",
                    "spotify.add_to_queue",
                    "spotify.transfer_playback",
                    "spotify.seek",
                    "spotify.set_repeat",
                    "spotify.set_volume",
                    "spotify.set_shuffle",
                ],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "spotify.pause",
        "provider": "spotify",
        "destructive": True,
        "description": "Pause playback on the active device",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "device_id": {
                    "type": "string",
                    "description": "Target device ID",
                    "x-enum-from": "spotify.list_devices",
                },
            },
        },
        "required_scopes": ["user-modify-playback-state"],
    },
    {
        "capability_id": "spotify.skip_next",
        "provider": "spotify",
        "destructive": True,
        "description": "Skip to the next track",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "device_id": {
                    "type": "string",
                    "description": "Target device ID",
                    "x-enum-from": "spotify.list_devices",
                },
            },
        },
        "required_scopes": ["user-modify-playback-state"],
    },
    {
        "capability_id": "spotify.skip_previous",
        "provider": "spotify",
        "destructive": True,
        "description": "Skip to the previous track",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "device_id": {
                    "type": "string",
                    "description": "Target device ID",
                    "x-enum-from": "spotify.list_devices",
                },
            },
        },
        "required_scopes": ["user-modify-playback-state"],
    },
    # --- Playlists ---
    {
        "capability_id": "spotify.get_playlists",
        "provider": "spotify",
        "description": "Get the current user's playlists",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 50,
                    "default": 20,
                    "description": "Number of playlists to return",
                },
                "offset": {
                    "type": "integer",
                    "minimum": 0,
                    "default": 0,
                    "description": "Offset for pagination",
                },
            },
        },
        "required_scopes": ["playlist-read-private"],
        "scope_options": [
            {
                "scope": "playlist-read-private",
                "label": "Read private playlists",
                "capabilities": [
                    "spotify.get_playlists",
                    "spotify.get_playlist_tracks",
                    "spotify.get_playlist",
                    "spotify.check_following_playlist",
                ],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "spotify.get_playlist_tracks",
        "provider": "spotify",
        "description": "Get tracks in a specific playlist",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "playlist_id": {
                    "type": "string",
                    "description": "Spotify playlist ID",
                    "x-enum-from": "spotify.get_playlists",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 50,
                    "default": 20,
                },
                "offset": {
                    "type": "integer",
                    "minimum": 0,
                    "default": 0,
                },
            },
            "required": ["playlist_id"],
        },
        "required_scopes": ["playlist-read-private"],
    },
    {
        "capability_id": "spotify.create_playlist",
        "provider": "spotify",
        "destructive": True,
        "description": "Create a new playlist for the current user",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Playlist name",
                },
                "description": {
                    "type": "string",
                    "description": "Playlist description",
                },
                "public": {
                    "type": "boolean",
                    "default": False,
                    "description": "Whether the playlist is public",
                },
                "collaborative": {
                    "type": "boolean",
                    "description": "Let others edit the playlist; only works when public is false",
                },
            },
            "required": ["name"],
        },
        "required_scopes": ["playlist-modify-private"],
        "scope_options": [
            {
                "scope": "playlist-modify-private",
                "label": "Create and modify private playlists",
                "capabilities": [
                    "spotify.create_playlist",
                    "spotify.add_to_playlist",
                    "spotify.remove_from_playlist",
                    "spotify.update_playlist",
                    "spotify.reorder_playlist_items",
                    "spotify.replace_playlist_items",
                ],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "spotify.add_to_playlist",
        "provider": "spotify",
        "destructive": True,
        "description": "Add tracks to a playlist",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "playlist_id": {
                    "type": "string",
                    "description": "Spotify playlist ID",
                    "x-enum-from": "spotify.get_playlists",
                },
                "uris": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Spotify track URIs to add",
                    "maxItems": 100,
                },
                "position": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Position to insert tracks at",
                },
            },
            "required": ["playlist_id", "uris"],
        },
        "required_scopes": ["playlist-modify-private"],
    },
    {
        "capability_id": "spotify.remove_from_playlist",
        "provider": "spotify",
        "destructive": True,
        "description": "Remove tracks from a playlist",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "playlist_id": {
                    "type": "string",
                    "description": "Spotify playlist ID",
                    "x-enum-from": "spotify.get_playlists",
                },
                "uris": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Spotify track URIs to remove",
                    "maxItems": 100,
                },
                "snapshot_id": {
                    "type": "string",
                    "description": "Playlist version to edit, from an earlier playlist change",
                },
            },
            "required": ["playlist_id", "uris"],
        },
        "required_scopes": ["playlist-modify-private"],
    },
    # --- Search ---
    {
        "capability_id": "spotify.search",
        "provider": "spotify",
        "description": "Search the catalog for music, playlists, podcasts, episodes, or audiobooks",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Search query",
                },
                "type": {
                    "type": "string",
                    "enum": [
                        "track",
                        "artist",
                        "album",
                        "playlist",
                        "show",
                        "episode",
                        "audiobook",
                    ],
                    "default": "track",
                    "description": "Type of items to search for",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 10,
                    "default": 10,
                },
                "offset": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 1000,
                    "default": 0,
                },
                "market": {
                    "type": "string",
                    "description": "ISO 3166-1 alpha-2 country code",
                },
                "include_external": {
                    "type": "string",
                    "enum": ["audio"],
                    "description": "Set to audio to include externally hosted podcast audio",
                },
            },
            "required": ["query"],
        },
        "required_scopes": [],
    },
    # --- Library ---
    {
        "capability_id": "spotify.get_saved_tracks",
        "provider": "spotify",
        "description": "Get the user's saved (liked) tracks",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 50,
                    "default": 20,
                },
                "offset": {
                    "type": "integer",
                    "minimum": 0,
                    "default": 0,
                },
            },
        },
        "required_scopes": ["user-library-read"],
        "scope_options": [
            {
                "scope": "user-library-read",
                "label": "Read your library",
                "capabilities": [
                    "spotify.get_saved_tracks",
                    "spotify.get_saved_albums",
                    "spotify.check_saved_items",
                    "spotify.get_saved_shows",
                    "spotify.get_saved_episodes",
                    "spotify.get_saved_audiobooks",
                ],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "spotify.save_tracks",
        "provider": "spotify",
        "destructive": True,
        "description": "Save tracks to the user's library",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Spotify track IDs to save",
                    "maxItems": 50,
                },
            },
            "required": ["ids"],
        },
        "required_scopes": ["user-library-modify"],
        "scope_options": [
            {
                "scope": "user-library-modify",
                "label": "Modify your library",
                "capabilities": [
                    "spotify.save_tracks",
                    "spotify.remove_saved_tracks",
                    "spotify.save_to_library",
                    "spotify.remove_from_library",
                ],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "spotify.remove_saved_tracks",
        "provider": "spotify",
        "destructive": True,
        "description": "Remove tracks from the user's library",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Spotify track IDs to remove",
                    "maxItems": 50,
                },
            },
            "required": ["ids"],
        },
        "required_scopes": ["user-library-modify"],
    },
    {
        "capability_id": "spotify.list_devices",
        "provider": "spotify",
        "description": "List available Spotify Connect devices for the user.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["user-read-playback-state"],
    },
    {
        "capability_id": "spotify.add_to_queue",
        "provider": "spotify",
        "description": "Append a track or episode to the user's playback queue on the active device. Premium-only.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "uri": {
                    "type": "string",
                    "description": "Track or episode URI, e.g. spotify:track:....",
                },
                "device_id": {
                    "type": "string",
                    "description": "Target device ID from List devices",
                    "x-enum-from": "spotify.list_devices",
                },
                "confirm": {
                    "type": "boolean",
                    "enum": [True, False],
                    "description": "Must be true to perform this destructive operation.",
                },
            },
            "required": ["uri", "confirm"],
        },
        "required_scopes": ["user-modify-playback-state"],
    },
    {
        "capability_id": "spotify.get_saved_albums",
        "provider": "spotify",
        "description": "The user's saved albums.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 50,
                    "default": 20,
                },
                "offset": {"type": "integer", "minimum": 0, "default": 0},
            },
        },
        "required_scopes": ["user-library-read"],
    },
    {
        "capability_id": "spotify.get_top_items",
        "provider": "spotify",
        "description": "The user's top artists or tracks over a time window.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "type": {
                    "type": "string",
                    "enum": ["artists", "tracks"],
                    "default": "tracks",
                },
                "time_range": {
                    "type": "string",
                    "enum": ["short_term", "medium_term", "long_term"],
                    "default": "medium_term",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 50,
                    "default": 20,
                },
                "offset": {"type": "integer", "minimum": 0, "default": 0},
            },
        },
        "required_scopes": ["user-top-read"],
        "scope_options": [
            {
                "scope": "user-top-read",
                "label": "Read top artists and tracks",
                "capabilities": ["spotify.get_top_items"],
                "default": False,
            },
        ],
    },
    # --- Player extras ---
    {
        "capability_id": "spotify.transfer_playback",
        "provider": "spotify",
        "destructive": True,
        "description": "Move playback to another Spotify Connect device. Premium-only.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "device_id": {
                    "type": "string",
                    "description": "Device to move playback to, from List devices",
                    "x-enum-from": "spotify.list_devices",
                },
                "play": {
                    "type": "boolean",
                    "description": "Start playing on the new device; false keeps the current state",
                },
            },
            "required": ["device_id"],
        },
        "required_scopes": ["user-modify-playback-state"],
    },
    {
        "capability_id": "spotify.get_currently_playing",
        "provider": "spotify",
        "description": "Get the track or episode currently playing, with its context and progress",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "market": {
                    "type": "string",
                    "description": "ISO 3166-1 alpha-2 country code for track relinking",
                },
            },
        },
        "required_scopes": ["user-read-currently-playing"],
        "scope_options": [
            {
                "scope": "user-read-currently-playing",
                "label": "View the currently playing item",
                "capabilities": ["spotify.get_currently_playing"],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "spotify.seek",
        "provider": "spotify",
        "destructive": True,
        "description": "Seek to a position in the current track. Premium-only.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "position_ms": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Position in milliseconds; past the end skips to the next track",
                },
                "device_id": {
                    "type": "string",
                    "description": "Target device ID from List devices; defaults to the active device",
                    "x-enum-from": "spotify.list_devices",
                },
            },
            "required": ["position_ms"],
        },
        "required_scopes": ["user-modify-playback-state"],
    },
    {
        "capability_id": "spotify.set_repeat",
        "provider": "spotify",
        "destructive": True,
        "description": "Set the repeat mode for playback. Premium-only.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "state": {
                    "type": "string",
                    "enum": ["track", "context", "off"],
                    "description": "Repeat the track, the whole context, or turn repeat off",
                },
                "device_id": {
                    "type": "string",
                    "description": "Target device ID from List devices; defaults to the active device",
                    "x-enum-from": "spotify.list_devices",
                },
            },
            "required": ["state"],
        },
        "required_scopes": ["user-modify-playback-state"],
    },
    {
        "capability_id": "spotify.set_volume",
        "provider": "spotify",
        "destructive": True,
        "description": "Set the playback volume on the device. Premium-only.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "volume_percent": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 100,
                    "description": "Volume from 0 to 100",
                },
                "device_id": {
                    "type": "string",
                    "description": "Target device ID from List devices; defaults to the active device",
                    "x-enum-from": "spotify.list_devices",
                },
            },
            "required": ["volume_percent"],
        },
        "required_scopes": ["user-modify-playback-state"],
    },
    {
        "capability_id": "spotify.set_shuffle",
        "provider": "spotify",
        "destructive": True,
        "description": "Turn shuffle on or off. Premium-only.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "state": {
                    "type": "boolean",
                    "description": "True to shuffle, false to play in order",
                },
                "device_id": {
                    "type": "string",
                    "description": "Target device ID from List devices; defaults to the active device",
                    "x-enum-from": "spotify.list_devices",
                },
            },
            "required": ["state"],
        },
        "required_scopes": ["user-modify-playback-state"],
    },
    {
        "capability_id": "spotify.get_recently_played",
        "provider": "spotify",
        "description": "Get tracks the user played recently. Podcast episodes are not included.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 50,
                    "default": 20,
                    "description": "Number of tracks to return",
                },
                "after": {
                    "type": "integer",
                    "description": "Unix time in ms; return plays after it. From cursors.after",
                },
                "before": {
                    "type": "integer",
                    "description": "Unix time in ms; return plays before it. From cursors.before",
                },
            },
        },
        "required_scopes": ["user-read-recently-played"],
        "scope_options": [
            {
                "scope": "user-read-recently-played",
                "label": "View recently played tracks",
                "capabilities": ["spotify.get_recently_played"],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "spotify.get_queue",
        "provider": "spotify",
        "description": "Get the currently playing item and the upcoming playback queue",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["user-read-playback-state"],
    },
    # --- Catalog ---
    {
        "capability_id": "spotify.get_album",
        "provider": "spotify",
        "description": "Get an album's details and first page of tracks",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "id": {
                    "type": "string",
                    "description": "Spotify album ID, from search or a track's album.id",
                },
                "market": {
                    "type": "string",
                    "description": "ISO 3166-1 alpha-2 country code; defaults to the user's country",
                },
            },
            "required": ["id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "spotify.get_album_tracks",
        "provider": "spotify",
        "description": "List an album's tracks with track number, duration, and artists, one page at a time",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "id": {
                    "type": "string",
                    "description": "Spotify album ID, from search or a track's album.id",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 50,
                    "default": 20,
                    "description": "Number of items to return",
                },
                "offset": {
                    "type": "integer",
                    "minimum": 0,
                    "default": 0,
                    "description": "Index of the first item, for paging",
                },
                "market": {
                    "type": "string",
                    "description": "ISO 3166-1 alpha-2 country code; defaults to the user's country",
                },
            },
            "required": ["id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "spotify.get_artist",
        "provider": "spotify",
        "description": "Get the full Spotify artist object, with name, images, and URI, by artist ID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "id": {
                    "type": "string",
                    "description": "Spotify artist ID, from search or a track's artists[].id",
                },
            },
            "required": ["id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "spotify.get_artist_albums",
        "provider": "spotify",
        "description": "List an artist's albums, singles, and appearances",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "id": {
                    "type": "string",
                    "description": "Spotify artist ID, from search or a track's artists[].id",
                },
                "include_groups": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": ["album", "single", "appears_on", "compilation"],
                    },
                    "description": "Album types to include; all types when empty",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 50,
                    "default": 20,
                    "description": "Number of items to return",
                },
                "offset": {
                    "type": "integer",
                    "minimum": 0,
                    "default": 0,
                    "description": "Index of the first item, for paging",
                },
                "market": {
                    "type": "string",
                    "description": "ISO 3166-1 alpha-2 country code; defaults to the user's country",
                },
            },
            "required": ["id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "spotify.get_track",
        "provider": "spotify",
        "description": "Get the full Spotify track object, with artists, album, duration, and URI, by track ID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "id": {
                    "type": "string",
                    "description": "Spotify track ID, from search or a playlist",
                },
                "market": {
                    "type": "string",
                    "description": "ISO 3166-1 alpha-2 country code; defaults to the user's country",
                },
            },
            "required": ["id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "spotify.get_show",
        "provider": "spotify",
        "description": "Get a podcast show's details and first page of episodes",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "id": {
                    "type": "string",
                    "description": "Spotify show ID, from search or Get saved shows",
                },
                "market": {
                    "type": "string",
                    "description": "ISO 3166-1 alpha-2 country code; defaults to the user's country",
                },
            },
            "required": ["id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "spotify.get_show_episodes",
        "provider": "spotify",
        "description": "List a podcast show's episodes",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "id": {
                    "type": "string",
                    "description": "Spotify show ID, from search or Get saved shows",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 50,
                    "default": 20,
                    "description": "Number of items to return",
                },
                "offset": {
                    "type": "integer",
                    "minimum": 0,
                    "default": 0,
                    "description": "Index of the first item, for paging",
                },
                "market": {
                    "type": "string",
                    "description": "ISO 3166-1 alpha-2 country code; defaults to the user's country",
                },
            },
            "required": ["id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "spotify.get_episode",
        "provider": "spotify",
        "description": "Get a podcast episode's details",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "id": {
                    "type": "string",
                    "description": "Spotify episode ID, from search or a show's episodes",
                },
                "market": {
                    "type": "string",
                    "description": "ISO 3166-1 alpha-2 country code; defaults to the user's country",
                },
            },
            "required": ["id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "spotify.get_audiobook",
        "provider": "spotify",
        "description": "Get an audiobook's details. Available in a limited set of markets.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "id": {
                    "type": "string",
                    "description": "Spotify audiobook ID, from search or Get saved audiobooks",
                },
                "market": {
                    "type": "string",
                    "description": "ISO 3166-1 alpha-2 country code; defaults to the user's country",
                },
            },
            "required": ["id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "spotify.get_audiobook_chapters",
        "provider": "spotify",
        "description": "List an audiobook's chapters. Available in a limited set of markets.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "id": {
                    "type": "string",
                    "description": "Spotify audiobook ID, from search or Get saved audiobooks",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 50,
                    "default": 20,
                    "description": "Number of items to return",
                },
                "offset": {
                    "type": "integer",
                    "minimum": 0,
                    "default": 0,
                    "description": "Index of the first item, for paging",
                },
                "market": {
                    "type": "string",
                    "description": "ISO 3166-1 alpha-2 country code; defaults to the user's country",
                },
            },
            "required": ["id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "spotify.get_chapter",
        "provider": "spotify",
        "description": "Get an audiobook chapter's details. Available in a limited set of markets.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "id": {
                    "type": "string",
                    "description": "Spotify chapter ID, from an audiobook's chapters",
                },
                "market": {
                    "type": "string",
                    "description": "ISO 3166-1 alpha-2 country code; defaults to the user's country",
                },
            },
            "required": ["id"],
        },
        "required_scopes": [],
    },
    # --- Playlist management ---
    {
        "capability_id": "spotify.get_playlist",
        "provider": "spotify",
        "description": "Get a playlist's details. Items are only returned for the user's own playlists.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "playlist_id": {
                    "type": "string",
                    "description": "Spotify playlist ID, from Get playlists or search",
                    "x-enum-from": "spotify.get_playlists",
                },
                "fields": {
                    "type": "string",
                    "description": "Spotify fields filter, e.g. name,owner.id,items.total",
                },
                "market": {
                    "type": "string",
                    "description": "ISO 3166-1 alpha-2 country code; defaults to the user's country",
                },
            },
            "required": ["playlist_id"],
        },
        "required_scopes": ["playlist-read-private"],
    },
    {
        "capability_id": "spotify.update_playlist",
        "provider": "spotify",
        "destructive": True,
        "description": "Change a playlist's name, description, or visibility",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "playlist_id": {
                    "type": "string",
                    "description": "Spotify playlist ID, from Get playlists or search",
                    "x-enum-from": "spotify.get_playlists",
                },
                "name": {"type": "string", "description": "New playlist name"},
                "description": {
                    "type": "string",
                    "description": "New playlist description",
                },
                "public": {
                    "type": "boolean",
                    "description": "Show the playlist on the user's profile",
                },
                "collaborative": {
                    "type": "boolean",
                    "description": "Let others edit the playlist; only works when public is false",
                },
            },
            "required": ["playlist_id"],
        },
        "required_scopes": ["playlist-modify-private"],
        "scope_options": [
            {
                "scope": "playlist-modify-public",
                "label": "Create and modify public playlists",
                "capabilities": [
                    "spotify.create_playlist",
                    "spotify.add_to_playlist",
                    "spotify.remove_from_playlist",
                    "spotify.update_playlist",
                    "spotify.reorder_playlist_items",
                    "spotify.replace_playlist_items",
                    "spotify.follow_playlist",
                    "spotify.unfollow_playlist",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "spotify.reorder_playlist_items",
        "provider": "spotify",
        "destructive": True,
        "description": "Move a run of items to a new position in a playlist",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "playlist_id": {
                    "type": "string",
                    "description": "Spotify playlist ID, from Get playlists or search",
                    "x-enum-from": "spotify.get_playlists",
                },
                "range_start": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Position of the first item to move, from Get playlist tracks",
                },
                "insert_before": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Position to move the items in front of",
                },
                "range_length": {
                    "type": "integer",
                    "minimum": 1,
                    "default": 1,
                    "description": "Number of items to move",
                },
                "snapshot_id": {
                    "type": "string",
                    "description": "Playlist version to edit, from an earlier playlist change",
                },
            },
            "required": ["playlist_id", "range_start", "insert_before"],
        },
        "required_scopes": ["playlist-modify-private"],
    },
    {
        "capability_id": "spotify.replace_playlist_items",
        "provider": "spotify",
        "destructive": True,
        "description": "Replace every item in a playlist. An empty list clears the playlist.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "playlist_id": {
                    "type": "string",
                    "description": "Spotify playlist ID, from Get playlists or search",
                    "x-enum-from": "spotify.get_playlists",
                },
                "uris": {
                    "type": "array",
                    "items": {"type": "string"},
                    "maxItems": 100,
                    "description": "Track or episode URIs for the new playlist contents",
                },
            },
            "required": ["playlist_id", "uris"],
        },
        "required_scopes": ["playlist-modify-private"],
    },
    {
        "capability_id": "spotify.get_playlist_cover",
        "provider": "spotify",
        "description": "Get the cover image URLs for a playlist",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "playlist_id": {
                    "type": "string",
                    "description": "Spotify playlist ID, from Get playlists or search",
                    "x-enum-from": "spotify.get_playlists",
                },
            },
            "required": ["playlist_id"],
        },
        "required_scopes": [],
    },
    # --- Library and follows ---
    {
        "capability_id": "spotify.save_to_library",
        "provider": "spotify",
        "destructive": True,
        "description": "Save tracks, albums, episodes, shows, or audiobooks to the user's library",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "uris": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "description": "Track, album, episode, show, or audiobook URIs, e.g. from search",
                },
            },
            "required": ["uris"],
        },
        "required_scopes": ["user-library-modify"],
    },
    {
        "capability_id": "spotify.remove_from_library",
        "provider": "spotify",
        "destructive": True,
        "description": "Remove tracks, albums, episodes, shows, or audiobooks from the user's library",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "uris": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "description": "Track, album, episode, show, or audiobook URIs, e.g. from search",
                },
            },
            "required": ["uris"],
        },
        "required_scopes": ["user-library-modify"],
    },
    {
        "capability_id": "spotify.check_saved_items",
        "provider": "spotify",
        "description": "Check whether items are saved in the user's library",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "uris": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "description": "Track, album, episode, show, or audiobook URIs, e.g. from search",
                },
            },
            "required": ["uris"],
        },
        "required_scopes": ["user-library-read"],
    },
    {
        "capability_id": "spotify.follow",
        "provider": "spotify",
        "destructive": True,
        "description": "Follow artists or Spotify users",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "uris": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "description": "Artist or user URIs, e.g. spotify:artist:... from search",
                },
            },
            "required": ["uris"],
        },
        "required_scopes": ["user-follow-modify"],
        "scope_options": [
            {
                "scope": "user-follow-modify",
                "label": "Follow and unfollow artists and users",
                "capabilities": [
                    "spotify.follow",
                    "spotify.unfollow",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "spotify.unfollow",
        "provider": "spotify",
        "destructive": True,
        "description": "Unfollow artists or Spotify users",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "uris": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "description": "Artist or user URIs, e.g. from Get followed artists",
                },
            },
            "required": ["uris"],
        },
        "required_scopes": ["user-follow-modify"],
    },
    {
        "capability_id": "spotify.check_following",
        "provider": "spotify",
        "description": "Check whether the user follows artists or Spotify users",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "uris": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "description": "Artist or user URIs, e.g. spotify:artist:... from search",
                },
            },
            "required": ["uris"],
        },
        "required_scopes": ["user-follow-read"],
        "scope_options": [
            {
                "scope": "user-follow-read",
                "label": "See followed artists and users",
                "capabilities": [
                    "spotify.check_following",
                    "spotify.get_followed_artists",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "spotify.follow_playlist",
        "provider": "spotify",
        "destructive": True,
        "description": "Follow playlists so they appear in the user's library",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "uris": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "description": "Playlist URIs, e.g. spotify:playlist:... from search",
                },
            },
            "required": ["uris"],
        },
        "required_scopes": ["playlist-modify-public"],
    },
    {
        "capability_id": "spotify.unfollow_playlist",
        "provider": "spotify",
        "destructive": True,
        "description": "Unfollow playlists; unfollowing your own playlist deletes it for you",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "uris": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "description": "Playlist URIs, e.g. from Get playlists",
                },
            },
            "required": ["uris"],
        },
        "required_scopes": ["playlist-modify-public"],
    },
    {
        "capability_id": "spotify.check_following_playlist",
        "provider": "spotify",
        "description": "Check whether the user follows playlists",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "uris": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "description": "Playlist URIs, e.g. spotify:playlist:... from search",
                },
            },
            "required": ["uris"],
        },
        "required_scopes": ["playlist-read-private"],
    },
    {
        "capability_id": "spotify.get_followed_artists",
        "provider": "spotify",
        "description": "List artists the user follows, paged by the last artist ID returned",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 50,
                    "default": 20,
                    "description": "Number of artists to return",
                },
                "after": {
                    "type": "string",
                    "description": "Artist ID to page after, from next_after of the last call",
                },
            },
        },
        "required_scopes": ["user-follow-read"],
    },
    {
        "capability_id": "spotify.get_saved_shows",
        "provider": "spotify",
        "description": "List podcast shows saved in the user's library",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 50,
                    "default": 20,
                    "description": "Number of items to return",
                },
                "offset": {
                    "type": "integer",
                    "minimum": 0,
                    "default": 0,
                    "description": "Index of the first item, for paging",
                },
            },
        },
        "required_scopes": ["user-library-read"],
    },
    {
        "capability_id": "spotify.get_saved_episodes",
        "provider": "spotify",
        "description": "List podcast episodes saved in the user's library",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 50,
                    "default": 20,
                    "description": "Number of items to return",
                },
                "offset": {
                    "type": "integer",
                    "minimum": 0,
                    "default": 0,
                    "description": "Index of the first item, for paging",
                },
                "market": {
                    "type": "string",
                    "description": "ISO 3166-1 alpha-2 country code; defaults to the user's country",
                },
            },
        },
        "required_scopes": ["user-library-read", "user-read-playback-position"],
        "scope_options": [
            {
                "scope": "user-read-playback-position",
                "label": "Read podcast and audiobook listening progress",
                "capabilities": ["spotify.get_saved_episodes"],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "spotify.get_saved_audiobooks",
        "provider": "spotify",
        "description": "List audiobooks saved in the user's library",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 50,
                    "default": 20,
                    "description": "Number of items to return",
                },
                "offset": {
                    "type": "integer",
                    "minimum": 0,
                    "default": 0,
                    "description": "Index of the first item, for paging",
                },
            },
        },
        "required_scopes": ["user-library-read"],
    },
    # --- Users ---
    {
        "capability_id": "spotify.get_me",
        "provider": "spotify",
        "description": "Get the signed-in user's profile. Email, plan, and country need extra scopes.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
        "scope_options": [
            {
                "scope": "user-read-email",
                "label": "Read your email address",
                "capabilities": ["spotify.get_me"],
                "default": False,
            },
            {
                "scope": "user-read-private",
                "label": "Read your plan and country",
                "capabilities": ["spotify.get_me"],
                "default": False,
            },
        ],
    },
]
