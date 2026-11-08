"""Trakt.tv connector capability declarations.

Scope strategy: Trakt's OAuth has no fine-grained scopes — every grant
covers the entire surface. We declare a single virtual scope
``trakt:full`` per the spec; capability gating is done at the allowlist
layer, not via OAuth scope.

Auth flow: OAuth 2.0 authorization-code with refresh. Token endpoint:
``https://api.trakt.tv/oauth/token``. Tokens expire in ~3 months; the
shared ``OAuth2Client`` handles refresh and persists the rotated
refresh-token via ``on_refresh``.

Every capability that creates, changes, deletes, or sends data is marked
``destructive``; reads (``get_*``, ``list_*``, ``search``) are not.
"""

_FULL = ["trakt:full"]

_LIST_ID_FROM_USER_LISTS = {
    "type": "string",
    "description": "Trakt list slug or numeric ID. Resolve from list_user_lists.",
    "x-enum-from": "trakt.list_user_lists",
    "x-enum-value-path": "$.lists[*].ids.slug",
    "x-enum-label-path": "$.lists[*].name",
}

# Common item shape used by add_to_watchlist / add_to_history / ratings /
# collection / list-item ops. Accepts any external ID inside the ``ids``
# object — the adapter passes the body through unchanged.
_ITEMS_PROP_MOVIES = {
    "type": "array",
    "description": "Movies to operate on. Each item carries an ``ids`` object keyed by trakt/imdb/tmdb/slug.",
    "items": {
        "type": "object",
        "properties": {
            "ids": {
                "type": "object",
                "properties": {
                    "trakt": {"type": "integer"},
                    "imdb": {"type": "string"},
                    "tmdb": {"type": "integer"},
                    "slug": {"type": "string"},
                },
            },
        },
    },
}
_ITEMS_PROP_SHOWS = {**_ITEMS_PROP_MOVIES, "description": "Shows to operate on."}
_ITEMS_PROP_SEASONS = {
    **_ITEMS_PROP_MOVIES,
    "description": "Seasons to operate on.",
}
_ITEMS_PROP_EPISODES = {
    **_ITEMS_PROP_MOVIES,
    "description": "Episodes to operate on.",
}


def _prop(kind: str, description: str, **extra) -> dict:
    return {"type": kind, "description": description, **extra}


def _limit(default: int, maximum: int) -> dict:
    return _prop(
        "integer",
        "Items per page.",
        minimum=1,
        maximum=maximum,
        default=default,
    )


def _target(options: tuple) -> dict:
    return _prop("string", "Kind of item to read.", enum=list(options))


def _cap(
    capability_id: str,
    description: str,
    properties: dict | None = None,
    required: list | None = None,
    destructive: bool = False,
) -> dict:
    schema: dict = {"type": "object", "properties": properties or {}}
    if required:
        schema["required"] = required
    cap = {
        "capability_id": capability_id,
        "provider": "trakt",
        "description": description,
        "parameter_schema": schema,
        "required_scopes": _FULL,
    }
    if destructive:
        cap["destructive"] = True
    return cap


_USER = _prop(
    "string", "User slug, or me for the signed-in user. Defaults to me.", default="me"
)
_LIST_ITEM_SORT_BY = _prop(
    "string",
    "Sort field. Needs type to be set.",
    enum=[
        "rank",
        "added",
        "title",
        "released",
        "runtime",
        "popularity",
        "percentage",
        "votes",
        "my_rating",
        "random",
        "watched",
        "collected",
    ],
)
_LIST_ITEM_SORT_HOW = _prop(
    "string", "Sort direction when sort_by is set.", enum=["asc", "desc"], default="asc"
)
_PAGE = _prop("integer", "Page number to fetch, starting at 1.", minimum=1, default=1)
_EXTENDED = _prop("string", "Extra detail to include, for example full or full,images.")
_MOVIE_ID = _prop(
    "string", "Movie Trakt ID, slug, or IMDB ID. Get it from trakt.search."
)
_SHOW_ID = _prop("string", "Show Trakt ID, slug, or IMDB ID. Get it from trakt.search.")
_PERSON_ID = _prop(
    "string", "Person Trakt ID, slug, or IMDB ID. Get it from trakt.search."
)
_MEDIA_ID = _prop(
    "string",
    "Movie or show Trakt ID, slug, or IMDB ID. For seasons and episodes use the show.",
)
_SEASON = _prop("integer", "Season number; 0 is specials.", minimum=0)
_EPISODE = _prop("integer", "Episode number within the season.", minimum=0)
_MEDIA_SEASON = {
    **_SEASON,
    "description": "Season number. Required when target is season or episode.",
}
_MEDIA_EPISODE = {
    **_EPISODE,
    "description": "Episode number. Required when target is episode.",
}
_COUNTRY = _prop(
    "string", "Two letter country code, for example us.", minLength=2, maxLength=2
)
_LANGUAGE = _prop(
    "string", "Two letter language code, for example en.", minLength=2, maxLength=2
)
_MEDIA_TYPE_MS = _prop(
    "string", "Movies or shows.", enum=["movies", "shows"], default="movies"
)


def _media_props(options: tuple = ("movie", "show", "season", "episode")) -> dict:
    props = {"target": _target(options), "id": _MEDIA_ID}
    if "season" in options:
        props["season"] = _MEDIA_SEASON
    if "episode" in options:
        props["episode"] = _MEDIA_EPISODE
    return props


_DISCOVERY_FILTER_PROPS = {
    "genres": _prop("string", "Comma separated genre slugs from trakt.list_genres."),
    "subgenres": _prop("string", "Comma separated subgenre slugs."),
    "years": _prop("string", "Year or range, for example 2020 or 2010-2019."),
    "ratings": _prop("string", "Trakt rating range 0-100, for example 75-100."),
    "runtimes": _prop("string", "Runtime range in minutes, for example 30-90."),
    "countries": _prop(
        "string", "Comma separated country codes from trakt.list_countries."
    ),
    "certifications": _prop(
        "string", "Comma separated certification slugs from trakt.list_certifications."
    ),
    "statuses": _prop(
        "string", "Comma separated show statuses, for example returning series."
    ),
    "start_date": _prop(
        "string", "Only items released on or after this date (YYYY-MM-DD)."
    ),
    "end_date": _prop(
        "string", "Only items released on or before this date (YYYY-MM-DD)."
    ),
    "watchnow": _prop(
        "string",
        "Limit to titles streaming on these services.",
        enum=[
            "favorites",
            "any",
            "any_all",
            "free",
            "free_all",
            "subscriptions",
            "subscriptions_all",
        ],
    ),
    "theme": _prop("string", "Seasonal theme, for example halloween or christmas."),
    "parental_nudity": _prop("string", "Parental guide range 0-3, for example 0-1."),
    "parental_violence": _prop("string", "Parental guide range 0-3, for example 0-1."),
    "parental_profanity": _prop("string", "Parental guide range 0-3, for example 0-1."),
    "parental_alcohol": _prop("string", "Parental guide range 0-3, for example 0-1."),
    "parental_frightening": _prop(
        "string", "Parental guide range 0-3, for example 0-1."
    ),
    "parental_include_unrated": _prop(
        "boolean", "Also include titles with no parental guide rating."
    ),
    "ignore_watched": _prop("boolean", "Skip titles the user has watched."),
    "ignore_collected": _prop("boolean", "Skip titles in the user's collection."),
    "ignore_watchlisted": _prop("boolean", "Skip titles on the user's watchlist."),
}


_PARENTAL_FILTER_PROPS = {
    k: v
    for k, v in _DISCOVERY_FILTER_PROPS.items()
    if k == "watchnow" or k.startswith("parental_")
}
_COLLECTION_FILTER_PROPS = {
    **_PARENTAL_FILTER_PROPS,
    **{k: v for k, v in _DISCOVERY_FILTER_PROPS.items() if k.startswith("ignore_")},
}
_MEDIA_FILTER_PROPS = {
    k: v
    for k, v in _DISCOVERY_FILTER_PROPS.items()
    if k != "theme" and not k.startswith("ignore_")
}
_HIDE_PROP = _prop(
    "string",
    "Hide items in a state, for example unwatched, collected, rated, or ended.",
    enum=[
        "unwatched",
        "collected",
        "uncollected",
        "rated",
        "unrated",
        "unreleased",
        "noreleasedate",
        "ended",
        "airing",
        "unwatchlisted",
        "listed",
        "notes",
        "nonotes",
    ],
)
_SMART_LIST_FILTER_PROPS = {
    **{
        k: v
        for k, v in _MEDIA_FILTER_PROPS.items()
        if k not in ("start_date", "end_date")
    },
    "ignore_watched": _DISCOVERY_FILTER_PROPS["ignore_watched"],
    "ignore_watchlisted": _DISCOVERY_FILTER_PROPS["ignore_watchlisted"],
    "released_within_days": _prop(
        "integer",
        "Only titles released in the last N days.",
        minimum=1,
        maximum=3650,
    ),
    "tmdb_ratings": _prop("string", "TMDB rating range 0-10, for example 7.5-10."),
    "metascores": _prop("string", "Metascore range 0-100, for example 70-100."),
    "votes": _prop("string", "Trakt vote count range, for example 1000-."),
    "imdb_votes": _prop("string", "IMDb vote count range, for example 5000-."),
    "studios": _prop(
        "string", "Comma separated studio slugs; prefix with - to exclude one."
    ),
    "people": _prop(
        "string", "Comma separated person slugs from trakt.search; - excludes one."
    ),
    "people_operator": _prop(
        "string",
        "Match every listed person (and) or any of them (or).",
        enum=["and", "or"],
    ),
    "people_role": _prop(
        "string",
        "Role the listed people must have.",
        enum=["any", "cast", "directing", "writing", "producing"],
    ),
    "watchnow_country": _prop(
        "string",
        "Two letter region for watchnow, for example us.",
        minLength=2,
        maxLength=2,
    ),
}
_CALENDAR_FILTER_PROPS = {
    **{
        k: v
        for k, v in _DISCOVERY_FILTER_PROPS.items()
        if k not in ("start_date", "end_date", "theme")
    },
    "group": _prop("string", "Group results by day.", enum=["day"]),
}

