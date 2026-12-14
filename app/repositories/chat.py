from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.chat import ChatSession, Message


async def create_session(session: AsyncSession, user_id: int) -> ChatSession:
    chat = ChatSession(user_id=user_id)
    session.add(chat)
    await session.commit()
    return chat


async def get_latest_session(session: AsyncSession, user_id: int) -> ChatSession | None:
    query = select(ChatSession).where(ChatSession.user_id == user_id)
    query = query.order_by(ChatSession.created_at.desc(), ChatSession.id).limit(1)
    result = await session.execute(query)
    return result.scalar_one_or_none()


async def get_user_session(
    session: AsyncSession, session_id: UUID, user_id: int
) -> ChatSession | None:
    query = select(ChatSession).where(ChatSession.id == session_id, ChatSession.user_id == user_id)
    result = await session.execute(query)
    return result.scalar_one_or_none()


async def save_messages(
    session: AsyncSession, session_id: UUID, text: str, answer: str
) -> tuple[Message, Message]:
    user_message = Message(session_id=session_id, sender="user", text=text)
    bot_message = Message(session_id=session_id, sender="bot", text=answer)
    session.add_all([user_message, bot_message])
    await session.commit()
    return user_message, bot_message


async def get_history(session: AsyncSession, session_id: UUID) -> list[Message]:
    query = select(Message).where(Message.session_id == session_id).order_by(Message.id)
    result = await session.scalars(query)
    return list(result.all())


async def clear_history(session: AsyncSession, session_id: UUID) -> None:
    await session.execute(delete(Message).where(Message.session_id == session_id))
    await session.commit()
