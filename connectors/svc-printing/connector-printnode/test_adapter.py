"""Tests for the PrintNode adapter."""

import pytest
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
)
from constellation_connector.testing import FakeResponse, fake_session

from adapter import API_BASE, PrintNodeAdapter


def _adapter_with(session) -> PrintNodeAdapter:
    adapter = PrintNodeAdapter()
    bound = session
    adapter._http_factory = lambda session=None: HTTPClient(
        base_url=API_BASE, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _credentials() -> dict:
    return {"api_key": "KEY"}


class TestAuth:
    def test_missing_key(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("printnode.list_computers", {}, {})
        assert exc.value.code == BAD_REQUEST

    def test_unknown_capability(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("printnode.nonexistent", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_basic_auth_tuple_passed(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute("printnode.list_computers", {}, _credentials())
        auth = session.request.call_args.kwargs["auth"]
        assert auth == ("KEY", "")

    def test_child_account_id_header(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute(
            "printnode.list_printers",
            {"child_account_id": "42"},
            _credentials(),
        )
        headers = session.request.call_args.kwargs["headers"]
        assert headers["X-Child-Account-By-Id"] == "42"
        assert "X-Child-Account-By-Email" not in headers

    def test_child_account_email_header(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute(
            "printnode.list_printers",
            {"child_account_email": "child@example.com"},
            _credentials(),
        )
        headers = session.request.call_args.kwargs["headers"]
        assert headers["X-Child-Account-By-Email"] == "child@example.com"

    def test_child_account_id_wins_over_email(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute(
            "printnode.list_printers",
            {"child_account_id": "42", "child_account_email": "x@y.z"},
            _credentials(),
        )
        headers = session.request.call_args.kwargs["headers"]
        assert headers.get("X-Child-Account-By-Id") == "42"
        assert "X-Child-Account-By-Email" not in headers

    def test_child_account_creator_ref_header(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute(
            "printnode.list_printers",
            {},
            {"api_key": "KEY", "child_account_creator_ref": "ada.lovelace"},
        )
        headers = session.request.call_args.kwargs["headers"]
        assert headers["X-Child-Account-By-CreatorRef"] == "ada.lovelace"
        assert "X-Child-Account-By-Id" not in headers

    def test_creator_ref_ignored_when_id_or_email_set(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute(
            "printnode.list_printers",
            {},
            {
                "api_key": "KEY",
                "child_account_email": "x@y.z",
                "child_account_creator_ref": "ada.lovelace",
            },
        )
        headers = session.request.call_args.kwargs["headers"]
        assert headers["X-Child-Account-By-Email"] == "x@y.z"
        assert "X-Child-Account-By-CreatorRef" not in headers

    def test_creator_ref_param_is_not_a_header(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute(
            "printnode.list_printers",
            {"child_account_creator_ref": "ada.lovelace"},
            _credentials(),
        )
        headers = session.request.call_args.kwargs["headers"]
        assert "X-Child-Account-By-CreatorRef" not in headers


class TestErrorMapping:
    def test_401_invalid_token(self):
        session = fake_session([FakeResponse(401, json_body={"message": "bad key"})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("printnode.list_computers", {}, _credentials())
        assert exc.value.code == INVALID_TOKEN

    def test_404_not_found(self):
        session = fake_session([FakeResponse(404, json_body={"message": "missing"})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "printnode.get_printer", {"printer_id": "999"}, _credentials()
            )
        assert exc.value.code == NOT_FOUND

    def test_429_rate_limited(self):
        session = fake_session([FakeResponse(429) for _ in range(4)])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("printnode.list_computers", {}, _credentials())
        assert exc.value.code == RATE_LIMITED


class TestComputers:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {"id": 1, "name": "shop-pc", "hostname": "shop-pc.local"}
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("printnode.list_computers", {}, _credentials())
        assert result["computers"][0]["id"] == 1

    def test_list_paginates(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute(
            "printnode.list_computers",
            {"limit": 900, "dir": "ASC", "after": "12"},
            _credentials(),
        )
        params = session.request.call_args.kwargs["params"]
        assert params == {"limit": "500", "dir": "asc", "after": "12"}

    def test_get(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"id": 13, "state": "connected"}])]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "printnode.get_computer", {"computer_id": "13"}, _credentials()
        )
        method, url = session.request.call_args.args[:2]
        assert method == "GET"
        assert url == f"{API_BASE}/computers/13"
        assert result["computer"]["state"] == "connected"

    def test_get_rejects_non_numeric_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "printnode.get_computer", {"computer_id": "1/../whoami"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete(self):
        session = fake_session([FakeResponse(200, json_body=[13])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "printnode.delete_computer", {"computer_id": 13}, _credentials()
        )
        method, url = session.request.call_args.args[:2]
        assert method == "DELETE"
        assert url == f"{API_BASE}/computers/13"
        assert result["deleted"] == [13]


class TestPrinters:
    def test_list_all(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"id": 5, "name": "Zebra"}])]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("printnode.list_printers", {}, _credentials())
        assert result["printers"][0]["name"] == "Zebra"
        # Path should be /printers
        url = session.request.call_args.args[1]
        assert url.endswith("/printers")

    def test_list_by_computer(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"id": 6, "name": "Brother"}])]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "printnode.list_printers",
            {"computer_id": "9"},
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert url.endswith("/computers/9/printers")

    def test_list_paginates(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute(
            "printnode.list_printers", {"limit": 10, "after": "5"}, _credentials()
        )
        assert session.request.call_args.kwargs["params"] == {
            "limit": "10",
            "after": "5",
        }

    def test_list_rejects_bad_computer_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "printnode.list_printers", {"computer_id": "9?x=1"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_get(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"id": 5, "name": "Zebra"}])]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "printnode.get_printer", {"printer_id": "5"}, _credentials()
        )
        assert result["printer"]["id"] == 5


class TestPrintJobs:
    def test_list_with_cursor(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"id": 1, "title": "job"}])]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "printnode.list_print_jobs",
            {"limit": 50, "dir": "asc", "after": "100"},
            _credentials(),
        )
        params = session.request.call_args.kwargs["params"]
        assert params["limit"] == "50"
        assert params["dir"] == "asc"
        assert params["after"] == "100"

    def test_list_rejects_bad_dir(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "printnode.list_print_jobs", {"dir": "sideways"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_get(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"id": 7, "state": "done"}])]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "printnode.get_print_job", {"job_id": "7"}, _credentials()
        )
        assert result["print_job"]["id"] == 7

    def test_create_requires_printer(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "printnode.create_print_job",
                {
                    "title": "T",
                    "content_type": "pdf_uri",
                    "content": "https://x/y.pdf",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_rejects_bad_content_type(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "printnode.create_print_job",
                {
                    "printer_id": "5",
                    "title": "T",
                    "content_type": "html",
                    "content": "x",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_happy_path(self):
        session = fake_session([FakeResponse(201, json_body=12345)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "printnode.create_print_job",
            {
                "printer_id": "5",
                "title": "Label #42",
                "content_type": "pdf_uri",
                "content": "https://example.com/label.pdf",
                "qty": 2,
                "expire_after": 600,
                "options": {"paper": "4x6"},
            },
            _credentials(),
        )
        assert result["job_id"] == 12345
        assert result["already_submitted"] is False
        body = session.request.call_args.kwargs["json"]
        assert body["printerId"] == 5
        assert body["title"] == "Label #42"
        assert body["contentType"] == "pdf_uri"
        assert body["qty"] == 2
        assert body["expireAfter"] == 600
        assert body["options"] == {"paper": "4x6"}
        assert body["source"] == "constellation"

    def test_cancel(self):
        session = fake_session([FakeResponse(200, json_body=[12345])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "printnode.cancel_print_job", {"job_id": "12345"}, _credentials()
        )
        assert result["deleted"] == [12345]
        assert session.request.call_args.args[0] == "DELETE"

    def test_list_by_printer(self):
        session = fake_session([FakeResponse(200, json_body=[{"id": 3}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "printnode.list_print_jobs",
            {"printer_id": "5", "limit": 2},
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert url == f"{API_BASE}/printers/5/printjobs"
        assert session.request.call_args.kwargs["params"] == {"limit": "2"}
        assert result["print_jobs"] == [{"id": 3}]

    def test_create_sends_generated_idempotency_key(self):
        session = fake_session([FakeResponse(201, json_body=9)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "printnode.create_print_job",
            {
                "printer_id": "5",
                "title": "T",
                "content_type": "pdf_uri",
                "content": "https://x/y.pdf",
            },
            _credentials(),
        )
        key = session.request.call_args.kwargs["headers"]["X-Idempotency-Key"]
        assert key
        assert result["idempotency_key"] == key

    def test_create_uses_caller_idempotency_key(self):
        session = fake_session([FakeResponse(201, json_body=9)])
        adapter = _adapter_with(session)
        adapter.execute(
            "printnode.create_print_job",
            {
                "printer_id": "5",
                "title": "T",
                "content_type": "pdf_uri",
                "content": "https://x/y.pdf",
                "idempotency_key": "order-42",
            },
            _credentials(),
        )
        headers = session.request.call_args.kwargs["headers"]
        assert headers["X-Idempotency-Key"] == "order-42"

    def test_create_retry_after_accepted_attempt_reports_duplicate(self):
        session = fake_session(
            [
                FakeResponse(503),
                FakeResponse(409, json_body={"code": "Conflict"}),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "printnode.create_print_job",
            {
                "printer_id": "5",
                "title": "T",
                "content_type": "pdf_uri",
                "content": "https://x/y.pdf",
            },
            _credentials(),
        )
        keys = {
            c.kwargs["headers"]["X-Idempotency-Key"]
            for c in session.request.call_args_list
        }
        assert len(keys) == 1
        assert result["already_submitted"] is True
        assert result["job_id"] is None
        assert result["idempotency_key"] in keys

    def test_create_reused_key_reports_duplicate(self):
        session = fake_session([FakeResponse(409, json_body={"code": "Conflict"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "printnode.create_print_job",
            {
                "printer_id": "5",
                "title": "T",
                "content_type": "pdf_uri",
                "content": "https://x/y.pdf",
                "idempotency_key": "order-42",
            },
            _credentials(),
        )
        assert result["already_submitted"] is True
        assert result["idempotency_key"] == "order-42"
        assert session.request.call_count == 1

    def test_create_content_authentication_not_echoed(self):
        session = fake_session([FakeResponse(201, json_body=9)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "printnode.create_print_job",
            {
                "printer_id": "5",
                "title": "T",
                "content_type": "pdf_uri",
                "content": "https://x/y.pdf",
                "content_authentication": {
                    "type": "BasicAuth",
                    "user": "u",
                    "password": "p",
                },
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["authentication"] == {
            "type": "BasicAuth",
            "credentials": {"user": "u", "pass": "p"},
        }
        assert "authentication" not in result["request"]

    def test_create_rejects_bad_auth_type(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "printnode.create_print_job",
                {
                    "printer_id": "5",
                    "title": "T",
                    "content_type": "pdf_uri",
                    "content": "https://x/y.pdf",
                    "content_authentication": {"type": "Bearer"},
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_cancel_printer_jobs(self):
        session = fake_session([FakeResponse(200, json_body=[1, 2])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "printnode.cancel_printer_jobs", {"printer_id": "5"}, _credentials()
        )
        method, url = session.request.call_args.args[:2]
        assert method == "DELETE"
        assert url == f"{API_BASE}/printers/5/printjobs"
        assert result["deleted"] == [1, 2]

    def test_list_states_all(self):
        states = [[{"printJobId": 624, "state": "new"}]]
        session = fake_session([FakeResponse(200, json_body=states)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "printnode.list_print_job_states", {"limit": 1}, _credentials()
        )
        url = session.request.call_args.args[1]
        assert url == f"{API_BASE}/printjobs/states"
        assert session.request.call_args.kwargs["params"] == {"limit": "1"}
        assert result["states"] == states

    def test_list_states_for_job(self):
        session = fake_session([FakeResponse(200, json_body=[[]])])
        adapter = _adapter_with(session)
        adapter.execute(
            "printnode.list_print_job_states", {"job_id": "624"}, _credentials()
        )
        url = session.request.call_args.args[1]
        assert url == f"{API_BASE}/printjobs/624/states"


class TestScales:
    def test_list_all(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"mass": {"grams": 250}}])]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("printnode.list_scales", {}, _credentials())
        assert result["scales"][0]["mass"]["grams"] == 250
        url = session.request.call_args.args[1]
        assert url.endswith("/scales")

    def test_list_by_computer(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute(
            "printnode.list_scales",
            {"computer_id": "9"},
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert url.endswith("/computer/9/scales")

    def test_list_by_device_name(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute(
            "printnode.list_scales",
            {"computer_id": "9", "device_name": "PrintNode Test Scale"},
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert url == f"{API_BASE}/computer/9/scales/PrintNode%20Test%20Scale"

    def test_list_device_name_requires_computer(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "printnode.list_scales", {"device_name": "x"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_get(self):
        reading = {"deviceName": "Scale/1", "deviceNum": 2, "mass": [250000, None]}
        session = fake_session([FakeResponse(200, json_body=reading)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "printnode.get_scale",
            {"computer_id": "9", "device_name": "Scale/1", "device_number": 2},
            _credentials(),
        )
        method, url = session.request.call_args.args[:2]
        assert method == "GET"
        assert url == f"{API_BASE}/computer/9/scale/Scale%2F1/2"
        assert result["scale"]["mass"] == [250000, None]

    def test_get_stale_scale_is_not_found(self):
        session = fake_session(
            [FakeResponse(404, json_body={"code": "ResourceNotFound"})]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "printnode.get_scale",
                {"computer_id": "9", "device_name": "s"},
                _credentials(),
            )
        assert exc.value.code == NOT_FOUND
        assert session.request.call_args.args[1].endswith("/scale/s/0")

    def test_get_null_device_number_means_zero(self):
        session = fake_session([FakeResponse(200, json_body={"deviceNum": 0})])
        adapter = _adapter_with(session)
        adapter.execute(
            "printnode.get_scale",
            {"computer_id": "9", "device_name": "s", "device_number": None},
            _credentials(),
        )
        assert session.request.call_args.args[1] == f"{API_BASE}/computer/9/scale/s/0"


def _webhook(webhook_id: int = 11) -> dict:
    return {
        "webhookId": webhook_id,
        "url": "https://hooks.example.com/pn",
        "secret": "s3cret",
        "messages": ["*"],
        "counts": {"receivedEvents": 0},
    }


class TestWebhooks:
    def test_list_scrubs_secret(self):
        session = fake_session([FakeResponse(200, json_body=[_webhook()])])
        adapter = _adapter_with(session)
        result = adapter.execute("printnode.list_webhooks", {}, _credentials())
        method, url = session.request.call_args.args[:2]
        assert (method, url) == ("GET", f"{API_BASE}/webhooks")
        assert result["webhooks"][0]["webhookId"] == 11
        assert "secret" not in result["webhooks"][0]

    def test_create(self):
        session = fake_session([FakeResponse(200, json_body=[_webhook()])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "printnode.create_webhook",
            {
                "url": "https://hooks.example.com/pn",
                "secret": "s3cret",
                "messages": ["print job state", "computer state"],
            },
            _credentials(),
        )
        method, url = session.request.call_args.args[:2]
        assert (method, url) == ("POST", f"{API_BASE}/webhook")
        assert session.request.call_args.kwargs["json"] == {
            "url": "https://hooks.example.com/pn",
            "secret": "s3cret",
            "messages": ["print job state", "computer state"],
        }
        assert "secret" not in result["webhooks"][0]

    def test_create_rejects_star_with_others(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "printnode.create_webhook",
                {
                    "url": "https://x.example",
                    "secret": "s",
                    "messages": ["*", "computer state"],
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_rejects_non_http_url(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "printnode.create_webhook",
                {"url": "file:///etc/passwd", "secret": "s", "messages": ["*"]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update(self):
        session = fake_session([FakeResponse(200, json_body=[_webhook(188)])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "printnode.update_webhook",
            {"webhook_id": "188", "messages": ["computer state"]},
            _credentials(),
        )
        method, url = session.request.call_args.args[:2]
        assert (method, url) == ("PATCH", f"{API_BASE}/webhook/188")
        assert session.request.call_args.kwargs["json"] == {
            "messages": ["computer state"]
        }
        assert "secret" not in result["webhooks"][0]

    def test_update_requires_a_change(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "printnode.update_webhook", {"webhook_id": "188"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "printnode.delete_webhook", {"webhook_id": 188}, _credentials()
        )
        method, url = session.request.call_args.args[:2]
        assert (method, url) == ("DELETE", f"{API_BASE}/webhook/188")
        assert result["webhooks"] == []


class TestAccount:
    def test_whoami(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": 1, "email": "u@x.com", "credits": 100})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("printnode.get_account", {}, _credentials())
        assert result["account"]["credits"] == 100

    def test_list_child_accounts(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body=[{"Account": {"id": 7, "email": "child@x.com"}}]
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("printnode.list_child_accounts", {}, _credentials())
        assert result["child_accounts"][0]["Account"]["id"] == 7


class TestVerify:
    def test_success_issues_one_request(self):
        session = fake_session([FakeResponse(200, json_body={"id": 1})])
        adapter = _adapter_with(session)
        result = adapter.verify(_credentials())

        assert result["verified"] is True
        assert result["verified_capability_id"] == "printnode.get_account"
        assert session.request.call_count == 1
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1] == f"{API_BASE}/whoami"

    def test_401_is_invalid_token_without_fallback(self):
        session = fake_session([FakeResponse(401, text="unauthorized")])
        adapter = _adapter_with(session)
        result = adapter.verify(_credentials())

        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_probe_capability_is_declared_and_safe(self):
        from capabilities import CAPABILITIES

        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "printnode.get_account"
        )
        assert not cap.get("destructive")


def _child_credentials() -> dict:
    return {"api_key": "KEY", "child_account_id": "477"}


class TestAccountScrubbing:
    def test_whoami_drops_api_keys(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"id": 477, "ApiKeys": {"production": "abc123"}},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("printnode.get_account", {}, _credentials())
        assert result["account"] == {"id": 477}

    def test_child_accounts_drop_api_keys(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[{"Account": {"id": 7}, "ApiKeys": {"dev": "abc"}}],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("printnode.list_child_accounts", {}, _credentials())
        assert result["child_accounts"] == [{"Account": {"id": 7}}]


class TestChildAccounts:
    def test_list_controllable(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"id": 477, "ApiKeys": {"p": "k"}}])]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "printnode.list_controllable_accounts", {}, _credentials()
        )
        method, url = session.request.call_args.args[:2]
        assert (method, url) == ("GET", f"{API_BASE}/account/controllable")
        assert result == {"accounts": [{"id": 477}]}

    def test_create(self):
        created = {
            "Account": {"id": 477, "email": "ada@example.com"},
            "ApiKeys": {"development": "f4c2"},
            "Tags": {"likes": "pianos"},
            "credits": None,
        }
        session = fake_session([FakeResponse(200, json_body=created)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "printnode.create_child_account",
            {
                "email": "ada@example.com",
                "password": "password",
                "creator_ref": "ada",
                "tags": {"likes": "pianos"},
            },
            _credentials(),
        )
        method, url = session.request.call_args.args[:2]
        assert (method, url) == ("POST", f"{API_BASE}/account")
        assert session.request.call_args.kwargs["json"] == {
            "Account": {
                "firstname": "-",
                "lastname": "-",
                "email": "ada@example.com",
                "password": "password",
                "creatorRef": "ada",
            },
            "Tags": {"likes": "pianos"},
        }
        assert "ApiKeys" not in result["account"]
        assert result["account"]["Account"]["id"] == 477

    def test_create_rejects_short_password(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "printnode.create_child_account",
                {"email": "a@b.c", "password": "short"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": 477, "ApiKeys": {"p": "k"}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "printnode.update_child_account",
            {"email": "new@example.com", "creator_ref": "ada2"},
            _child_credentials(),
        )
        method, url = session.request.call_args.args[:2]
        assert (method, url) == ("PATCH", f"{API_BASE}/account")
        assert session.request.call_args.kwargs["json"] == {
            "email": "new@example.com",
            "creatorRef": "ada2",
        }
        headers = session.request.call_args.kwargs["headers"]
        assert headers["X-Child-Account-By-Id"] == "477"
        assert result["account"] == {"id": 477}

    @pytest.mark.parametrize(
        "capability,params",
        [
            ("printnode.update_child_account", {"email": "x@y.z"}),
            ("printnode.delete_child_account", {}),
            ("printnode.get_child_account_state", {}),
            ("printnode.set_child_account_state", {"state": "suspended"}),
            ("printnode.delete_api_key", {"description": "dev"}),
        ],
    )
    def test_child_only_capabilities_refuse_parent_credential(self, capability, params):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, params, _credentials())
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0

    def test_child_account_param_cannot_satisfy_child_requirement(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "printnode.delete_child_account",
                {"child_account_id": "477"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "printnode.delete_child_account", {}, _child_credentials()
        )
        method, url = session.request.call_args.args[:2]
        assert (method, url) == ("DELETE", f"{API_BASE}/account")
        assert result == {"deleted": True}

    def test_creator_ref_credential_satisfies_child_requirement(self):
        session = fake_session([FakeResponse(200, json_body="active")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "printnode.get_child_account_state",
            {},
            {"api_key": "KEY", "child_account_creator_ref": "ada.lovelace"},
        )
        headers = session.request.call_args.kwargs["headers"]
        assert headers["X-Child-Account-By-CreatorRef"] == "ada.lovelace"
        assert result == {"state": "active"}

    def test_get_state(self):
        session = fake_session([FakeResponse(200, json_body="suspended")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "printnode.get_child_account_state", {}, _child_credentials()
        )
        assert session.request.call_args.args[1] == f"{API_BASE}/account/state"
        assert result == {"state": "suspended"}

    def test_set_state(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "printnode.set_child_account_state",
            {"state": "suspended"},
            _child_credentials(),
        )
        method, url = session.request.call_args.args[:2]
        assert (method, url) == ("PUT", f"{API_BASE}/account/state")
        assert session.request.call_args.kwargs["json"] == "suspended"
        assert result == {"state": "suspended"}

    def test_set_state_rejects_unknown(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "printnode.set_child_account_state",
                {"state": "deleted"},
                _child_credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestTags:
    def test_get(self):
        session = fake_session([FakeResponse(200, json_body="pianos")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "printnode.get_account_tag", {"name": "likes"}, _credentials()
        )
        method, url = session.request.call_args.args[:2]
        assert (method, url) == ("GET", f"{API_BASE}/account/tag/likes")
        assert result == {"name": "likes", "value": "pianos"}

    def test_set(self):
        session = fake_session([FakeResponse(201, json_body="created")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "printnode.set_account_tag",
            {"name": "likes", "value": "pianos"},
            _credentials(),
        )
        method, url = session.request.call_args.args[:2]
        assert (method, url) == ("POST", f"{API_BASE}/account/tag/likes")
        assert session.request.call_args.kwargs["json"] == "pianos"
        assert result["result"] == "created"

    def test_rejects_bad_name(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "printnode.get_account_tag", {"name": "../whoami"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_set_rejects_long_value(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "printnode.set_account_tag",
                {"name": "big", "value": "x" * 1025},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete(self):
        session = fake_session([FakeResponse(200, json_body=True)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "printnode.delete_account_tag", {"name": "likes"}, _credentials()
        )
        method, url = session.request.call_args.args[:2]
        assert (method, url) == ("DELETE", f"{API_BASE}/account/tag/likes")
        assert result == {"name": "likes", "deleted": True}


class TestApiKeys:
    def test_delete(self):
        session = fake_session([FakeResponse(200, json_body=True)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "printnode.delete_api_key",
            {"description": "dev key/1"},
            _child_credentials(),
        )
        method, url = session.request.call_args.args[:2]
        assert (method, url) == ("DELETE", f"{API_BASE}/account/apikey/dev%20key%2F1")
        assert result == {"deleted": True}


class TestPathSegments:
    @pytest.mark.parametrize(
        "capability,params",
        [
            ("printnode.get_printer", {"printer_id": "../whoami"}),
            ("printnode.get_print_job", {"job_id": "1/../../whoami"}),
            ("printnode.cancel_print_job", {"job_id": "1/../../account"}),
            ("printnode.get_account_tag", {"name": ".."}),
            ("printnode.delete_account_tag", {"name": ".."}),
            ("printnode.delete_api_key", {"description": ".."}),
            ("printnode.list_scales", {"computer_id": "9", "device_name": ".."}),
            (
                "printnode.get_scale",
                {"computer_id": "9", "device_name": "."},
            ),
        ],
    )
    def test_rejects_segments_that_change_the_path(self, capability, params):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, params, _child_credentials())
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0

    def test_cancel_print_job_uses_numeric_id(self):
        session = fake_session([FakeResponse(200, json_body=[12345])])
        adapter = _adapter_with(session)
        adapter.execute("printnode.cancel_print_job", {"job_id": 12345}, _credentials())
        method, url = session.request.call_args.args[:2]
        assert (method, url) == ("DELETE", f"{API_BASE}/printjobs/12345")


class TestClientDownloads:
    def test_latest(self):
        latest = {"os": "windows", "version": "4.27.8", "url": "https://dl/x.exe"}
        session = fake_session([FakeResponse(200, json_body=latest)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "printnode.get_latest_client_download", {"os": "windows"}, _credentials()
        )
        method, url = session.request.call_args.args[:2]
        assert (method, url) == ("GET", f"{API_BASE}/download/client/windows")
        assert result["download"]["version"] == "4.27.8"

    def test_latest_rejects_unknown_os(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "printnode.get_latest_client_download", {"os": "../x"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_list(self):
        session = fake_session([FakeResponse(200, json_body=[{"id": 18}])])
        adapter = _adapter_with(session)
        result = adapter.execute("printnode.list_client_downloads", {}, _credentials())
        assert session.request.call_args.args[1] == f"{API_BASE}/download/clients"
        assert result["downloads"] == [{"id": 18}]

    def test_list_one(self):
        session = fake_session([FakeResponse(200, json_body=[{"id": 18}])])
        adapter = _adapter_with(session)
        adapter.execute(
            "printnode.list_client_downloads", {"download_id": "18"}, _credentials()
        )
        assert session.request.call_args.args[1] == f"{API_BASE}/download/clients/18"

    def test_set_enabled(self):
        session = fake_session([FakeResponse(200, json_body=[18])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "printnode.set_client_download_enabled",
            {"download_id": "18", "enabled": False},
            _credentials(),
        )
        method, url = session.request.call_args.args[:2]
        assert (method, url) == ("PATCH", f"{API_BASE}/download/clients/18")
        assert session.request.call_args.kwargs["json"] == {"enabled": False}
        assert result == {"updated": [18], "enabled": False}

    def test_set_enabled_requires_bool(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "printnode.set_client_download_enabled",
                {"download_id": "18", "enabled": "no"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestCapabilityDeclarations:
    def test_every_capability_has_a_handler(self):
        from capabilities import CAPABILITIES

        adapter = _adapter_with(fake_session([]))
        for cap in CAPABILITIES:
            try:
                adapter.execute(cap["capability_id"], {}, {})
            except ExecutionError as exc:
                assert "unknown capability" not in str(exc), cap["capability_id"]

    def test_capability_ids_are_unique(self):
        from capabilities import CAPABILITIES

        ids = [c["capability_id"] for c in CAPABILITIES]
        assert len(ids) == len(set(ids))

    def test_param_descriptions_are_short(self):
        from capabilities import CAPABILITIES

        for cap in CAPABILITIES:
            props = cap["parameter_schema"].get("properties", {})
            for name, prop in props.items():
                if name.startswith("child_account"):
                    continue
                desc = prop.get("description", "")
                assert len(desc) <= 100, (cap["capability_id"], name)
                assert "\u2014" not in desc and "\u2013" not in desc

    def test_capability_descriptions_are_short(self):
        from capabilities import CAPABILITIES

        for cap in CAPABILITIES:
            desc = cap["description"]
            assert len(desc) <= 100, cap["capability_id"]
            assert "\u2014" not in desc and "\u2013" not in desc, cap["capability_id"]