CAPABILITIES = [
    {
        "capability_id": "trakt.get_me",
        "provider": "trakt",
        "description": "Identity of the signed-in Trakt user (slug, name, vip status).",
        "parameter_schema": {"type": "object"},
        "required_scopes": _FULL,
    },
    {
        "capability_id": "trakt.get_watching",
        "provider": "trakt",
        "description": "What the user is watching right now (check-in or active scrobble). Returns null when nothing is playing.",
        "parameter_schema": {"type": "object"},
        "required_scopes": _FULL,
    },
    {
        "capability_id": "trakt.list_history",
        "provider": "trakt",
        "description": "Plays from the user's history. Filter by type, optional Trakt ID/IMDB/slug, and time window.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "type": {
                    "type": "string",
                    "enum": ["movies", "shows", "seasons", "episodes"],
                    "default": "movies",
                },
                "id": {
                    "type": "string",
                    "description": "Filter to one Trakt ID, IMDB, or slug. Turns off watchnow and parental filters.",
                },
                "start_at": {"type": "string", "format": "date-time"},
                "end_at": {"type": "string", "format": "date-time"},
                "user": _USER,
                "extended": _EXTENDED,
                **_PARENTAL_FILTER_PROPS,
                "page": {"type": "integer", "minimum": 1, "default": 1},
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "default": 100,
                },
            },
        },
        "required_scopes": _FULL,
    },
    {
        "capability_id": "trakt.list_watchlist",
        "provider": "trakt",
        "description": "The user's watchlist. Optionally filter by type and sort order.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "type": {
                    "type": "string",
                    "enum": ["movies", "shows", "seasons", "episodes"],
                },
                "sort": {
                    "type": "string",
                    "enum": ["rank", "added", "released", "title"],
                    "default": "rank",
                },
                "sort_how": _prop(
                    "string",
                    "Sort direction. Applies when both type and sort are set.",
                    enum=["asc", "desc"],
                ),
                "user": _USER,
                "extended": _EXTENDED,
                "hide": _HIDE_PROP,
                **_COLLECTION_FILTER_PROPS,
                "page": {"type": "integer", "minimum": 1, "default": 1},
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "default": 100,
                },
            },
        },
        "required_scopes": _FULL,
    },
    {
        "capability_id": "trakt.add_to_watchlist",
        "provider": "trakt",
        "description": "Add movies, shows, seasons, or episodes to the watchlist.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "movies": _ITEMS_PROP_MOVIES,
                "shows": _ITEMS_PROP_SHOWS,
                "seasons": _ITEMS_PROP_SEASONS,
                "episodes": _ITEMS_PROP_EPISODES,
            },
            "required": [],
        },
        "required_scopes": _FULL,
    },
    {
        "capability_id": "trakt.remove_from_watchlist",
        "provider": "trakt",
        "description": "Remove items from the watchlist.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "movies": _ITEMS_PROP_MOVIES,
                "shows": _ITEMS_PROP_SHOWS,
                "seasons": _ITEMS_PROP_SEASONS,
                "episodes": _ITEMS_PROP_EPISODES,
            },
            "required": [],
        },
        "required_scopes": _FULL,
    },
    {
        "capability_id": "trakt.add_to_history",
        "provider": "trakt",
        "description": "Mark items as watched (optionally backdated via watched_at on each item).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "movies": _ITEMS_PROP_MOVIES,
                "shows": _ITEMS_PROP_SHOWS,
                "seasons": _ITEMS_PROP_SEASONS,
                "episodes": _ITEMS_PROP_EPISODES,
            },
            "required": [],
        },
        "required_scopes": _FULL,
    },
    {
        "capability_id": "trakt.remove_from_history",
        "provider": "trakt",
        "description": "Remove plays from history. Pass items by ids or by history-row trakt id under ids.trakt.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "movies": _ITEMS_PROP_MOVIES,
                "shows": _ITEMS_PROP_SHOWS,
                "seasons": _ITEMS_PROP_SEASONS,
                "episodes": _ITEMS_PROP_EPISODES,
                "ids": {
                    "type": "object",
                    "description": "Remove specific history rows by their trakt history IDs.",
                    "properties": {
                        "trakt": {"type": "array", "items": {"type": "integer"}},
                    },
                },
            },
            "required": [],
        },
        "required_scopes": _FULL,
    },
    {
        "capability_id": "trakt.list_user_lists",
        "provider": "trakt",
        "description": "Custom lists a user owns, the signed-in user by default. Use as the resolver for list_id.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user": {
                    **_USER,
                    "description": "Read another user's public lists instead. Defaults to me.",
                },
                "sort_by": _prop(
                    "string", "Sort field, for example rank, added, or updated."
                ),
                "sort_how": _prop("string", "Sort direction.", enum=["asc", "desc"]),
            },
        },
        "required_scopes": _FULL,
    },
    {
        "capability_id": "trakt.get_list_items",
        "provider": "trakt",
        "description": "Items in a user-owned list.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "list_id": _LIST_ID_FROM_USER_LISTS,
                "type": {
                    "type": "string",
                    "enum": ["movie", "show", "season", "episode"],
                },
                "sort_by": _LIST_ITEM_SORT_BY,
                "sort_how": _LIST_ITEM_SORT_HOW,
                "extended": _EXTENDED,
                **_COLLECTION_FILTER_PROPS,
                "page": {"type": "integer", "minimum": 1, "default": 1},
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "default": 100,
                },
            },
            "required": ["list_id"],
        },
        "required_scopes": _FULL,
    },
    {
        "capability_id": "trakt.create_list",
        "provider": "trakt",
        "description": "Create a new custom list.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string"},
                "description": {"type": "string"},
                "privacy": {
                    "type": "string",
                    "enum": ["private", "link", "friends", "public"],
                    "default": "private",
                },
                "display_numbers": {"type": "boolean", "default": False},
                "allow_comments": {"type": "boolean", "default": True},
                "sort_by": {
                    "type": "string",
                    "enum": [
                        "rank",
                        "added",
                        "title",
                        "released",
                        "runtime",
                        "popularity",
                        "percentage",
                        "votes",
                        "my_rating",
                        "random",
                        "watched",
                        "collected",
                    ],
                    "default": "rank",
                },
                "sort_how": {
                    "type": "string",
                    "enum": ["asc", "desc"],
                    "default": "asc",
                },
            },
            "required": ["name"],
        },
        "required_scopes": _FULL,
    },
    {
        "capability_id": "trakt.update_list",
        "provider": "trakt",
        "description": "Update a custom list's metadata. All metadata fields are optional but at least one must be present.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "list_id": _LIST_ID_FROM_USER_LISTS,
                "name": {"type": "string"},
                "description": {"type": "string"},
                "privacy": {
                    "type": "string",
                    "enum": ["private", "link", "friends", "public"],
                },
                "display_numbers": {"type": "boolean"},
                "allow_comments": {"type": "boolean"},
                "sort_by": {
                    "type": "string",
                    "enum": [
                        "rank",
                        "added",
                        "title",
                        "released",
                        "runtime",
                        "popularity",
                        "percentage",
                        "votes",
                        "my_rating",
                        "random",
                        "watched",
                        "collected",
                    ],
                },
                "sort_how": {"type": "string", "enum": ["asc", "desc"]},
            },
            "required": ["list_id"],
        },
        "required_scopes": _FULL,
    },
    {
        "capability_id": "trakt.delete_list",
        "provider": "trakt",
        "description": "Delete a custom list. Irreversible.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "list_id": _LIST_ID_FROM_USER_LISTS,
            },
            "required": ["list_id"],
        },
        "required_scopes": _FULL,
    },
    {
        "capability_id": "trakt.add_to_list",
        "provider": "trakt",
        "description": "Add movies, shows, seasons, or episodes to a custom list.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "list_id": _LIST_ID_FROM_USER_LISTS,
                "movies": _ITEMS_PROP_MOVIES,
                "shows": _ITEMS_PROP_SHOWS,
                "seasons": _ITEMS_PROP_SEASONS,
                "episodes": _ITEMS_PROP_EPISODES,
            },
            "required": ["list_id"],
        },
        "required_scopes": _FULL,
    },
    {
        "capability_id": "trakt.remove_from_list",
        "provider": "trakt",
        "description": "Remove items from a custom list.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "list_id": _LIST_ID_FROM_USER_LISTS,
                "movies": _ITEMS_PROP_MOVIES,
                "shows": _ITEMS_PROP_SHOWS,
                "seasons": _ITEMS_PROP_SEASONS,
                "episodes": _ITEMS_PROP_EPISODES,
            },
            "required": ["list_id"],
        },
        "required_scopes": _FULL,
    },
    {
        "capability_id": "trakt.list_ratings",
        "provider": "trakt",
        "description": "The user's ratings on movies, shows, seasons, and/or episodes. Filter to one rating value (1-10) for a tighter slice.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "type": {
                    "type": "string",
                    "enum": ["movies", "shows", "seasons", "episodes", "all"],
                    "default": "all",
                },
                "rating": {"type": "integer", "minimum": 1, "maximum": 10},
                "user": _USER,
                "extended": _EXTENDED,
                "page": {"type": "integer", "minimum": 1, "default": 1},
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "default": 100,
                },
            },
        },
        "required_scopes": _FULL,
    },
    {
        "capability_id": "trakt.add_rating",
        "provider": "trakt",
        "description": "Rate one or more items 1-10. Each item carries its own rating value (and optional rated_at timestamp).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "movies": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "rating": {
                                "type": "integer",
                                "minimum": 1,
                                "maximum": 10,
                            },
                            "rated_at": {"type": "string", "format": "date-time"},
                            "ids": {"type": "object"},
                        },
                    },
                },
                "shows": {"type": "array", "items": {"type": "object"}},
                "seasons": {"type": "array", "items": {"type": "object"}},
                "episodes": {"type": "array", "items": {"type": "object"}},
            },
        },
        "required_scopes": _FULL,
    },
    {
        "capability_id": "trakt.remove_rating",
        "provider": "trakt",
        "description": "Remove ratings on the given items. The rating value in each item is ignored on remove.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "movies": _ITEMS_PROP_MOVIES,
                "shows": _ITEMS_PROP_SHOWS,
                "seasons": _ITEMS_PROP_SEASONS,
                "episodes": _ITEMS_PROP_EPISODES,
            },
            "required": [],
        },
        "required_scopes": _FULL,
    },
    {
        "capability_id": "trakt.checkin",
        "provider": "trakt",
        "description": 'Check in to a movie or episode (real-time "watching now"). Only one check-in can be active at a time.',
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "movie": {
                    "type": "object",
                    "description": "Movie item; provide either this or episode.",
                },
                "episode": {
                    "type": "object",
                    "description": "Episode item; provide either this or movie.",
                },
                "sharing": {
                    "type": "object",
                    "properties": {
                        "twitter": {"type": "boolean"},
                        "mastodon": {"type": "boolean"},
                        "tumblr": {"type": "boolean"},
                    },
                },
                "message": {"type": "string"},
                "app_version": {"type": "string"},
            },
            "required": [],
        },
        "required_scopes": _FULL,
    },
    {
        "capability_id": "trakt.delete_checkin",
        "provider": "trakt",
        "description": "Cancel the currently active check-in.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {},
            "required": [],
        },
        "required_scopes": _FULL,
    },
    {
        "capability_id": "trakt.scrobble",
        "provider": "trakt",
        "description": "Scrobble play progress. Stop with progress >= 80 marks watched. Duplicate scrobbles within 5 minutes are rejected.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": ["start", "pause", "stop"],
                },
                "movie": {"type": "object"},
                "episode": {"type": "object"},
                "progress": {"type": "number", "minimum": 0, "maximum": 100},
                "app_version": {"type": "string"},
            },
            "required": ["action", "progress"],
        },
        "required_scopes": _FULL,
    },
    {
        "capability_id": "trakt.search",
        "provider": "trakt",
        "description": "Search Trakt for movies, shows, episodes, people, or lists by query, or by external ID (set id_type).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "type": {
                    "type": "string",
                    "enum": ["movie", "show", "episode", "person", "list"],
                },
                "query": {
                    "type": "string",
                    "description": "Search text, or external ID when id_type is set.",
                },
                "id_type": {
                    "type": "string",
                    "enum": ["trakt", "imdb", "tmdb", "tvdb"],
                    "description": "When set, query is treated as an external ID for lookup.",
                },
                "fields": {
                    "type": "string",
                    "description": "Comma-separated fields to match (e.g. title,aliases).",
                },
                "exact": {
                    "type": "boolean",
                    "description": "Match the exact title only. Works for movie and show text searches.",
                },
                "extended": _EXTENDED,
                "page": {"type": "integer", "minimum": 1, "default": 1},
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 20,
                },
            },
            "required": ["type", "query"],
        },
        "required_scopes": _FULL,
    },
    {
        "capability_id": "trakt.list_recommendations",
        "provider": "trakt",
        "description": "Trakt's personalized recommendations for the user.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "type": {"type": "string", "enum": ["movies", "shows"]},
                "ignore_collected": {"type": "boolean", "default": True},
                "watch_window": _prop(
                    "integer",
                    "Base picks on what the user watched in the last N days.",
                    minimum=1,
                ),
                **_PARENTAL_FILTER_PROPS,
                "ignore_watched": _DISCOVERY_FILTER_PROPS["ignore_watched"],
                "ignore_watchlisted": _DISCOVERY_FILTER_PROPS["ignore_watchlisted"],
                "extended": _EXTENDED,
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 10,
                },
            },
            "required": ["type"],
        },
        "required_scopes": _FULL,
    },
    {
        "capability_id": "trakt.list_calendar",
        "provider": "trakt",
        "description": "Upcoming episodes / movies on the user's personal calendar (driven by watchlist + shows in progress).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "kind": {
                    "type": "string",
                    "enum": [
                        "shows",
                        "new-shows",
                        "season-premieres",
                        "finales",
                        "movies",
                        "streaming",
                        "dvd",
                        "media",
                    ],
                    "default": "shows",
                },
                "target": _prop(
                    "string",
                    "The user's own calendar (my) or the global calendar (all).",
                    enum=["my", "all"],
                    default="my",
                ),
                **_CALENDAR_FILTER_PROPS,
                "extended": _EXTENDED,
                "start_date": {
                    "type": "string",
                    "format": "date",
                    "description": "YYYY-MM-DD; omit for server default (today).",
                },
                "days": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 33,
                    "default": 7,
                },
            },
        },
        "required_scopes": _FULL,
    },
    {
        "capability_id": "trakt.list_progress",
        "provider": "trakt",
        "description": "Watch progress per show (last watched, next episode to watch).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "sort": {
                    "type": "string",
                    "enum": ["last_watched", "watched", "title"],
                    "default": "last_watched",
                },
            },
        },
        "required_scopes": _FULL,
    },
    {
        "capability_id": "trakt.add_to_collection",
        "provider": "trakt",
        "description": "Add items to the user's collection (owned media).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "movies": _ITEMS_PROP_MOVIES,
                "shows": _ITEMS_PROP_SHOWS,
                "seasons": _ITEMS_PROP_SEASONS,
                "episodes": _ITEMS_PROP_EPISODES,
            },
        },
        "required_scopes": _FULL,
    },
    {
        "capability_id": "trakt.remove_from_collection",
        "provider": "trakt",
        "description": "Remove items from the user's collection.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "movies": _ITEMS_PROP_MOVIES,
                "shows": _ITEMS_PROP_SHOWS,
                "seasons": _ITEMS_PROP_SEASONS,
                "episodes": _ITEMS_PROP_EPISODES,
            },
            "required": [],
        },
        "required_scopes": _FULL,
    },
]

