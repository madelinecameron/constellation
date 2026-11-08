class ExecutionError(Exception):
    """Raised by adapters for provider-level failures."""

    def __init__(self, code: str, message: str, retryable: bool = False):
        self.code = code
        self.message = message
        self.retryable = retryable
        super().__init__(f"{code}: {message}")


UPSTREAM_ERROR = "UPSTREAM_ERROR"
INVALID_TOKEN = "INVALID_TOKEN"
RATE_LIMITED = "RATE_LIMITED"
BAD_REQUEST = "BAD_REQUEST"
NOT_FOUND = "NOT_FOUND"
