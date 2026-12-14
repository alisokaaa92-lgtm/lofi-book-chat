from logging import getLogger
from time import perf_counter

from fastapi import FastAPI, Request, Response
from starlette.middleware.base import RequestResponseEndpoint

logger = getLogger("uvicorn.error")


def setup_middleware(app: FastAPI) -> None:
    @app.middleware("http")
    async def log_request(request: Request, call_next: RequestResponseEndpoint) -> Response:
        started = perf_counter()
        try:
            response = await call_next(request)
        except Exception:
            logger.exception("%s %s — ошибка сервера", request.method, request.url.path)
            raise

        elapsed = (perf_counter() - started) * 1000
        log = logger.warning if response.status_code >= 400 else logger.info
        log("%s %s — %s, %.2f мс", request.method, request.url.path, response.status_code, elapsed)
        response.headers["X-Process-Time-ms"] = f"{elapsed:.2f}"
        return response