_COMMENT_SORT = _prop(
    "string",
    "Comment order.",
    enum=["newest", "oldest", "likes", "replies", "highest", "lowest", "plays"],
    default="newest",
)

CAPABILITIES.extend(
    [
        _cap(
            "trakt.get_movie",
            "One movie's details (title, year, ids, and more with extended).",
            {"movie_id": _MOVIE_ID, "extended": _EXTENDED},
            ["movie_id"],
        ),
        _cap(
            "trakt.get_show",
            "One show's details (title, year, ids, status, and more with extended).",
            {"show_id": _SHOW_ID, "extended": _EXTENDED},
            ["show_id"],
        ),
        _cap(
            "trakt.list_seasons",
            "All seasons of a show.",
            {"show_id": _SHOW_ID, "extended": _EXTENDED},
            ["show_id"],
        ),
        _cap(
            "trakt.get_season",
            "One season of a show, including its episode count.",
            {"show_id": _SHOW_ID, "season": _SEASON, "extended": _EXTENDED},
            ["show_id", "season"],
        ),
        _cap(
            "trakt.list_season_episodes",
            "All episodes in one season of a show.",
            {"show_id": _SHOW_ID, "season": _SEASON, "extended": _EXTENDED},
            ["show_id", "season"],
        ),
        _cap(
            "trakt.get_episode",
            "One episode of a show.",
            {
                "show_id": _SHOW_ID,
                "season": _SEASON,
                "episode": _EPISODE,
                "extended": _EXTENDED,
            },
            ["show_id", "season", "episode"],
        ),
        _cap(
            "trakt.get_person",
            "One person's details (name, ids, biography with extended).",
            {"person_id": _PERSON_ID, "extended": _EXTENDED},
            ["person_id"],
        ),
        _cap(
            "trakt.list_person_credits",
            "Movie or show credits for a person, split into cast and crew.",
            {
                "person_id": _PERSON_ID,
                "media_type": _MEDIA_TYPE_MS,
                "extended": _EXTENDED,
            },
            ["person_id"],
        ),
        _cap(
            "trakt.get_media_ratings",
            "Trakt rating, vote count, and rating distribution for a movie, show, season, or episode.",
            {
                **_media_props(),
                "include_external": _prop(
                    "boolean", "Also return ratings from external sources such as IMDB."
                ),
            },
            ["target", "id"],
        ),
        _cap(
            "trakt.get_media_stats",
            "Watcher, play, collector, comment, list, and vote counts for an item.",
            _media_props(),
            ["target", "id"],
        ),
        _cap(
            "trakt.list_media_watchers",
            "Users watching a movie, show, season, or episode right now.",
            {**_media_props(), "extended": _EXTENDED},
            ["target", "id"],
        ),
        _cap(
            "trakt.list_media_people",
            "Cast and crew of a movie, show, season, or episode.",
            {**_media_props(), "extended": _EXTENDED},
            ["target", "id"],
        ),
        _cap(
            "trakt.list_media_comments",
            "Comments on a movie, show, season, or episode.",
            {
                **_media_props(),
                "sort": _COMMENT_SORT,
                "language": _LANGUAGE,
                "extended": _EXTENDED,
                "page": _PAGE,
                "limit": _limit(10, 100),
            },
            ["target", "id"],
        ),
        _cap(
            "trakt.list_media_lists",
            "Public lists that contain a movie, show, season, or episode.",
            {
                **_media_props(),
                "type": _prop(
                    "string",
                    "Which lists to include.",
                    enum=["all", "personal", "official", "watchlist", "favorites"],
                    default="personal",
                ),
                "sort": _prop(
                    "string",
                    "List order.",
                    enum=["popular", "likes", "comments", "items", "added", "updated"],
                    default="popular",
                ),
                "extended": _EXTENDED,
                "page": _PAGE,
                "limit": _limit(10, 100),
            },
            ["target", "id"],
        ),
        _cap(
            "trakt.list_media_translations",
            "Translated titles and overviews for a movie, show, season, or episode.",
            {**_media_props(), "language": _LANGUAGE},
            ["target", "id"],
        ),
        _cap(
            "trakt.list_media_videos",
            "Trailers and other videos for a movie, show, season, or episode.",
            _media_props(),
            ["target", "id"],
        ),
        _cap(
            "trakt.list_media_aliases",
            "Alternate and localized titles for a movie or show.",
            _media_props(("movie", "show")),
            ["target", "id"],
        ),
        _cap(
            "trakt.list_media_studios",
            "Studios behind a movie or show.",
            _media_props(("movie", "show")),
            ["target", "id"],
        ),
        _cap(
            "trakt.get_media_sentiments",
            "Sentiment summary of comments and reactions for a movie or show.",
            _media_props(("movie", "show")),
            ["target", "id"],
        ),
        _cap(
            "trakt.list_related",
            "Movies or shows related to a given movie or show.",
            {
                **_media_props(("movie", "show")),
                "extended": _EXTENDED,
                "page": _PAGE,
                "limit": _limit(10, 100),
            },
            ["target", "id"],
        ),
        _cap(
            "trakt.list_movie_releases",
            "Release dates and certifications for a movie, optionally for one country.",
            {"movie_id": _MOVIE_ID, "country": _COUNTRY},
            ["movie_id"],
        ),
        _cap(
            "trakt.list_show_certifications",
            "Content certifications for a show, by country.",
            {"show_id": _SHOW_ID},
            ["show_id"],
        ),
        _cap(
            "trakt.get_next_episode",
            "Next scheduled episode of a show. Returns null when none is scheduled.",
            {"show_id": _SHOW_ID, "extended": _EXTENDED},
            ["show_id"],
        ),
        _cap(
            "trakt.get_last_episode",
            "Most recently aired episode of a show. Returns null when none has aired.",
            {"show_id": _SHOW_ID, "extended": _EXTENDED},
            ["show_id"],
        ),
        _cap(
            "trakt.list_chart",
            "Trending, popular, anticipated, hot, most watched, played, collected, favorited or streaming titles.",
            {
                "chart": _prop(
                    "string",
                    "Which chart to read.",
                    enum=[
                        "trending",
                        "popular",
                        "anticipated",
                        "hot",
                        "watched",
                        "played",
                        "collected",
                        "favorited",
                        "streaming",
                    ],
                ),
                "media_type": _prop(
                    "string",
                    "Movies, shows, or media (both). Media works for trending, popular, anticipated.",
                    enum=["movies", "shows", "media"],
                    default="movies",
                ),
                "period": _prop(
                    "string",
                    "Time window for watched, played, collected, favorited and streaming.",
                    enum=["daily", "weekly", "monthly", "yearly", "all"],
                    default="weekly",
                ),
                **_DISCOVERY_FILTER_PROPS,
                "extended": _EXTENDED,
                "page": _PAGE,
                "limit": _limit(10, 100),
            },
            ["chart"],
        ),
        _cap(
            "trakt.list_box_office",
            "Top 10 grossing movies at the US box office last weekend.",
            {"extended": _EXTENDED},
        ),
        _cap(
            "trakt.list_updates",
            "Movies, shows, or people updated since a date. Use for incremental sync.",
            {
                "media_type": _prop(
                    "string", "What to check.", enum=["movies", "shows", "people"]
                ),
                "start_date": _prop(
                    "string",
                    "UTC date or datetime to check from, for example 2026-01-31.",
                ),
                "ids_only": _prop(
                    "boolean", "Return only Trakt IDs instead of full items."
                ),
                "extended": _EXTENDED,
                "page": _PAGE,
                "limit": _limit(100, 1000),
            },
            ["media_type", "start_date"],
        ),
        _cap(
            "trakt.list_genres",
            "All genres with names and slugs. Slugs feed the genres filter.",
            {"media_type": _MEDIA_TYPE_MS},
        ),
        _cap(
            "trakt.list_countries",
            "All countries with names and codes.",
            {"media_type": _MEDIA_TYPE_MS},
        ),
        _cap(
            "trakt.list_languages",
            "All languages with names and codes.",
            {"media_type": _MEDIA_TYPE_MS},
        ),
        _cap(
            "trakt.list_certifications",
            "All content certifications by country, with names and slugs.",
            {"media_type": _MEDIA_TYPE_MS},
        ),
        _cap("trakt.list_networks", "All TV networks."),
        _cap(
            "trakt.list_trending_searches",
            "Titles or people other users are searching for right now.",
            {
                "type": _prop(
                    "string",
                    "What to return.",
                    enum=["movies", "shows", "people"],
                    default="movies",
                ),
                "extended": _EXTENDED,
                "page": _PAGE,
                "limit": _limit(10, 100),
            },
        ),
        _cap(
            "trakt.add_recent_search",
            "Save a search result to the user's recent searches.",
            {
                "query": _prop("string", "Text the user searched for."),
                "id": _prop(
                    "integer",
                    "Trakt ID of the chosen result, from trakt.search.",
                    minimum=1,
                ),
                "type": _prop(
                    "string",
                    "Kind of the chosen result.",
                    enum=["movies", "shows", "people", "lists"],
                ),
            },
            ["query", "id", "type"],
            destructive=True,
        ),
    ]
)

