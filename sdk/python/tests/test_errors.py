import pytest
from constellation_connector import (
    ExecutionError,
    UPSTREAM_ERROR,
    INVALID_TOKEN,
    RATE_LIMITED,
    BAD_REQUEST,
    NOT_FOUND,
)


class TestExecutionError:
    def test_stores_code_and_message(self):
        err = ExecutionError(UPSTREAM_ERROR, "server down")
        assert err.code == UPSTREAM_ERROR
        assert err.message == "server down"
        assert err.retryable is False

    def test_retryable_flag(self):
        err = ExecutionError(RATE_LIMITED, "too many requests", retryable=True)
        assert err.retryable is True

    def test_str_format(self):
        err = ExecutionError(INVALID_TOKEN, "expired")
        assert str(err) == "INVALID_TOKEN: expired"

    def test_is_exception(self):
        with pytest.raises(ExecutionError):
            raise ExecutionError(BAD_REQUEST, "bad")


class TestErrorConstants:
    def test_constants_are_strings(self):
        for code in [
            UPSTREAM_ERROR,
            INVALID_TOKEN,
            RATE_LIMITED,
            BAD_REQUEST,
            NOT_FOUND,
        ]:
            assert isinstance(code, str)
            assert code == code.upper()
