from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.core.security import password_hash
from app.models.chat import User


async def get_user_by_username(session: AsyncSession, username: str) -> User | None:
    statement = select(User).where(User.username == username)
    result = await session.execute(statement)
    return result.scalar_one_or_none()


async def authenticate(session: AsyncSession, username: str, password: str) -> User | None:
    user = await get_user_by_username(session, username)
    if user is None:
        return None
    if not await run_in_threadpool(password_hash.verify, password, user.password_hash):
        return None
    return user


async def create_user(session: AsyncSession, username: str, password: str) -> User:
    hashed = await run_in_threadpool(password_hash.hash, password)
    user = User(username=username, password_hash=hashed)
    session.add(user)
    await session.commit()
    return user
