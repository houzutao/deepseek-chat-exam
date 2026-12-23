from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from auth import current
from db import Chat, Message, database, User

router = APIRouter(prefix="/api/sessions")


class Title(BaseModel):
    title: str = Field(default="新会话", min_length=1, max_length=100, pattern=r"\S")


def owned(sid: int, user: User = Depends(current), db: Session = Depends(database)):
    chat = db.get(Chat, sid)
    if not chat or chat.user_id != user.id:
        raise HTTPException(404, "会话不存在")
    return chat


@router.get("")
def sessions(user: User = Depends(current), db: Session = Depends(database)):
    return db.scalars(
        select(Chat).filter_by(user_id=user.id).order_by(Chat.id.desc())
    ).all()


@router.post("")
def create(data: Title, user: User = Depends(current), db: Session = Depends(database)):
    chat = Chat(title=data.title, user_id=user.id)
    db.add(chat)
    db.commit()
    return chat


@router.patch("/{sid}")
def rename(data: Title, chat: Chat = Depends(owned), db: Session = Depends(database)):
    chat.title = data.title
    db.commit()
    return chat


@router.delete("/{sid}")
def delete(chat: Chat = Depends(owned), db: Session = Depends(database)):
    db.delete(chat)
    db.commit()
    return {"ok": True}


def history(db, sid):
    return db.scalars(
        select(Message).filter_by(session_id=sid).order_by(Message.id)
    ).all()


@router.get("/{sid}/messages")
def messages(chat: Chat = Depends(owned), db: Session = Depends(database)):
    return history(db, chat.id)
