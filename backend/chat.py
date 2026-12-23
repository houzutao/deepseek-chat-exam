import json
from fastapi import Depends, HTTPException
from fastapi.responses import StreamingResponse
from engine import router, answer, labels, Query, sources
from sessions import owned, history
from auth import current
from db import Chat, Message, database


def event(kind, value):
    return f"event: {kind}\ndata: {json.dumps(value, ensure_ascii=False)}\n\n"


@router.post("/chat")
def chat(data: Query, user=Depends(current), db=Depends(database)):
    room = owned(data.session_id, user, db) if data.session_id is not None else None
    rows = history(db, room.id) if room else []
    target = None
    if data.retry is not None:
        index = next(
            (
                i
                for i, m in enumerate(rows)
                if m.id == data.retry and m.role == "assistant"
            ),
            None,
        )
        if not index:
            raise HTTPException(404, "回复不存在")
        target = rows[index]
        rows = rows[:index]
        question = rows[-1].content
    else:
        question = data.question.strip()
        if not question:
            raise HTTPException(422, "请输入问题")
    if not room:
        room = Chat(user_id=user.id, title=question[:24])
        db.add(room)
        db.commit()
    elif not rows and room.title == "新会话":
        room.title = question[:24]
        db.commit()
    context = [dict(role=m.role, content=m.content) for m in rows]
    if not target:
        context.append(dict(role="user", content=question))
    refs = sources(question) if data.search else []
    sid = room.id
    db.commit()

    async def stream():
        yield event("session", sid)
        if refs:
            yield event("search", refs)
        result = {"thinking": "", "content": ""}
        try:
            async for kind, part in answer(data, context, refs):
                result[kind] += part
                yield event(kind, part)
            if not result["content"]:
                raise ValueError()
            if not target:
                db.add(Message(session_id=sid, role="user", content=question))
            reply = target or Message(session_id=sid, role="assistant")
            reply.model = labels[data.model]
            reply.sources = refs
            reply.content = result["content"]
            reply.thinking = result["thinking"]
            db.add(reply)
            db.commit()
        except Exception:
            db.rollback()
            yield event("error", "生成或保存失败，请检查接口地址、模型名和密钥后重试")
            return
        yield event("done", reply.id)

    return StreamingResponse(
        stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
