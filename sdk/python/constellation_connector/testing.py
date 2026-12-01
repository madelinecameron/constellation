"""Test helpers for connector adapters.

Two pieces:
  - :func:`load_fixture` to read recorded HTTP responses from a connector's
    ``fixtures/`` directory
  - :class:`FakeResponse` and :func:`fake_session` to drive HTTPClient /
    GraphClient without hitting the network

Convention:

    connector-foo/
      adapter.py
      test_adapter.py
      fixtures/
        list_things.json
        things/
          create_response.json

In ``test_adapter.py``::

    from constellation_connector.testing import load_fixture, FakeResponse, fake_session

    def test_list_things():
        body = load_fixture(__file__, "list_things.json")
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = FooAdapter(session=session)
        ...
"""

import json
import os
from pathlib import Path
from typing import Any, Iterable, Mapping, Optional, Union
from unittest.mock import MagicMock


def load_fixture(test_file: Union[str, os.PathLike], *parts: str) -> Any:
    """Load a fixture relative to ``test_file``'s directory.

    Resolves ``Path(test_file).parent / "fixtures" / *parts``. JSON files are
    parsed; everything else is returned as a UTF-8 string.

    Pass ``__file__`` as the first argument from your test module.
    """
    base = Path(test_file).resolve().parent
    path = base / "fixtures"
    for part in parts:
        path = path / part
    if not path.exists():
        raise FileNotFoundError(f"fixture not found: {path}")
    raw = path.read_bytes()
    if path.suffix.lower() == ".json":
        return json.loads(raw)
    return raw.decode("utf-8")


class FakeResponse:
    """Minimal stand-in for ``requests.Response``.

    Has the attributes HTTPClient inspects: ``status_code``, ``headers``,
    ``content``, ``text``, ``json()``.
    """

    def __init__(
        self,
        status_code: int = 200,
        json_body: Any = None,
        text: Optional[str] = None,
        headers: Optional[Mapping[str, str]] = None,
        content: Optional[bytes] = None,
    ):
        self.status_code = status_code
        self._json = json_body
        if text is not None:
            self.text = text
        elif json_body is not None:
            self.text = json.dumps(json_body)
        else:
            self.text = ""
        self.headers = dict(headers or {})
        self.content = content if content is not None else self.text.encode("utf-8")

    def json(self) -> Any:
        if self._json is not None:
            return self._json
        if not self.text:
            raise ValueError("no JSON body")
        return json.loads(self.text)


def fake_session(
    responses: Union[Iterable[FakeResponse], Mapping[tuple[str, str], FakeResponse]],
) -> MagicMock:
    """Build a MagicMock that quacks like ``requests.Session``.

    Two modes:
      - **Sequence**: pass a list/tuple of FakeResponse; calls are returned in order.
      - **Routing**: pass a dict mapping ``(method, path_suffix)`` to FakeResponse.
        The mock matches the first entry whose URL ends with ``path_suffix``.

    Inspect ``session.request.call_args_list`` to assert what was sent.
    """
    session = MagicMock(spec=["request"])

    if isinstance(responses, Mapping):
        routes = dict(responses)

        def _route(method: str, url: str, **kwargs: Any) -> FakeResponse:
            for (m, suffix), resp in routes.items():
                if method.upper() == m.upper() and url.endswith(suffix):
                    return resp
            raise AssertionError(
                f"unexpected request: {method} {url}; "
                f"known routes: {list(routes.keys())}"
            )

        session.request.side_effect = _route
    else:
        seq = list(responses)
        it = iter(seq)

        def _next(*_args: Any, **_kwargs: Any) -> FakeResponse:
            try:
                return next(it)
            except StopIteration:
                raise AssertionError(
                    f"more requests than fixtures supplied ({len(seq)} responses defined)"
                )

        session.request.side_effect = _next

    return session
