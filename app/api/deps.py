from collections.abc import AsyncIterator
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_token_user_id
from app.models.chat import User

bearer = HTTPBearer(auto_error=False)


async def get_session(request: Request) -> AsyncIterator[AsyncSession]:
    async with request.app.state.session_factory() as session:
        yield session


SessionDep = Annotated[AsyncSession, Depends(get_session)]


async def get_current_user(
    request: Request,
    session: SessionDep,
    auth: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> User:
    error = HTTPException(
        status_code=401,
        detail="Войдите в аккаунт, чтобы открыть чат.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if auth is None:
        raise error

    try:
        user_id = get_token_user_id(auth.credentials, request.app.state.jwt_secret)
    except (jwt.InvalidTokenError, ValueError):
        raise error from None

    user = await session.get(User, user_id)
    if user is None:
        raise error
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