_ITEM_RANK = _prop(
    "array",
    "Every list item ID in the new order. Item IDs come from the list read.",
    items={"type": "integer"},
)
_NOTES = _prop("string", "Private note on the item, up to 500 characters.")
_HIDDEN_SECTION = _prop(
    "string",
    "Where the items are hidden.",
    enum=[
        "calendar",
        "progress_watched",
        "progress_collected",
        "recommendations",
        "comments",
        "dropped",
    ],
)
_HIDDEN_ITEMS = {
    "movies": _ITEMS_PROP_MOVIES,
    "shows": _ITEMS_PROP_SHOWS,
    "seasons": _ITEMS_PROP_SEASONS,
    "episodes": _ITEMS_PROP_EPISODES,
    "users": {
        **_ITEMS_PROP_MOVIES,
        "description": "Users to hide; comments section only. Each item carries ids.slug.",
    },
}
_SORT_HOW = _prop("string", "Sort direction.", enum=["asc", "desc"])
_FAVORITE_ITEMS = {
    "movies": _ITEMS_PROP_MOVIES,
    "shows": _ITEMS_PROP_SHOWS,
}

CAPABILITIES.extend(
    [
        _cap(
            "trakt.get_last_activities",
            "Timestamps of the user's last change per area. Poll this before a full resync.",
        ),
        _cap(
            "trakt.list_playback",
            "Paused playback progress for movies and episodes, used to resume watching.",
            {
                "type": _prop(
                    "string",
                    "Limit to movies or episodes. Omit for both.",
                    enum=["movies", "episodes"],
                ),
                "start_at": _prop("string", "Only items paused on or after this date."),
                "end_at": _prop("string", "Only items paused on or before this date."),
                "extended": _EXTENDED,
                "page": _PAGE,
                "limit": _limit(100, 1000),
            },
        ),
        _cap(
            "trakt.remove_playback",
            "Delete one paused playback entry.",
            {
                "playback_id": _prop(
                    "integer",
                    "Playback entry ID from trakt.list_playback.",
                    minimum=1,
                    **{
                        "x-enum-from": "trakt.list_playback",
                        "x-enum-value-path": "$.items[*].id",
                    },
                ),
            },
            ["playback_id"],
            destructive=True,
        ),
        _cap(
            "trakt.list_watched",
            "Everything a user has watched, with play counts and last watched time.",
            {
                "type": _prop(
                    "string",
                    "Kind of item.",
                    enum=["movies", "shows"],
                    default="movies",
                ),
                "user": _USER,
                "hidden": _prop(
                    "boolean", "Include hidden seasons. Not used with min."
                ),
                "specials": _prop("boolean", "Include specials as season 0."),
                "count_specials": _prop(
                    "boolean", "Count specials in totals. Not used with min."
                ),
                "season_numbers": _prop(
                    "boolean", "With min on shows, include watched season numbers."
                ),
                "extended": _prop(
                    "string",
                    "Extra detail, for example full, or min for a compact paged list.",
                ),
                "page": {**_PAGE, "description": "Page number when extended is min."},
                "limit": {
                    **_limit(100, 1000),
                    "description": "Items per page with min.",
                },
            },
        ),
        _cap(
            "trakt.list_collection",
            "Items in a user's collection with collected time and media info. Discovery filters apply to other users only.",
            {
                "type": _prop(
                    "string",
                    "Kind of item. Episodes and media work only for the signed-in user.",
                    enum=["movies", "shows", "episodes", "media"],
                    default="movies",
                ),
                "user": _USER,
                "minimal": _prop(
                    "boolean", "Return a compact list. Signed-in user only."
                ),
                "available_on": _prop(
                    "string",
                    "Only items streaming on this service slug. Signed-in user only.",
                ),
                **_MEDIA_FILTER_PROPS,
                "extended": _EXTENDED,
                "page": _PAGE,
                "limit": _limit(100, 1000),
            },
        ),
        _cap(
            "trakt.list_up_next",
            "Shows the user is watching with the next episode to watch. Discovery filters need intent.",
            {
                "intent": _prop(
                    "string",
                    "Filter by intent: just started, continuing, completed, or all.",
                    enum=["all", "continue", "start", "completed"],
                ),
                "sort_by": _prop(
                    "string", "Field to sort by, for example watched or title."
                ),
                "sort_how": _SORT_HOW,
                "include_stats": _prop(
                    "boolean",
                    "Include progress stats per show. Not allowed with intent.",
                ),
                "lifetime_stats": _prop(
                    "boolean",
                    "Count every rewatch in the stats. Not allowed with intent.",
                ),
                **_MEDIA_FILTER_PROPS,
                "extended": {
                    **_EXTENDED,
                    "description": "Extra detail, for example full. Not used with intent.",
                },
                "page": _PAGE,
                "limit": _limit(10, 100),
            },
        ),
        _cap(
            "trakt.list_watched_progress",
            "Watched progress across every show the user has started.",
            {
                "sort_by": _prop(
                    "string", "Field to sort by, for example watched or title."
                ),
                "sort_how": _SORT_HOW,
                "hide_completed": _prop("boolean", "Skip shows the user has finished."),
                "hide_not_completed": _prop("boolean", "Skip shows still in progress."),
                "only_rewatching": _prop(
                    "boolean", "Only shows the user is rewatching."
                ),
                "lifetime_stats": _prop(
                    "boolean",
                    "Count every rewatch in the stats, not only the current one.",
                ),
                "extended": _EXTENDED,
                "page": _PAGE,
                "limit": _limit(10, 100),
            },
        ),
        _cap(
            "trakt.get_show_progress",
            "Watched or collected progress for one show, per season and episode.",
            {
                "show_id": _SHOW_ID,
                "kind": _prop(
                    "string",
                    "Watched or collection progress.",
                    enum=["watched", "collection"],
                    default="watched",
                ),
                "hidden": _prop("boolean", "Include hidden seasons."),
                "specials": _prop("boolean", "Include specials as season 0."),
                "count_specials": _prop("boolean", "Count specials in totals."),
                "include_stats": _prop(
                    "boolean", "Include stats. Watched progress only."
                ),
                "last_activity": _prop(
                    "string",
                    "Base next and last episode on aired or collected. Collection only.",
                    enum=["aired", "collected"],
                ),
            },
            ["show_id"],
        ),
        _cap(
            "trakt.reset_show_progress",
            "Start rewatching a show so progress ignores earlier plays. VIP only.",
            {
                "show_id": _SHOW_ID,
                "reset_at": _prop(
                    "string", "UTC datetime the rewatch starts from. Defaults to now."
                ),
            },
            ["show_id"],
            destructive=True,
        ),
        _cap(
            "trakt.undo_show_progress_reset",
            "Undo a show progress reset and restore normal progress. VIP only.",
            {"show_id": _SHOW_ID},
            ["show_id"],
            destructive=True,
        ),
        _cap(
            "trakt.list_favorites",
            "A user's favorite movies and shows.",
            {
                "type": _prop(
                    "string",
                    "Movies, shows, or media (both).",
                    enum=["movies", "shows", "media"],
                    default="media",
                ),
                "sort_by": _prop(
                    "string",
                    "Sort field.",
                    enum=["rank", "added", "released", "title"],
                    default="rank",
                ),
                "sort_how": _SORT_HOW,
                "user": _USER,
                "extended": _EXTENDED,
                "page": _PAGE,
                "limit": _limit(100, 1000),
            },
        ),
        _cap(
            "trakt.add_to_favorites",
            "Add movies or shows to favorites. Each item may carry notes.",
            _FAVORITE_ITEMS,
            destructive=True,
        ),
        _cap(
            "trakt.remove_from_favorites",
            "Remove movies or shows from favorites.",
            _FAVORITE_ITEMS,
            destructive=True,
        ),
        _cap(
            "trakt.reorder_favorites",
            "Set the order of all favorites.",
            {"rank": _ITEM_RANK},
            ["rank"],
            destructive=True,
        ),
        _cap(
            "trakt.update_favorite_item",
            "Change the notes or rank of one favorite.",
            {
                "list_item_id": _prop(
                    "integer",
                    "Favorite item ID from trakt.list_favorites.",
                    **{
                        "x-enum-from": "trakt.list_favorites",
                        "x-enum-value-path": "$.items[*].id",
                    },
                ),
                "notes": _NOTES,
                "rank": _prop("integer", "New position, starting at 1.", minimum=1),
            },
            ["list_item_id"],
            destructive=True,
        ),
        _cap(
            "trakt.reorder_watchlist",
            "Set the order of all watchlist items.",
            {"rank": _ITEM_RANK},
            ["rank"],
            destructive=True,
        ),
        _cap(
            "trakt.update_watchlist_item",
            "Change the notes or rank of one watchlist item.",
            {
                "list_item_id": _prop(
                    "integer",
                    "Watchlist item ID from trakt.list_watchlist.",
                    **{
                        "x-enum-from": "trakt.list_watchlist",
                        "x-enum-value-path": "$.items[*].id",
                    },
                ),
                "notes": _NOTES,
                "rank": _prop("integer", "New position, starting at 1.", minimum=1),
            },
            ["list_item_id"],
            destructive=True,
        ),
        _cap(
            "trakt.update_watchlist_items",
            "Update notes on several watchlist items at once. Each item carries ids and notes.",
            {
                "movies": _ITEMS_PROP_MOVIES,
                "shows": _ITEMS_PROP_SHOWS,
                "seasons": _ITEMS_PROP_SEASONS,
                "episodes": _ITEMS_PROP_EPISODES,
            },
            destructive=True,
        ),
        _cap(
            "trakt.hide_recommendation",
            "Hide a movie or show from the user's recommendations.",
            {
                "type": _prop(
                    "string", "Movie or show recommendation.", enum=["movies", "shows"]
                ),
                "id": _MEDIA_ID,
            },
            ["type", "id"],
            destructive=True,
        ),
        _cap(
            "trakt.list_hidden_items",
            "Items the user hid from calendar, progress, recommendations, comments, or dropped.",
            {
                "section": _HIDDEN_SECTION,
                "type": _prop(
                    "string",
                    "Limit to one kind, for example movie, show, or season.",
                ),
                "extended": _EXTENDED,
                "page": _PAGE,
                "limit": _limit(100, 1000),
            },
            ["section"],
        ),
        _cap(
            "trakt.hide_items",
            "Remove items from calendar, progress, or recommendations. Section dropped drops a show.",
            {"section": _HIDDEN_SECTION, **_HIDDEN_ITEMS},
            ["section"],
            destructive=True,
        ),
        _cap(
            "trakt.unhide_items",
            "Show hidden items again in the section they were hidden from.",
            {"section": _HIDDEN_SECTION, **_HIDDEN_ITEMS},
            ["section"],
            destructive=True,
        ),
    ]
)

