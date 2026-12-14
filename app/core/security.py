from datetime import datetime, timedelta, timezone
from os import getenv
from secrets import token_urlsafe

import jwt
from pwdlib import PasswordHash

from app.core.database import PROJECT_DIR

password_hash = PasswordHash.recommended()
TOKEN_HOURS = 12


def load_secret() -> str:
    secret = getenv("BOOKSHOP_JWT_SECRET")
    if secret:
        return secret

    secret_path = PROJECT_DIR / ".jwt-secret"
    try:
        with secret_path.open("x", encoding="utf-8") as file:
            secret = token_urlsafe(48)
            file.write(secret)
            return secret
    except FileExistsError:
        return secret_path.read_text(encoding="utf-8").strip()


def create_access_token(user_id: int, secret: str) -> str:
    expires = datetime.now(timezone.utc) + timedelta(hours=TOKEN_HOURS)
    return jwt.encode({"sub": str(user_id), "exp": expires}, secret, algorithm="HS256")


def get_token_user_id(token: str, secret: str) -> int:
    data = jwt.decode(token, secret, algorithms=["HS256"], options={"require": ["sub", "exp"]})
    return int(data["sub"])
