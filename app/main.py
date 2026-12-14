from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.api.routes import auth, chat
from app.core.database import DATABASE_URL, PROJECT_DIR, make_engine
from app.core.middleware import setup_middleware
from app.core.security import load_secret

FRONTEND = PROJECT_DIR / "frontend"


def create_app(database_url: str = DATABASE_URL, jwt_secret: str | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
        app.state.jwt_secret = jwt_secret or load_secret()
        engine = make_engine(database_url)
        app.state.session_factory = async_sessionmaker(engine, expire_on_commit=False)
        try:
            yield
        finally:
            await engine.dispose()

    app = FastAPI(title="Lofi Book — чат поддержки", lifespan=lifespan)
    app.include_router(auth.router)
    app.include_router(chat.router)
    app.mount("/static", StaticFiles(directory=FRONTEND), name="static")
    setup_middleware(app)

    @app.exception_handler(RequestValidationError)
    async def validation_error(_request: Request, error: RequestValidationError) -> JSONResponse:
        details = [
            {"loc": item["loc"], "msg": item["msg"], "type": item["type"]}
            for item in error.errors()
        ]
        return JSONResponse(status_code=422, content={"detail": details})

    @app.get("/", include_in_schema=False)
    async def index() -> FileResponse:
        return FileResponse(FRONTEND / "index.html")

    return app


app = create_app()