_OTHER_USER = _prop(
    "string", "Slug of the other user, from trakt.get_user or a followers list."
)
_FOLLOW_REQUEST_ID = _prop(
    "integer",
    "Follow request ID from trakt.list_follow_requests.",
    minimum=1,
    **{
        "x-enum-from": "trakt.list_follow_requests",
        "x-enum-value-path": "$.items[*].id",
        "x-enum-label-path": "$.items[*].user.username",
    },
)

CAPABILITIES.extend(
    [
        _cap(
            "trakt.get_user",
            "A user's public profile. Private profiles need an approved follow.",
            {"user": _USER, "extended": _EXTENDED},
        ),
        _cap(
            "trakt.get_user_stats",
            "Totals of a user's plays, minutes, ratings, and more.",
            {"user": _USER},
        ),
        _cap(
            "trakt.get_user_watching",
            "What a user is watching now. Returns null when nothing is playing.",
            {"user": _USER, "extended": _EXTENDED},
        ),
        _cap(
            "trakt.list_followers",
            "Users who follow a user.",
            {"user": _USER, "extended": _EXTENDED},
        ),
        _cap(
            "trakt.list_following",
            "Users a user follows.",
            {"user": _USER, "extended": _EXTENDED},
        ),
        _cap(
            "trakt.list_friends",
            "Users who follow a user and are followed back.",
            {"user": _USER, "extended": _EXTENDED},
        ),
        _cap(
            "trakt.follow_user",
            "Follow a user. Private users get a follow request instead.",
            {"user": _OTHER_USER},
            ["user"],
            destructive=True,
        ),
        _cap(
            "trakt.unfollow_user",
            "Stop following a user.",
            {"user": _OTHER_USER},
            ["user"],
            destructive=True,
        ),
        _cap(
            "trakt.block_user",
            "Stop a user from following you; removes them from your followers.",
            {"user": _OTHER_USER},
            ["user"],
            destructive=True,
        ),
        _cap(
            "trakt.unblock_user",
            "Let a blocked user follow you and send follow requests again.",
            {"user": _OTHER_USER},
            ["user"],
            destructive=True,
        ),
        _cap(
            "trakt.list_blocked_users",
            "Users the signed-in user has blocked.",
            {"extended": _EXTENDED},
        ),
        _cap(
            "trakt.list_follow_requests",
            "Pending follow requests sent to the user, or sent by the user.",
            {
                "direction": _prop(
                    "string",
                    "Incoming requests to approve, or outgoing requests the user sent.",
                    enum=["incoming", "outgoing"],
                    default="incoming",
                ),
                "extended": _EXTENDED,
            },
        ),
        _cap(
            "trakt.approve_follow_request",
            "Approve an incoming follow request.",
            {"request_id": _FOLLOW_REQUEST_ID},
            ["request_id"],
            destructive=True,
        ),
        _cap(
            "trakt.deny_follow_request",
            "Deny an incoming follow request.",
            {"request_id": _FOLLOW_REQUEST_ID},
            ["request_id"],
            destructive=True,
        ),
        _cap(
            "trakt.list_user_likes",
            "Comments or lists a user has liked.",
            {
                "user": _USER,
                "type": _prop(
                    "string",
                    "Liked comments or liked lists.",
                    enum=["comments", "lists"],
                    default="comments",
                ),
                "extended": _EXTENDED,
                "page": _PAGE,
                "limit": _limit(10, 100),
            },
        ),
        _cap(
            "trakt.list_user_comments",
            "Comments a user has posted.",
            {
                "user": _USER,
                "comment_type": _prop(
                    "string",
                    "Reviews, shouts, or all.",
                    enum=["all", "reviews", "shouts"],
                    default="all",
                ),
                "type": _prop(
                    "string",
                    "What the comments are on.",
                    enum=["all", "movies", "shows", "seasons", "episodes", "lists"],
                    default="all",
                ),
                "include_replies": _prop(
                    "string",
                    "Include replies, exclude them, or return only replies.",
                    enum=["true", "false", "only"],
                ),
                "extended": _EXTENDED,
                "page": _PAGE,
                "limit": _limit(10, 100),
            },
        ),
        _cap(
            "trakt.get_month_in_review",
            "A user's month in review: plays, top titles, and stats for one month.",
            {
                "user": _USER,
                "year": _prop(
                    "integer", "Four digit year, for example 2026.", minimum=2000
                ),
                "month": _prop(
                    "integer", "Month number, 1 to 12.", minimum=1, maximum=12
                ),
                "extended": _EXTENDED,
            },
            ["year", "month"],
        ),
        _cap(
            "trakt.get_year_in_review",
            "A user's year in review, or their viewing persona for the year (VIP).",
            {
                "user": _USER,
                "year": _prop(
                    "integer", "Four digit year, for example 2026.", minimum=2000
                ),
                "persona": _prop(
                    "boolean",
                    "Return the VIP year persona instead. Needs year 2026 or later.",
                ),
                "extended": _EXTENDED,
            },
            ["year"],
        ),
        _cap(
            "trakt.get_settings",
            "The signed-in user's profile, account, browsing, and sharing settings.",
        ),
        _cap(
            "trakt.update_settings",
            "Update profile fields and browsing preferences for the signed-in user.",
            {
                "user": _prop(
                    "object",
                    "Profile fields to change: name, about, location, private, dob.",
                    properties={
                        "name": {"type": "string"},
                        "about": {"type": "string"},
                        "location": {"type": "string"},
                        "private": {"type": "boolean"},
                        "dob": {"type": "string", "format": "date"},
                    },
                ),
                "browsing": _prop(
                    "object",
                    "Browsing preferences such as spoilers, genres, watchnow, and locale.",
                    properties={
                        "genres": {
                            "type": "object",
                            "properties": {
                                "favorites": {
                                    "type": "array",
                                    "items": {"type": "string"},
                                },
                                "disliked": {
                                    "type": "array",
                                    "items": {"type": "string"},
                                },
                            },
                        },
                        "spoilers": {
                            "type": "object",
                            "properties": {
                                k: {"type": "string", "enum": ["show", "hide"]}
                                for k in ("episodes", "shows", "movies")
                            },
                        },
                        "watchnow": {
                            "type": "object",
                            "properties": {
                                "country": {"type": "string"},
                                "favorites": {
                                    "type": "array",
                                    "items": {"type": "string"},
                                },
                                "only_favorites": {"type": "boolean"},
                            },
                        },
                        "dark_knight": {
                            "type": "string",
                            "enum": ["true", "false", "auto"],
                        },
                        "watch_only_once": {"type": "boolean"},
                        "show_rating_prompt": {"type": "boolean"},
                        "locale": {"type": "string"},
                    },
                ),
            },
            destructive=True,
        ),
        _cap(
            "trakt.list_saved_filters",
            "The user's saved discovery filters for one section. VIP only.",
            {
                "section": _prop(
                    "string",
                    "Section the filters belong to.",
                    enum=["movies", "shows", "calendars", "search"],
                ),
                "page": _PAGE,
                "limit": _limit(100, 1000),
            },
            ["section"],
        ),
    ]
)

