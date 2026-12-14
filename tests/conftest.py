from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient

from app.core.database import PROJECT_DIR
from app.main import create_app


@pytest.fixture
def database_path(tmp_path: Path) -> Path:
    return tmp_path / "test_chat.db"


@pytest.fixture
def client(database_path: Path) -> Iterator[TestClient]:
    database_url = f"sqlite+aiosqlite:///{database_path.as_posix()}"
    config = Config(str(PROJECT_DIR / "alembic.ini"))
    config.attributes["database_url"] = database_url
    command.upgrade(config, "head")

    test_app = create_app(database_url=database_url, jwt_secret="bookshop-testing-key-only123456789")
    with TestClient(test_app) as test_client:
        yield test_client


@pytest.fixture
def auth_headers(client: TestClient) -> dict[str, str]:
    credentials = {"username": "reader", "password": "reading123"}
    assert client.post("/auth/register", json=credentials).status_code == 201
    result = client.post("/auth/login", json=credentials)
    assert result.status_code == 200
    return {"Authorization": f"Bearer {result.json()['access_token']}"}


@pytest.fixture
def chat_id(client: TestClient, auth_headers: dict[str, str]) -> str:
    result = client.post("/chat/session", headers=auth_headers)
    assert result.status_code == 201
    return result.json()["id"]
