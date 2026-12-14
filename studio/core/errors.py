"""Errori applicativi indipendenti dal trasporto."""
from enum import StrEnum, auto


class ErrorCode(StrEnum):
    def _generate_next_value_(name, start, count, last_values):
        return name

    ROOT_INVALID = auto()
    ASSET_CHANGED = auto()
    NO_SPEECH = auto()
    MODEL_UNAVAILABLE = auto()
    INTERRUPTED = auto()
    NOT_FOUND = auto()
    TARGET_EXISTS = auto()
    INVALID_INPUT = auto()
    ACCESS_DENIED = auto()
    BUSY = auto()
    INTERNAL = auto()
    TOO_LARGE = auto()


class StudioError(Exception):
    """Il messaggio e i dettagli devono essere adatti alla visualizzazione."""

    def __init__(self, code: ErrorCode, message: str, *, retryable: bool = False,
                 details: dict[str, str] | None = None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.retryable = retryable
        self.details = details