_COMMENT_ID = _prop(
    "integer",
    "Comment ID from a comments read such as trakt.list_media_comments.",
    minimum=1,
)
_COMMENT_TEXT = _prop(
    "string",
    "Comment text, optional when gif is set. Reviews are 200+ words; shorter are shouts.",
)
_SPOILER = _prop("boolean", "Mark the comment as a spoiler.", default=False)
_GIF = _prop(
    "object",
    "Klipy GIF to attach, or null to remove it.",
    properties={"url": {"type": "string"}, "slug": {"type": "string"}},
)
_REACTION = _prop(
    "string",
    "Reaction type.",
    enum=["like", "dislike", "love", "laugh", "shocked", "bravo", "spoiler"],
)
_COMMENT_FEED_FILTERS = {
    "comment_type": _prop(
        "string",
        "Reviews, shouts, or all.",
        enum=["all", "reviews", "shouts"],
        default="all",
    ),
    "type": _prop(
        "string",
        "What the comments are on.",
        enum=["all", "movies", "shows", "seasons", "episodes", "lists"],
        default="all",
    ),
}

CAPABILITIES.extend(
    [
        _cap(
            "trakt.get_comment",
            "Comment text, author, spoiler flag, and like and reply counts.",
            {"comment_id": _COMMENT_ID},
            ["comment_id"],
        ),
        _cap(
            "trakt.get_comment_item",
            "The movie, show, season, episode, or list a comment is attached to.",
            {"comment_id": _COMMENT_ID, "extended": _EXTENDED},
            ["comment_id"],
        ),
        _cap(
            "trakt.list_comment_replies",
            "Replies to a comment.",
            {"comment_id": _COMMENT_ID, "page": _PAGE, "limit": _limit(10, 100)},
            ["comment_id"],
        ),
        _cap(
            "trakt.list_comment_likes",
            "Users who liked a comment.",
            {"comment_id": _COMMENT_ID, "page": _PAGE, "limit": _limit(10, 100)},
            ["comment_id"],
        ),
        _cap(
            "trakt.post_comment",
            "Post a public comment on a movie, show, season, episode, or list.",
            {
                "target": _prop(
                    "string",
                    "Kind of item to comment on.",
                    enum=["movie", "show", "season", "episode", "list"],
                ),
                "ids": _prop(
                    "object",
                    "IDs of the item, for example {trakt: 123}. Get them from a read.",
                    properties={
                        "trakt": {"type": "integer"},
                        "slug": {"type": "string"},
                        "imdb": {"type": "string"},
                        "tmdb": {"type": "integer"},
                        "tvdb": {"type": "integer"},
                    },
                ),
                "comment": _COMMENT_TEXT,
                "spoiler": _SPOILER,
                "gif": _GIF,
                "sharing": _prop(
                    "object",
                    "Override the user's sharing settings per network.",
                    properties={
                        "twitter": {"type": "boolean"},
                        "mastodon": {"type": "boolean"},
                        "tumblr": {"type": "boolean"},
                        "medium": {"type": "boolean"},
                    },
                ),
            },
            ["target", "ids"],
            destructive=True,
        ),
        _cap(
            "trakt.reply_to_comment",
            "Post a public reply to a comment.",
            {
                "comment_id": _COMMENT_ID,
                "comment": _COMMENT_TEXT,
                "spoiler": _SPOILER,
                "gif": _GIF,
            },
            ["comment_id"],
            destructive=True,
        ),
        _cap(
            "trakt.update_comment",
            "Edit one of the user's comments or replies.",
            {
                "comment_id": _COMMENT_ID,
                "comment": _COMMENT_TEXT,
                "spoiler": {
                    **_SPOILER,
                    "description": "Whether the comment is a spoiler.",
                },
                "gif": _GIF,
            },
            ["comment_id", "spoiler"],
            destructive=True,
        ),
        _cap(
            "trakt.delete_comment",
            "Delete one of the user's comments or replies. Irreversible.",
            {"comment_id": _COMMENT_ID},
            ["comment_id"],
            destructive=True,
        ),
        _cap(
            "trakt.like_comment",
            "Add the user's like to a comment. One like per comment per user.",
            {"comment_id": _COMMENT_ID},
            ["comment_id"],
            destructive=True,
        ),
        _cap(
            "trakt.unlike_comment",
            "Remove the user's like from a comment.",
            {"comment_id": _COMMENT_ID},
            ["comment_id"],
            destructive=True,
        ),
        _cap(
            "trakt.get_comment_reaction_summary",
            "Counts of each reaction type on a comment.",
            {"comment_id": _COMMENT_ID},
            ["comment_id"],
        ),
        _cap(
            "trakt.list_comment_reactions",
            "Every reaction on a comment, with the user who reacted.",
            {
                "comment_id": _COMMENT_ID,
                "extended": _EXTENDED,
                "page": _PAGE,
                "limit": _limit(10, 100),
            },
            ["comment_id"],
        ),
        _cap(
            "trakt.add_comment_reaction",
            "React to a comment.",
            {"comment_id": _COMMENT_ID, "reaction": _REACTION},
            ["comment_id", "reaction"],
            destructive=True,
        ),
        _cap(
            "trakt.remove_comment_reaction",
            "Remove one of the user's reactions from a comment.",
            {"comment_id": _COMMENT_ID, "reaction": _REACTION},
            ["comment_id", "reaction"],
            destructive=True,
        ),
        _cap(
            "trakt.list_comments_feed",
            "Site-wide trending, recently posted, or recently updated comments.",
            {
                "feed": _prop(
                    "string",
                    "Which feed to read.",
                    enum=["trending", "recent", "updates"],
                    default="trending",
                ),
                **_COMMENT_FEED_FILTERS,
                "include_replies": _prop("boolean", "Include replies inline."),
                "extended": _EXTENDED,
                "page": _PAGE,
                "limit": _limit(10, 100),
            },
        ),
        _cap(
            "trakt.list_my_comment_reactions",
            "Comments the signed-in user has reacted to.",
            {"extended": _EXTENDED, "page": _PAGE, "limit": _limit(10, 100)},
        ),
        _cap(
            "trakt.report_comment",
            "Report a comment to Trakt moderators.",
            {
                "comment_id": _COMMENT_ID,
                "reason": _prop(
                    "string",
                    "Why the comment is being reported.",
                    enum=[
                        "spoilers",
                        "language",
                        "abusive",
                        "spam",
                        "bigotry",
                        "political",
                        "offtopic",
                        "support",
                        "duplicate",
                        "too_short",
                        "other",
                    ],
                ),
                "message": _prop("string", "Optional extra context for moderators."),
            },
            ["comment_id", "reason"],
            destructive=True,
        ),
    ]
)

_PUBLIC_LIST_ID = _prop(
    "string",
    "Trakt list ID or slug, from trakt.list_popular_lists or trakt.search.",
)
_LIST_ITEM_TYPE = _prop(
    "string",
    "Limit to one item kind.",
    enum=["movie", "show", "season", "episode"],
)

