from uuid import UUID

from fastapi import APIRouter, HTTPException, Response

from app.api.deps import CurrentUser, SessionDep
from app.models.schemas import MessageIn, MessageOut, ReplyOut, SessionOut
from app.repositories import chat
from app.services.bot import get_reply

router = APIRouter(prefix="/chat", tags=["Чат"])


async def check_owner(session_id: UUID, session: SessionDep, user: CurrentUser) -> None:
    chat_session = await chat.get_user_session(session, session_id, user.id)
    if chat_session is None:
        raise HTTPException(status_code=404, detail="Диалог не найден.")


@router.post("/session", status_code=201, summary="Создать диалог")
async def new_session(session: SessionDep, user: CurrentUser) -> SessionOut:
    saved_chat = await chat.create_session(session, user.id)
    return SessionOut.model_validate(saved_chat)


@router.get("/session", summary="Открыть последний диалог")
async def latest_session(session: SessionDep, user: CurrentUser) -> SessionOut:
    saved_chat = await chat.get_latest_session(session, user.id)
    if saved_chat is None:
        raise HTTPException(status_code=404, detail="Диалог не найден.")
    return SessionOut.model_validate(saved_chat)


@router.post("/message", summary="Отправить сообщение и сохранить ответ")
async def send_message(data: MessageIn, session: SessionDep, user: CurrentUser) -> ReplyOut:
    await check_owner(data.session_id, session, user)
    answer = get_reply(data.text)
    message, reply = await chat.save_messages(session, data.session_id, data.text, answer)
    return ReplyOut(message=MessageOut.model_validate(message), reply=MessageOut.model_validate(reply))


@router.get("/history/{session_id}", summary="Открыть историю")
async def history(session_id: UUID, session: SessionDep, user: CurrentUser) -> list[MessageOut]:
    await check_owner(session_id, session, user)
    messages = await chat.get_history(session, session_id)
    return [MessageOut.model_validate(message) for message in messages]


@router.delete("/history/{session_id}", status_code=204, summary="Очистить историю")
async def delete_history(session_id: UUID, session: SessionDep, user: CurrentUser) -> Response:
    await check_owner(session_id, session, user)
    await chat.clear_history(session, session_id)
    return Response(status_code=204)
