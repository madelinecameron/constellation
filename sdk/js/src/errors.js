class ExecutionError extends Error {
    constructor(code, message, retryable = false) {
        super(`${code}: ${message}`);
        this.code = code;
        this.errorMessage = message;
        this.retryable = retryable;
    }
}

const ErrorCodes = {
    UPSTREAM_ERROR: 'UPSTREAM_ERROR',
    INVALID_TOKEN: 'INVALID_TOKEN',
    RATE_LIMITED: 'RATE_LIMITED',
    BAD_REQUEST: 'BAD_REQUEST',
    NOT_FOUND: 'NOT_FOUND',
};

module.exports = { ExecutionError, ErrorCodes };