CAPABILITIES.extend(
    [
        _cap(
            "trakt.get_list",
            "Details of one of the user's own lists.",
            {"list_id": _LIST_ID_FROM_USER_LISTS},
            ["list_id"],
        ),
        _cap(
            "trakt.list_list_collaborations",
            "Lists a user can collaborate on.",
            {"user": _USER},
        ),
        _cap(
            "trakt.reorder_lists",
            "Set the order of all the user's lists.",
            {
                "rank": {
                    **_ITEM_RANK,
                    "description": "Every list Trakt ID in the new order, from trakt.list_user_lists.",
                }
            },
            ["rank"],
            destructive=True,
        ),
        _cap(
            "trakt.reorder_list_items",
            "Set the order of all items on one of the user's lists.",
            {"list_id": _LIST_ID_FROM_USER_LISTS, "rank": _ITEM_RANK},
            ["list_id", "rank"],
            destructive=True,
        ),
        _cap(
            "trakt.update_list_item",
            "Change the notes or rank of one item on the user's list.",
            {
                "list_id": _LIST_ID_FROM_USER_LISTS,
                "list_item_id": _prop(
                    "integer", "List item ID from trakt.get_list_items.", minimum=1
                ),
                "notes": _NOTES,
                "rank": _prop("integer", "New position, starting at 1.", minimum=1),
            },
            ["list_id", "list_item_id"],
            destructive=True,
        ),
        _cap(
            "trakt.list_popular_lists",
            "Trending or popular public lists across Trakt.",
            {
                "chart": _prop(
                    "string",
                    "Trending by recent activity, or popular overall.",
                    enum=["trending", "popular"],
                    default="trending",
                ),
                "type": _prop(
                    "string",
                    "Personal lists or official Trakt lists.",
                    enum=["personal", "official"],
                ),
                **_MEDIA_FILTER_PROPS,
                "extended": _EXTENDED,
                "page": _PAGE,
                "limit": _limit(10, 100),
            },
        ),
        _cap(
            "trakt.get_public_list",
            "Details of any public list.",
            {"list_id": _PUBLIC_LIST_ID},
            ["list_id"],
        ),
        _cap(
            "trakt.list_public_list_items",
            "Items on any public list.",
            {
                "list_id": _PUBLIC_LIST_ID,
                "type": _LIST_ITEM_TYPE,
                "sort_by": _LIST_ITEM_SORT_BY,
                "sort_how": _LIST_ITEM_SORT_HOW,
                "extended": _EXTENDED,
                **_COLLECTION_FILTER_PROPS,
                "page": _PAGE,
                "limit": _limit(100, 1000),
            },
            ["list_id"],
        ),
        _cap(
            "trakt.list_list_comments",
            "Comments on a list.",
            {
                "list_id": _PUBLIC_LIST_ID,
                "sort": _prop(
                    "string",
                    "Comment order.",
                    enum=["newest", "oldest", "likes", "replies"],
                    default="newest",
                ),
                "page": _PAGE,
                "limit": _limit(10, 100),
            },
            ["list_id"],
        ),
        _cap(
            "trakt.list_list_likes",
            "Users who liked a list.",
            {"list_id": _PUBLIC_LIST_ID, "page": _PAGE, "limit": _limit(10, 100)},
            ["list_id"],
        ),
        _cap(
            "trakt.like_list",
            "Add the user's like to a list, which counts toward popular lists.",
            {"list_id": _PUBLIC_LIST_ID},
            ["list_id"],
            destructive=True,
        ),
        _cap(
            "trakt.unlike_list",
            "Remove the user's like from a list.",
            {"list_id": _PUBLIC_LIST_ID},
            ["list_id"],
            destructive=True,
        ),
        _cap(
            "trakt.report_list",
            "Report a list to Trakt moderators.",
            {
                "list_id": _PUBLIC_LIST_ID,
                "reason": _prop(
                    "string",
                    "Why the list is being reported.",
                    enum=[
                        "duplicate",
                        "remove",
                        "metadata",
                        "adult",
                        "language",
                        "spam",
                        "other",
                    ],
                ),
                "message": _prop("string", "Optional extra context for moderators."),
            },
            ["list_id", "reason"],
            destructive=True,
        ),
    ]
)

CAPABILITIES.append(
    _cap(
        "trakt.list_hot_releases",
        "Hot new releases, premieres, finales, or new shows across Trakt for a date window.",
        {
            "kind": _prop(
                "string",
                "Which releases to list.",
                enum=["all", "premieres", "finales", "new"],
                default="all",
            ),
            "start_date": _prop("string", "First day of the window, YYYY-MM-DD."),
            "days": _prop(
                "integer",
                "Number of days in the window.",
                minimum=1,
                maximum=33,
                default=7,
            ),
            "type": _prop(
                "string",
                "Only movies or only shows. Omit for both.",
                enum=["movie", "show"],
            ),
            **{
                k: v
                for k, v in _CALENDAR_FILTER_PROPS.items()
                if not k.startswith("ignore_")
            },
            "extended": _EXTENDED,
        },
        ["start_date"],
    )
)

_ITEM_IDS = _prop(
    "object",
    "IDs of the item, for example {trakt: 123}. Get them from a read.",
    properties={
        "trakt": {"type": "integer"},
        "slug": {"type": "string"},
        "imdb": {"type": "string"},
        "tmdb": {"type": "integer"},
        "tvdb": {"type": "integer"},
    },
)
_NOTE_ID = _prop("integer", "Note ID from trakt.list_notes.", minimum=1)
_PRIVACY = _prop("string", "Who can see it.", enum=["private", "friends", "public"])
_SMART_LIST_ID = _prop(
    "string", "Smart list Trakt ID or slug, from trakt.list_smart_lists."
)
_SMART_LIST_FIELDS = {
    "name": _prop("string", "Name of the smart list."),
    "source": _prop(
        "string",
        "Where items come from.",
        enum=[
            "trending",
            "popular",
            "anticipated",
            "recommendations",
            "discover",
            "watchlist",
            "library",
        ],
    ),
    "media_type": _prop(
        "string", "Movies, shows, or media (both).", enum=["movies", "shows", "media"]
    ),
    "privacy": _PRIVACY,
    "filters": _prop(
        "object",
        "Filter rules such as genres, years, ratings, networks, people, watchnow.",
        properties={
            "genres": {"type": "array", "items": {"type": "string"}},
            "genres_operator": {"type": "string", "enum": ["and", "or"]},
            "subgenres": {"type": "array", "items": {"type": "string"}},
            "certifications": {"type": "array", "items": {"type": "string"}},
            "languages": {"type": "array", "items": {"type": "string"}},
            "countries": {"type": "array", "items": {"type": "string"}},
            "statuses": {"type": "array", "items": {"type": "string"}},
            "networks": {"type": "array", "items": {"type": "string"}},
            "keywords": {"type": "array", "items": {"type": "string"}},
            "studios": {"type": "array", "items": {"type": "string"}},
            "people": {"type": "array", "items": {"type": "string"}},
            "people_role": {
                "type": "string",
                "enum": ["any", "cast", "directing", "writing", "producing"],
            },
            "watchnow": {"type": "array", "items": {"type": "string"}},
            "watchnow_country": {"type": "string"},
            "years": {"type": "array", "items": {"type": "integer"}},
            "released_within_days": {"type": "integer"},
            "ratings": {"type": "array", "items": {"type": "integer"}},
            "runtimes": {"type": "array", "items": {"type": "integer"}},
            "ignore_watched": {"type": "boolean"},
            "ignore_watchlisted": {"type": "boolean"},
        },
    ),
}

