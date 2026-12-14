from fastapi import APIRouter, HTTPException, Request
from sqlalchemy.exc import IntegrityError

from app.api.deps import SessionDep
from app.core.security import create_access_token
from app.models.schemas import Credentials, TokenOut, UserOut
from app.repositories.users import authenticate, create_user

router = APIRouter(prefix="/auth", tags=["Аккаунт"])


@router.post("/register", status_code=201, summary="Создать аккаунт")
async def register(data: Credentials, session: SessionDep) -> UserOut:
    username = data.username.lower()
    try:
        user = await create_user(session, username, data.password)
    except IntegrityError:
        await session.rollback()
        raise HTTPException(status_code=409, detail="Это имя пользователя уже занято.") from None
    return UserOut.model_validate(user)


@router.post("/login", summary="Войти и получить JWT")
async def login(data: Credentials, request: Request, session: SessionDep) -> TokenOut:
    user = await authenticate(session, data.username.lower(), data.password)
    if user is None:
        raise HTTPException(status_code=401, detail="Неверное имя пользователя или пароль.")
    token = create_access_token(user.id, request.app.state.jwt_secret)
    return TokenOut(access_token=token, username=user.username)
