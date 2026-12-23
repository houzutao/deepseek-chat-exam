import json, pytest
from test_sessions import client


@pytest.fixture(scope="module")
def c():
    return client("stream")


def send(c, **args):
    r = c.post("/api/chat", json=args)
    assert r.headers["content-type"].startswith("text/event-stream")
    return [
        (block.splitlines()[0][7:], json.loads(block.splitlines()[1][6:]))
        for block in r.text.strip().split("\n\n")
    ]


@pytest.mark.parametrize("model", ["flash", "pro"])
@pytest.mark.parametrize("think", [False, True])
@pytest.mark.parametrize("search", [False, True])
def test_stream(c, model, think, search):
    frames = send(
        c, question="如何学习 Python", model=model, think=think, search=search
    )
    kinds = [k for k, v in frames]
    assert list(dict.fromkeys(kinds)) == ["session"] + ["search"] * search + [
        "thinking"
    ] * think + ["content", "done"]
    assert kinds.count("content") > 1
    sid = frames[0][1]
    path = f"/api/sessions/{sid}/messages"
    question, m = c.get(path).json()
    assert question["content"] == "如何学习 Python"
    assert bool(m["thinking"]) == think and bool(m["sources"]) == search
    assert ("[2]" in m["content"]) == search
    assert ("~~~" in m["content"] or "```" in m["content"]) == (model == "pro")
    assert m["model"] == (
        "DeepSeek-V4-Pro" if model == "pro" else "DeepSeek-V4.1-Flash"
    )
    assert send(c, session_id=sid, retry=m["id"])[-1] == ("done", m["id"])
    assert len(c.get(path).json()) == 2


def test_provider(c, monkeypatch):
    import httpx
    from contextlib import asynccontextmanager

    @asynccontextmanager
    async def fake(self, method, url, **kwargs):
        assert url == "https://example.org/v1/chat/completions"
        assert kwargs["json"]["model"] == "demo"
        yield httpx.Response(
            200,
            request=httpx.Request(method, url),
            text='data: {"choices":[{"delta":{"reasoning_content":"analysis","content":"result"}}]}\n\ndata: [DONE]\n',
        )

    monkeypatch.setattr(httpx.AsyncClient, "stream", fake)
    frames = send(
        c,
        api_key="test",
        base_url="https://example.org/v1",
        flash="demo",
        question="hi",
        think=True,
    )
    assert frames[1:3] == [("thinking", "analysis"), ("content", "result")]
