"""Small, testable helpers for the web UI backend."""

TOOL_LABELS = {
    "course_schedule": "Checked class schedule",
    "define_term": "Looked up a term",
    "study_hours": "Calculated study hours",
}
DEFAULT_TOOL_LABEL = "Used a helper tool"

ERROR_MESSAGES = {
    "invalid_key": (
        "The API key looks invalid. Check the key in your .env file and "
        "restart the app."
    ),
    "model_not_found": (
        "The model name was not found. Check MODEL_NAME in your .env file."
    ),
    "rate_limit": (
        "The AI service is busy right now (rate limit). Wait a few seconds "
        "and try again."
    ),
    "network": (
        "I cannot reach the AI service. Check your internet connection and "
        "try again."
    ),
    "generic": (
        "Something went wrong while getting the answer. Try again. If it "
        "keeps failing, restart the app."
    ),
    "plan_failure": (
        "I could not make a plan from that request. Try naming the topics "
        "and hours per topic."
    ),
}
RETRYABLE_ERRORS = {"rate_limit", "network", "generic"}

INVALID_KEY_PHRASES = (
    "invalid api key",
    "api key not valid",
    "api_key_invalid",
    "incorrect api key",
    "authentication",
)
MODEL_NOT_FOUND_PHRASES = ("not found", "does not exist", "is not found")
RATE_LIMIT_PHRASES = (
    "429",
    "rate limit",
    "quota",
    "resource exhausted",
    "too many requests",
)
NETWORK_PHRASES = (
    "connection",
    "timeout",
    "timed out",
    "getaddrinfo",
    "dns",
    "network",
    "unreachable",
    "failed to establish",
)


def tool_label(name):
    """Return the friendly chip label for a tool name."""
    return TOOL_LABELS.get(name, DEFAULT_TOOL_LABEL)


def format_hours(value):
    """Show a number with up to 2 decimals and no trailing zeros."""
    text = f"{float(value):.2f}".rstrip("0").rstrip(".")
    return "0" if text in {"", "-0"} else text


def _status_code(exc):
    """Best-effort HTTP status code from an exception, or None."""
    candidates = []
    for attr in ("status_code", "code", "status"):
        value = getattr(exc, attr, None)
        if value is not None:
            candidates.append(value)
    response = getattr(exc, "response", None)
    if response is not None:
        candidates.append(getattr(response, "status_code", None))
    for value in candidates:
        if isinstance(value, bool):
            continue
        if isinstance(value, int):
            return value
        try:
            return int(str(value))
        except (TypeError, ValueError):
            continue
    return None


def _is_network_exception(exc):
    if isinstance(exc, (ConnectionError, TimeoutError)):
        return True
    name = type(exc).__name__.lower()
    return "connect" in name or "timeout" in name


def classify_error(exc):
    """Map a model-call exception to a fixed error class.

    Classes: invalid_key, model_not_found, rate_limit, network, generic.
    Priority order: invalid_key, model_not_found, rate_limit, network, generic.
    """
    status = _status_code(exc)
    text = str(exc).lower()

    if status in (401, 403) or any(p in text for p in INVALID_KEY_PHRASES):
        return "invalid_key"
    if status == 404 or (
        "model" in text and any(p in text for p in MODEL_NOT_FOUND_PHRASES)
    ):
        return "model_not_found"
    if status == 429 or any(p in text for p in RATE_LIMIT_PHRASES):
        return "rate_limit"
    if _is_network_exception(exc) or any(p in text for p in NETWORK_PHRASES):
        return "network"
    return "generic"
