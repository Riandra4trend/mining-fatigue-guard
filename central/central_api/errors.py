"""Typed errors and the one place exceptions become responses: ``{"error": {code, message, details, request_id}}``.

A client never receives exception text, SQL or stack traces; the cause is logged under the request id.
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from guard_contracts.logs import REQUEST_ID

from .messages import ERROR_MESSAGE, ErrorCode

log = logging.getLogger(__name__)

HTTP_STATUS_CODE = {
    400: ErrorCode.BAD_REQUEST,
    401: ErrorCode.UNAUTHENTICATED,
    403: ErrorCode.FORBIDDEN,
    404: ErrorCode.NOT_FOUND,
    405: ErrorCode.METHOD_NOT_ALLOWED,
    413: ErrorCode.BATCH_TOO_LARGE,
}


class AppError(Exception):
    status_code = 400
    code = ErrorCode.BAD_REQUEST

    def __init__(self, details: Any = None) -> None:
        super().__init__(self.code.value)
        self.details = details


class UnauthenticatedError(AppError):
    status_code = 401
    code = ErrorCode.UNAUTHENTICATED


class NotFoundError(AppError):
    status_code = 404
    code = ErrorCode.NOT_FOUND


class AlreadyAcknowledgedError(AppError):
    status_code = 409
    code = ErrorCode.ALREADY_ACKNOWLEDGED


class NotAcknowledgeableError(AppError):
    status_code = 409
    code = ErrorCode.NOT_ACKNOWLEDGEABLE


class NotShelvableError(AppError):
    status_code = 409
    code = ErrorCode.NOT_SHELVABLE


class AlreadyShelvedError(AppError):
    status_code = 409
    code = ErrorCode.ALREADY_SHELVED


class ShelfEndedError(AppError):
    status_code = 409
    code = ErrorCode.SHELF_ENDED


class BatchTooLargeError(AppError):
    status_code = 413
    code = ErrorCode.BATCH_TOO_LARGE


def envelope(status: int, code: ErrorCode, details: Any = None, headers: dict[str, str] | None = None) -> JSONResponse:
    body = {
        "error": {
            "code": code.value,
            "message": ERROR_MESSAGE[code],
            "details": details,
            "request_id": REQUEST_ID.get(),
        }
    }
    return JSONResponse(body, status_code=status, headers=headers)


def _field_errors(error: RequestValidationError) -> list[dict[str, str]]:
    return [{"loc": ".".join(str(part) for part in item["loc"]), "msg": str(item["msg"])} for item in error.errors()]


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def app_error(_request: Request, error: AppError) -> JSONResponse:
        headers = {"WWW-Authenticate": "Bearer"} if isinstance(error, UnauthenticatedError) else None
        return envelope(error.status_code, error.code, error.details, headers)

    @app.exception_handler(RequestValidationError)
    async def validation_error(_request: Request, error: RequestValidationError) -> JSONResponse:
        return envelope(422, ErrorCode.VALIDATION_ERROR, _field_errors(error))

    @app.exception_handler(StarletteHTTPException)
    async def http_error(_request: Request, error: StarletteHTTPException) -> JSONResponse:
        return envelope(error.status_code, HTTP_STATUS_CODE.get(error.status_code, ErrorCode.BAD_REQUEST))

    @app.exception_handler(Exception)
    async def unexpected(_request: Request, error: Exception) -> JSONResponse:
        log.error("unhandled error", exc_info=error)
        return envelope(500, ErrorCode.INTERNAL_ERROR)
