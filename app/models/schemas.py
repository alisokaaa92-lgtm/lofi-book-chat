from datetime import datetime, timezone
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, Field, StringConstraints, field_serializer


class Credentials(BaseModel):
    username: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=3, max_length=30,
                               pattern=r"^[A-Za-z0-9_]+$")
    ]
    password: str = Field(min_length=8, max_length=72, pattern=r"\S")


class UserOut(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    username: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    username: str


class MessageIn(BaseModel):
    model_config = {"str_strip_whitespace": True}
    session_id: UUID
    text: str = Field(min_length=1, max_length=500)


class DatedOut(BaseModel):
    model_config = {"from_attributes": True}

    created_at: datetime

    @field_serializer("created_at")
    def serialize_date(self, value: datetime) -> str:
        return value.replace(tzinfo=timezone.utc).isoformat()


class SessionOut(DatedOut):
    id: UUID


class MessageOut(DatedOut):
    id: int
    sender: Literal["user", "bot"]
    text: str


class ReplyOut(BaseModel):
    message: MessageOut
    reply: MessageOut
