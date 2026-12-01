import hashlib
import hmac
import time

from constellation_connector.webhooks import (
    ALGO_SHA512,
    compute_hmac,
    verify_github,
    verify_hmac,
    verify_slack,
    verify_stripe,
)


def _hex(secret: str, body: str, algo) -> str:
    return hmac.new(secret.encode(), body.encode(), algo).hexdigest()


class TestComputeHmac:
    def test_sha256_hex(self):
        assert compute_hmac("k", "hello") == _hex("k", "hello", hashlib.sha256)

    def test_sha512_hex(self):
        got = compute_hmac("k", "hello", ALGO_SHA512)
        assert got == _hex("k", "hello", hashlib.sha512)

    def test_accepts_bytes(self):
        assert compute_hmac(b"k", b"hello") == _hex("k", "hello", hashlib.sha256)


class TestVerifyHmac:
    def test_match(self):
        sig = compute_hmac("k", "body")
        assert verify_hmac("k", "body", sig) is True

    def test_mismatch(self):
        assert verify_hmac("k", "body", "deadbeef") is False

    def test_prefix_stripped(self):
        sig = "sha256=" + compute_hmac("k", "body")
        assert verify_hmac("k", "body", sig, prefix="sha256=") is True

    def test_none_signature(self):
        assert verify_hmac("k", "body", None) is False

    def test_case_insensitive(self):
        sig = compute_hmac("k", "body").upper()
        assert verify_hmac("k", "body", sig) is True


class TestGitHub:
    def test_match(self):
        body = b'{"action":"opened"}'
        sig = "sha256=" + hmac.new(b"secret", body, hashlib.sha256).hexdigest()
        assert verify_github("secret", body, sig) is True

    def test_mismatch(self):
        assert verify_github("secret", b"x", "sha256=abc") is False

    def test_missing_prefix_fails(self):
        body = b"x"
        bare = hmac.new(b"secret", body, hashlib.sha256).hexdigest()
        assert verify_github("secret", body, bare) is False


class TestStripe:
    def _sign(self, secret, ts, body):
        payload = f"{ts}.{body}".encode()
        return hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()

    def test_match(self):
        ts = int(time.time())
        body = '{"id":"evt_1"}'
        sig = self._sign("whsec", ts, body)
        header = f"t={ts},v1={sig}"
        assert verify_stripe("whsec", body, header) is True

    def test_old_timestamp_rejected(self):
        ts = int(time.time()) - 1000
        body = "{}"
        header = f"t={ts},v1={self._sign('whsec', ts, body)}"
        assert verify_stripe("whsec", body, header, tolerance=300) is False

    def test_bad_signature_rejected(self):
        ts = int(time.time())
        header = f"t={ts},v1=deadbeef"
        assert verify_stripe("whsec", "{}", header) is False

    def test_missing_t(self):
        assert verify_stripe("whsec", "{}", "v1=abc") is False

    def test_missing_v1(self):
        ts = int(time.time())
        assert verify_stripe("whsec", "{}", f"t={ts}") is False

    def test_garbage_header(self):
        assert verify_stripe("whsec", "{}", "") is False


class TestSlack:
    def _sign(self, secret, ts, body):
        base = f"v0:{ts}:{body}".encode()
        return "v0=" + hmac.new(secret.encode(), base, hashlib.sha256).hexdigest()

    def test_match(self):
        ts = str(int(time.time()))
        body = "payload=foo"
        sig = self._sign("ssec", ts, body)
        assert verify_slack("ssec", body, ts, sig) is True

    def test_old_timestamp_rejected(self):
        ts = str(int(time.time()) - 1000)
        sig = self._sign("ssec", ts, "x")
        assert verify_slack("ssec", "x", ts, sig, tolerance=300) is False

    def test_bad_signature(self):
        ts = str(int(time.time()))
        assert verify_slack("ssec", "x", ts, "v0=deadbeef") is False

    def test_non_numeric_timestamp(self):
        assert verify_slack("ssec", "x", "notanumber", "v0=abc") is False