CAPABILITIES.extend(
    [
        _cap(
            "trakt.list_notes",
            "Notes a user has written on titles, people, plays, collection, or ratings.",
            {
                "user": _USER,
                "type": _prop(
                    "string",
                    "What the notes are on.",
                    enum=[
                        "all",
                        "movies",
                        "shows",
                        "seasons",
                        "episodes",
                        "people",
                        "history",
                        "collection",
                        "ratings",
                    ],
                    default="all",
                ),
                "extended": _EXTENDED,
                "page": _PAGE,
                "limit": _limit(10, 100),
            },
        ),
        _cap(
            "trakt.create_note",
            "Add a note to a movie, show, season, episode, or person. Free accounts have a limit.",
            {
                "target": _prop(
                    "string",
                    "Kind of item the note is on.",
                    enum=["movie", "show", "season", "episode", "person"],
                ),
                "ids": _ITEM_IDS,
                "notes": _prop(
                    "string", "Note text, up to 500 characters.", maxLength=500
                ),
                "spoiler": _prop("boolean", "Mark the note as a spoiler."),
                "privacy": _PRIVACY,
                "attached_to": _prop(
                    "object",
                    "Attach to a play, collection entry, or rating instead of the item.",
                    properties={
                        "type": {
                            "type": "string",
                            "enum": ["history", "collection", "rating"],
                        },
                        "id": {"type": "integer"},
                    },
                ),
            },
            ["target", "ids", "notes"],
            destructive=True,
        ),
        _cap(
            "trakt.get_note",
            "Note text, privacy, spoiler flag, timestamps, and the item it is on.",
            {"note_id": _NOTE_ID},
            ["note_id"],
        ),
        _cap(
            "trakt.get_note_item",
            "The item a note is attached to.",
            {"note_id": _NOTE_ID, "extended": _EXTENDED},
            ["note_id"],
        ),
        _cap(
            "trakt.update_note",
            "Edit a note's text, spoiler flag, or privacy.",
            {
                "note_id": _NOTE_ID,
                "notes": _prop(
                    "string", "New note text, up to 500 characters.", maxLength=500
                ),
                "spoiler": _prop("boolean", "Mark the note as a spoiler."),
                "privacy": _PRIVACY,
            },
            ["note_id"],
            destructive=True,
        ),
        _cap(
            "trakt.delete_note",
            "Delete one of the user's notes from its item. Irreversible.",
            {"note_id": _NOTE_ID},
            ["note_id"],
            destructive=True,
        ),
        _cap(
            "trakt.report_item",
            "Report a movie, show, season, episode, person, or user to Trakt moderators.",
            {
                "target": _prop(
                    "string",
                    "Kind of item to report.",
                    enum=["movie", "show", "season", "episode", "person", "user"],
                ),
                "id": _prop(
                    "string",
                    "Item Trakt ID or slug. Show for seasons and episodes; user slug for users.",
                ),
                "season": _MEDIA_SEASON,
                "episode": _MEDIA_EPISODE,
                "reason": _prop(
                    "string",
                    "Why it is reported. Users take spam, adult, language, or other.",
                    enum=[
                        "duplicate",
                        "remove",
                        "data_refresh",
                        "metadata",
                        "adult",
                        "runtime",
                        "language",
                        "spam",
                        "tmdb",
                        "other",
                    ],
                ),
                "message": _prop("string", "Optional extra context for moderators."),
            },
            ["target", "id", "reason"],
            destructive=True,
        ),
        _cap(
            "trakt.refresh_justwatch_links",
            "Queue a refresh of a movie or show's JustWatch streaming links. VIP only.",
            _media_props(("movie", "show")),
            ["target", "id"],
            destructive=True,
        ),
        _cap(
            "trakt.list_smart_lists",
            "A user's smart lists (lists that fill themselves from a source and filters).",
            {"user": _USER},
        ),
        _cap(
            "trakt.get_smart_list",
            "Definition of one smart list.",
            {"list_id": _SMART_LIST_ID},
            ["list_id"],
        ),
        _cap(
            "trakt.list_smart_list_items",
            "Titles a smart list currently resolves to.",
            {
                "list_id": _SMART_LIST_ID,
                "type": _prop(
                    "string",
                    "Narrow to movies or shows.",
                    enum=["all", "movies", "shows"],
                ),
                "sort_by": _prop(
                    "string",
                    "Sort field.",
                    enum=[
                        "rank",
                        "random",
                        "title",
                        "released",
                        "runtime",
                        "percentage",
                        "votes",
                        "imdb_rating",
                        "imdb_votes",
                        "tmdb_rating",
                        "tmdb_votes",
                        "rt_tomatometer",
                        "rt_audience",
                        "metascore",
                        "added",
                    ],
                ),
                "sort_how": _SORT_HOW,
                **_SMART_LIST_FILTER_PROPS,
                "extended": _EXTENDED,
                "page": _PAGE,
                "limit": _limit(10, 100),
            },
            ["list_id"],
        ),
        _cap(
            "trakt.create_smart_list",
            "Create a list that fills itself from a source and filters. Free accounts have a limit.",
            _SMART_LIST_FIELDS,
            ["name", "source", "media_type"],
            destructive=True,
        ),
        _cap(
            "trakt.update_smart_list",
            "Change a smart list's name, source, media type, privacy, or filters.",
            {"list_id": _SMART_LIST_ID, **_SMART_LIST_FIELDS},
            ["list_id"],
            destructive=True,
        ),
        _cap(
            "trakt.delete_smart_list",
            "Delete a smart list. Irreversible.",
            {"list_id": _SMART_LIST_ID},
            ["list_id"],
            destructive=True,
        ),
        _cap(
            "trakt.list_smart_list_templates",
            "Ready-made smart list templates.",
            {"extended": _EXTENDED},
        ),
        _cap(
            "trakt.list_smart_list_drafts",
            "Suggested smart list setups for a user's lists that stopped updating.",
            {"user": _USER},
        ),
        _cap(
            "trakt.get_list_smart_draft",
            "Suggested smart list setup for one of the user's stale lists.",
            {"list_id": _LIST_ID_FROM_USER_LISTS},
            ["list_id"],
        ),
        _cap(
            "trakt.convert_list_to_smart_list",
            "Turn one of the user's lists into a smart list, optionally overriding the draft.",
            {"list_id": _LIST_ID_FROM_USER_LISTS, **_SMART_LIST_FIELDS},
            ["list_id"],
            destructive=True,
        ),
    ]
)

_SYNC_ID = _prop(
    "integer",
    "Data sync ID from trakt.list_data_syncs.",
    minimum=1,
    **{"x-enum-from": "trakt.list_data_syncs", "x-enum-value-path": "$.items[*].id"},
)
_STREAMING_SERVICE_ID = _prop(
    "string",
    "Streaming service ID, for example netflix, from trakt.list_streaming_connections.",
    **{
        "x-enum-from": "trakt.list_streaming_connections",
        "x-enum-value-path": "$.items[*].id",
        "x-enum-label-path": "$.items[*].name",
    },
)
_PLEX_TOGGLES = _prop(
    "object",
    "On or off switches, for example watched, ratings, collection, watchlist.",
    additionalProperties={"type": "boolean"},
)

CAPABILITIES.extend(
    [
        _cap(
            "trakt.list_user_list_comments",
            "Comments on a user's watchlist or favorites.",
            {
                "user": _USER,
                "list": _prop(
                    "string",
                    "Which list the comments are on.",
                    enum=["watchlist", "favorites"],
                    default="watchlist",
                ),
                "sort": _prop(
                    "string",
                    "Comment order.",
                    enum=["newest", "oldest", "likes", "replies"],
                    default="newest",
                ),
                "page": _PAGE,
                "limit": _limit(10, 100),
            },
        ),
        _cap(
            "trakt.list_data_syncs",
            "Imports and syncs (Plex, streaming services, file imports) run on the account.",
            {
                "type": _prop(
                    "string",
                    "Limit to syncs made by one app.",
                    enum=["younify", "plex", "import"],
                ),
                "page": _PAGE,
                "limit": _limit(10, 100),
            },
        ),
        _cap(
            "trakt.get_data_sync",
            "One data sync with its item counts.",
            {"sync_id": _SYNC_ID},
            ["sync_id"],
        ),
        _cap(
            "trakt.undo_data_sync",
            "Undo a data sync, removing what it added.",
            {"sync_id": _SYNC_ID},
            ["sync_id"],
            destructive=True,
        ),
        _cap(
            "trakt.list_data_sync_items",
            "Items a data sync paused for review or skipped.",
            {
                "sync_id": _SYNC_ID,
                "status": _prop(
                    "string", "Paused or skipped items.", enum=["paused", "skipped"]
                ),
                "page": _PAGE,
                "limit": _limit(10, 100),
            },
            ["sync_id", "status"],
        ),
        _cap(
            "trakt.get_plex_settings",
            "Plex connection status, sync selection, and toggles. The webhook URL is removed.",
        ),
        _cap(
            "trakt.update_plex_settings",
            "Change Plex sync and scrobbler toggles, selection, or home users; optionally sync.",
            {
                "sync": _prop(
                    "object",
                    "Batch sync settings: selection and toggles.",
                    properties={
                        "selection": {
                            "type": "object",
                            "properties": {
                                "server_ids": {
                                    "type": "array",
                                    "items": {"type": "string"},
                                },
                                "library_ids": {
                                    "type": "array",
                                    "items": {"type": "object"},
                                },
                                "account_ids": {
                                    "type": "array",
                                    "items": {"type": "integer"},
                                },
                            },
                        },
                        "toggles": _PLEX_TOGGLES,
                    },
                ),
                "scrobbler": _prop(
                    "object",
                    "Real-time scrobbler settings: toggles.",
                    properties={"toggles": _PLEX_TOGGLES},
                ),
                "webhook": _prop(
                    "object",
                    "Webhook settings: home users to scrobble for.",
                    properties={
                        "home_users": {"type": "array", "items": {"type": "string"}}
                    },
                ),
                "trigger_sync": _prop(
                    "object",
                    "Start a sync after saving. True values re-pull all data for that area.",
                    properties={
                        k: {"type": "boolean"}
                        for k in (
                            "collection_all_data",
                            "ratings_all_data",
                            "watched_all_data",
                            "watchlist_all_data",
                        )
                    },
                ),
            },
            destructive=True,
        ),
        _cap(
            "trakt.disconnect_plex",
            "Stop Plex scrobbling and syncing for this Trakt account.",
            destructive=True,
        ),
        _cap("trakt.list_plex_servers", "Plex servers on the connected Plex account."),
        _cap(
            "trakt.get_plex_server",
            "Accounts and libraries on one Plex server.",
            {
                "server_id": _prop(
                    "string",
                    "Plex server machine ID from trakt.list_plex_servers.",
                    **{
                        "x-enum-from": "trakt.list_plex_servers",
                        "x-enum-value-path": "$.servers[*].id",
                        "x-enum-label-path": "$.servers[*].name",
                    },
                ),
            },
            ["server_id"],
        ),
        _cap(
            "trakt.sync_plex",
            "Sync Plex now, for one server or every selected server.",
            {
                "server_id": _prop(
                    "string",
                    "Plex server machine ID. Omit to sync every selected server.",
                ),
                "all_data": _prop(
                    "boolean", "Re-pull full history instead of an incremental sync."
                ),
            },
            destructive=True,
        ),
        _cap(
            "trakt.list_streaming_connections",
            "Streaming services the user can link for automatic history sync, with status.",
        ),
        _cap(
            "trakt.refresh_streaming_service",
            "Queue a re-sync of a linked streaming service.",
            {
                "service_id": _STREAMING_SERVICE_ID,
                "all_data": _prop(
                    "boolean", "Re-sync all data instead of only new activity."
                ),
            },
            ["service_id"],
            destructive=True,
        ),
        _cap(
            "trakt.disconnect_streaming_service",
            "Unlink a streaming service from the Trakt account.",
            {"service_id": _STREAMING_SERVICE_ID},
            ["service_id"],
            destructive=True,
        ),
        _cap(
            "trakt.list_team_members",
            "Trakt staff as user profiles. Set extended for person details and images.",
            {"extended": _EXTENDED},
        ),
    ]
)
