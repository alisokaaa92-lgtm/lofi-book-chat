from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String, Uuid
from sqlalchemy.orm import mapped_column, relationship

from app.models import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(Base):
    __tablename__ = "users"
    id = mapped_column(Integer, primary_key=True)
    username = mapped_column(String(30), unique=True, nullable=False)
    password_hash = mapped_column(String(255), nullable=False)
    sessions = relationship("ChatSession", back_populates="user")


class ChatSession(Base):
    __tablename__ = "chat_sessions"
    id = mapped_column(Uuid, primary_key=True, default=uuid4)
    user_id = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    created_at = mapped_column(DateTime, default=utc_now, nullable=False)
    user = relationship("User", back_populates="sessions")
    messages = relationship("Message", back_populates="session")


class Message(Base):
    __tablename__ = "messages"
    __table_args__ = (CheckConstraint("sender IN ('user', 'bot')", name="ck_messages_sender"),)
    id = mapped_column(Integer, primary_key=True)
    session_id = mapped_column(ForeignKey("chat_sessions.id", ondelete="CASCADE"), index=True, nullable=False)
    sender = mapped_column(String(4), nullable=False)
    text = mapped_column(String(500), nullable=False)
    created_at = mapped_column(DateTime, default=utc_now, nullable=False)
    session = relationship("ChatSession", back_populates="messages")
