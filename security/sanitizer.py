
import re
import math


SAFE_IDENTIFIER = re.compile(
    r"^[a-zA-Z0-9_.:@-]{1,150}$"
)


SECRET_PATTERNS = [

    re.compile(
        r"\b(password|passwd|pwd|token|api[_-]?key|secret)"
        r"\s*[:=]\s*(?:\"[^\"]*\"|'[^']*'|[^\s,;]+)",
        re.IGNORECASE
    ),

    re.compile(
        r"\bBearer\s+[A-Za-z0-9._~+/=-]+",
        re.IGNORECASE
    ),

    re.compile(
        r"\b(?:postgresql|postgres|mysql)://[^\s]+",
        re.IGNORECASE
    )
]


def sanitize_text(value: str) -> str:

    if not isinstance(value, str):
        return "[REDACTED]"

    result = value

    for pattern in SECRET_PATTERNS:

        result = pattern.sub(
            "[REDACTED]",
            result
        )

    result = result.replace("\x00", "")

    return result[:1000]


def safe_identifier(value) -> str:

    if not isinstance(value, str):
        return "unknown"

    if SAFE_IDENTIFIER.fullmatch(value):
        return value

    return "unknown"


def safe_number(value):

    if isinstance(value, bool):
        return None

    if isinstance(value, (int, float)):

        if math.isfinite(value):
            return value

    return None
