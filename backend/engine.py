import asyncio, json, os
from urllib.parse import quote
import httpx
from pydantic import BaseModel, Field, HttpUrl
from typing import Literal
from fastapi import APIRouter, Depends
from auth import current

router = APIRouter(prefix="/api")
labels = {"flash": "DeepSeek-V4.1-Flash", "pro": "DeepSeek-V4-Pro"}
key = os.getenv("API_KEY", "").strip()
defaults = dict(
    base_url=os.getenv("BASE_URL") or "https://api.deepseek.com/v1",
    flash=os.getenv("FLASH_MODEL") or "deepseek-v4-flash",
    pro=os.getenv("PRO_MODEL") or "deepseek-v4-pro",
)


@router.get("/config")
def config(user=Depends(current)):
    return {**defaults, "configured": bool(key)}


class Query(BaseModel):
    session_id: int | None = None
    retry: int | None = None
    question: str = Field(default="", max_length=8000)
    model: Literal["flash", "pro"] = "flash"
    think: bool = False
    search: bool = False
    api_key: str | None = None
    base_url: HttpUrl | None = None
    flash: str = ""
    pro: str = ""


def sources(question):
    q = quote(question[:80])
    return [
        dict(title=f"{question[:36]} · {topic}", site=site, summary=desc, url=url + q)
        for topic, site, desc, url in [
            (
                "概念与背景",
                "维基百科",
                "查找相关词条，核对术语定义与背景。",
                "https://zh.wikipedia.org/wiki/Special:Search?search=",
            ),
            (
                "论文与证据",
                "Google 学术",
                "按关键词查找研究，关注日期、样本与适用范围。",
                "https://scholar.google.com/scholar?q=",
            ),
        ]
    ]


async def chunks(kind, value):
    for i in range(0, len(value), 8):
        await asyncio.sleep(0.035)
        yield kind, value[i : i + 8]


async def answer(data, context, refs):
    question = context[-1]["content"]
    token = key if data.api_key is None else data.api_key.strip()
    if token:
        # Server credentials must stay on the configured endpoint.
        base = (
            defaults["base_url"]
            if data.api_key is None
            else str(data.base_url or defaults["base_url"])
        )
        model = getattr(data, data.model).strip() or defaults[data.model]
        if refs:
            context.insert(
                0,
                dict(
                    role="system",
                    content="以下仅为模拟检索入口，未实际检索。请说明限制并引用 [1] [2]："
                    + json.dumps(refs, ensure_ascii=False),
                ),
            )
        payload = dict(
            model=model,
            messages=context,
            stream=True,
            thinking={"type": "enabled" if data.think else "disabled"},
        )
        async with httpx.AsyncClient(timeout=90) as client:
            async with client.stream(
                "POST",
                base.rstrip("/") + "/chat/completions",
                headers={"Authorization": "Bearer " + token},
                json=payload,
            ) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if not line.startswith("data:"):
                        continue
                    raw = line[5:].strip()
                    if raw == "[DONE]":
                        return
                    if not raw:
                        continue
                    choices = json.loads(raw).get("choices")
                    if not choices:
                        continue
                    delta = choices[0].get("delta", {})
                    if data.think and delta.get("reasoning_content"):
                        yield "thinking", delta["reasoning_content"]
                    if delta.get("content"):
                        yield "content", delta["content"]
        return
    topic = question[:68].replace("\n", " ")
    if data.think:
        steps = (
            f"1. 明确问题「{topic}」的目标和边界。\n2. 区分可验证事实和假设。\n3. "
            + ("列出可供核查的资料入口。" if refs else "给出可操作的验证步骤。")
        )
        async for frame in chunks("thinking", steps):
            yield frame
    cite = (
        "\n\n可从百科核对定义 [1]，再查找实证研究 [2]。以上为模拟检索入口。"
        if refs
        else ""
    )
    if data.model == "flash":
        text = f"**{topic}**\n\n- 明确目标，先选一个小例子。\n- 对照预期检查结果，再扩展到复杂情况。"
    else:
        text = f"""## 问题分析

围绕「{topic}」，建议先建立**可验证的目标**，再逐步扩大范围。

### 分步验证

1. 写下预期结果和判断标准。
2. 用一个具体例子验证假设，记录偏差。

| 场景 | 验证重点 |
| --- | --- |
| 常规输入 | 是否符合预期 |
| 边界输入 | 能否稳定处理 |

### 示例

```python
def verify(actual, expected):
    assert actual == expected
```

- 保留失败样例以便复查。
- 一次只改变一个条件，便于定位差异。"""
    async for frame in chunks("content", text + cite):
        yield frame
