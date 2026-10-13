"""API copy: the ``message`` of every error code. The dashboard shows its own copy per code; this is the fallback."""

from __future__ import annotations

from enum import StrEnum


class ErrorCode(StrEnum):
    BAD_REQUEST = "bad_request"
    VALIDATION_ERROR = "validation_error"
    UNAUTHENTICATED = "unauthenticated"
    FORBIDDEN = "forbidden"
    NOT_FOUND = "not_found"
    ALREADY_ACKNOWLEDGED = "already_acknowledged"
    NOT_ACKNOWLEDGEABLE = "not_acknowledgeable"
    NOT_SHELVABLE = "not_shelvable"
    ALREADY_SHELVED = "already_shelved"
    SHELF_ENDED = "shelf_ended"
    BATCH_TOO_LARGE = "batch_too_large"
    DEVICE_MISMATCH = "device_mismatch"
    UNKNOWN_TRUCK = "unknown_truck"
    METHOD_NOT_ALLOWED = "method_not_allowed"
    INTERNAL_ERROR = "internal_error"


ERROR_MESSAGE: dict[ErrorCode, str] = {
    ErrorCode.BAD_REQUEST: "The request could not be processed.",
    ErrorCode.VALIDATION_ERROR: "Some fields are missing or invalid.",
    ErrorCode.UNAUTHENTICATED: "Sign in again: the access token is missing or not valid.",
    ErrorCode.FORBIDDEN: "This account may not do that.",
    ErrorCode.NOT_FOUND: "Not found.",
    ErrorCode.ALREADY_ACKNOWLEDGED: "Another supervisor has already acknowledged this alert.",
    ErrorCode.NOT_ACKNOWLEDGEABLE: "This entry is recorded for review and needs no acknowledgement.",
    ErrorCode.NOT_SHELVABLE: "This alarm cannot be shelved: it can mean a person or a truck is in danger.",
    ErrorCode.ALREADY_SHELVED: "This alarm is already shelved for this truck.",
    ErrorCode.SHELF_ENDED: "This shelf has already ended.",
    ErrorCode.BATCH_TOO_LARGE: "Too many events in one request.",
    ErrorCode.DEVICE_MISMATCH: "The event belongs to another device.",
    ErrorCode.UNKNOWN_TRUCK: "The event names a truck this device is not fitted to.",
    ErrorCode.METHOD_NOT_ALLOWED: "This method is not allowed here.",
    ErrorCode.INTERNAL_ERROR: "Something went wrong on the server. Quote the reference to support.",
}

FALSE_ALARM_NOTE_REQUIRED = "Describe what was seen, so the thresholds can be reviewed."
SHELVE_REASON_REQUIRED = "Say why the alarm is shelved, so the next shift knows what to fix."
