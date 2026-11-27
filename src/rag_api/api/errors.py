"""Egységes hibaválasz: RFC 9457 Problem Details + `code` hibakód.

Minden hiba `application/problem+json` tartalomtípussal, `title`, `status`,
`code` mezőkkel válaszol; a `code` rövid, angol, gépileg kezelhető azonosító.
A szivárgásvédelem az OWASP Improper Error Handling irányelve szerint:
a kivétel részletei a szerver-oldali naplóba mennek, a kliens generikus
üzenetet kap.
"""

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from rag_api.rag.pipeline import (
    ModelCallError,
    ModelTimeoutError,
    NoRelevantDocuments,
)

logger = logging.getLogger(__name__)


def problem(
    *, title: str, status: int, code: str, errors: list[dict] | None = None
) -> JSONResponse:
    """RFC 9457 hibaobjektum: `title`, `status`, `code` (+ opcionális `errors`).

    Az RFC extension mezőket enged — a `code` az, az `errors` a validációs
    mezőhibákat viszi (mezőnév + rövid ok).
    """
    content: dict = {"title": title, "status": status, "code": code}
    if errors:
        content["errors"] = errors
    return JSONResponse(
        status_code=status, content=content, media_type="application/problem+json"
    )


def _validation_errors(exc: RequestValidationError) -> list[dict]:
    result = []
    for item in exc.errors():
        field = ".".join(str(part) for part in item.get("loc", []) if part != "body")
        result.append({"field": field or "body", "reason": item.get("msg", "")})
    return result


# A FastAPI/Starlette saját HTTP-hibái (pl. hibásan formázott JSON-törzs,
# ismeretlen útvonal) is problem+json formátumban mennek ki.
_HTTP_TITLES = {
    400: "Bad request",
    404: "Not found",
    405: "Method not allowed",
}
_HTTP_CODES = {
    400: "bad_request",
    404: "not_found",
    405: "method_not_allowed",
}


def register_error_handlers(app: FastAPI) -> None:
    """A tartomány- és validációs hibák leképezése egységes problem+jsonra."""

    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(request: Request, exc: StarletteHTTPException):
        status = exc.status_code
        return problem(
            title=_HTTP_TITLES.get(status, "HTTP error"),
            status=status,
            code=_HTTP_CODES.get(status, f"http_{status}"),
        )

    @app.exception_handler(RequestValidationError)
    async def validation_handler(request: Request, exc: RequestValidationError):
        return problem(
            title="Validation error",
            status=422,
            code="validation_error",
            errors=_validation_errors(exc),
        )

    @app.exception_handler(NoRelevantDocuments)
    async def no_relevant_handler(request: Request, exc: NoRelevantDocuments):
        logger.info("Nincs releváns találat: %s", exc)
        return problem(
            title="No relevant documents",
            status=404,
            code="no_relevant_documents",
        )

    @app.exception_handler(ModelCallError)
    async def model_error_handler(request: Request, exc: ModelCallError):
        # A szolgáltatói hiba részletei a logba; a kliens csak a kódot látja.
        logger.error("Modellhívási hiba: %s", exc)
        return problem(
            title="Model upstream error",
            status=502,
            code="model_upstream_error",
        )

    @app.exception_handler(ModelTimeoutError)
    async def model_timeout_handler(request: Request, exc: ModelTimeoutError):
        logger.error("Modellhívás időtúllépés: %s", exc)
        return problem(
            title="Model timeout",
            status=504,
            code="model_timeout",
        )

    @app.exception_handler(Exception)
    async def unexpected_handler(request: Request, exc: Exception):
        # Catch-all: teljes verem a logba, generikus üzenet a kliensnek.
        logger.exception("Váratlan hiba a kérés feldolgozása közben")
        return problem(
            title="Internal error",
            status=500,
            code="internal_error",
        )
