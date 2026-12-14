from datetime import datetime
from pathlib import Path
from sqlite3 import connect
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient


def test_create_session(client: TestClient, auth_headers: dict[str, str]) -> None:
    assert client.get("/chat/session", headers=auth_headers).status_code == 404

    result = client.post("/chat/session", headers=auth_headers)
    assert result.status_code == 201
    data = result.json()
    assert str(UUID(data["id"])) == data["id"]
    assert datetime.fromisoformat(data["created_at"]).utcoffset().total_seconds() == 0
    assert client.get("/chat/session", headers=auth_headers).json() == data


def test_send_message_and_save_pair(
    client: TestClient, auth_headers: dict[str, str], chat_id: str, database_path: Path
) -> None:
    result = client.post(
        "/chat/message", json={"session_id": chat_id, "text": "  Как работает доставка?  "},
        headers=auth_headers,
    )
    assert result.status_code == 200
    answer = result.json()
    assert answer["message"]["text"] == "Как работает доставка?"
    assert "2–5 рабочих дней" in answer["reply"]["text"]

    with connect(database_path) as db:
        rows = db.execute(
            "SELECT sender, text FROM messages WHERE session_id = ? ORDER BY id",
            (UUID(chat_id).hex,),
        ).fetchall()
    assert rows == [("user", answer["message"]["text"]), ("bot", answer["reply"]["text"])]


def test_history_includes_messages_in_order(
    client: TestClient, auth_headers: dict[str, str], chat_id: str
) -> None:
    path = f"/chat/history/{chat_id}"
    assert client.get(path, headers=auth_headers).json() == []
    expected = []
    for question in ("Как оплатить?", "Какая сегодня погода?"):
        result = client.post(
            "/chat/message", json={"session_id": chat_id, "text": question}, headers=auth_headers
        )
        assert result.status_code == 200
        expected.extend([result.json()["message"], result.json()["reply"]])

    result = client.get(path, headers=auth_headers)
    assert result.status_code == 200
    assert result.json() == expected
    assert "пока не знаю ответа" in expected[-1]["text"]


def test_only_owner_can_use_session(client: TestClient, chat_id: str) -> None:
    credentials = {"username": "second_reader", "password": "second123"}
    assert client.post("/auth/register", json=credentials).status_code == 201
    token = client.post("/auth/login", json=credentials).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    path = f"/chat/history/{chat_id}"

    assert client.get(path).status_code == 401
    assert client.get(path, headers={"Authorization": "Bearer invalid"}).status_code == 401
    assert client.get(path, headers=headers).status_code == 404
    assert client.delete(path, headers=headers).status_code == 404
    result = client.post(
        "/chat/message", json={"session_id": chat_id, "text": "Доставка"}, headers=headers
    )
    assert result.status_code == 404


@pytest.mark.parametrize("text", ["", "  \t ", "а" * 501])
def test_bad_message_text(
    client: TestClient, auth_headers: dict[str, str], chat_id: str, text: str
) -> None:
    result = client.post(
        "/chat/message", json={"session_id": chat_id, "text": text}, headers=auth_headers
    )
    assert result.status_code == 422
    assert client.get(f"/chat/history/{chat_id}", headers=auth_headers).json() == []


def test_bad_and_missing_session(client: TestClient, auth_headers: dict[str, str]) -> None:
    assert client.get("/chat/history/123", headers=auth_headers).status_code == 422
    assert client.get(f"/chat/history/{uuid4()}", headers=auth_headers).status_code == 404
    result = client.post(
        "/chat/message", json={"session_id": "123", "text": "Привет"}, headers=auth_headers
    )
    assert result.status_code == 422


def test_clear_chat(client: TestClient, auth_headers: dict[str, str], chat_id: str) -> None:
    data = {"session_id": chat_id, "text": "Есть ли книга?"}
    assert client.post("/chat/message", json=data, headers=auth_headers).status_code == 200

    path = f"/chat/history/{chat_id}"
    assert client.delete(path, headers=auth_headers).status_code == 204
    assert client.get(path, headers=auth_headers).json() == []
    assert client.post("/chat/message", json=data, headers=auth_headers).status_code == 200


def test_register_and_login(client: TestClient, database_path: Path) -> None:
    credentials = {"username": "MyReader", "password": "bookshop123"}
    result = client.post("/auth/register", json=credentials)
    assert result.status_code == 201
    assert result.json() == {"id": 1, "username": "myreader"}

    with connect(database_path) as db:
        hashed = db.execute("SELECT password_hash FROM users WHERE id = 1").fetchone()[0]
    assert hashed.startswith("$argon2")
    assert credentials["password"] not in hashed

    invalid = {"username": "myreader", "password": "short"}
    denied = client.post("/auth/register", json=invalid)
    assert denied.status_code == 422
    assert "input" not in denied.json()["detail"][0]
    assert client.post("/auth/register", json=credentials).status_code == 409
    wrong = {"username": "myreader", "password": "incorrect123"}
    assert client.post("/auth/login", json=wrong).status_code == 401
    assert client.post("/auth/login", json=credentials).json()["token_type"] == "bearer"
