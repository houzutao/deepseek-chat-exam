import Markdown from "react-markdown";
import gfm from "remark-gfm";
import { request } from "./api";
const labels = { flash: "DeepSeek-V4.1-Flash", pro: "DeepSeek-V4-Pro" };
import { useState, useEffect } from "react";
import { api } from "./api";
type Chat = { id: number; title: string };
type Message = {
  id: number;
  role: string;
  content: string;
  thinking: string;
  sources: Source[];
  model: string;
};
type Source = { title: string; site: string; summary: string; url: string };
export default function Room() {
  const [list, setList] = useState<Chat[]>([]);
  const [sid, select] = useState<number>();
  const [messages, show] = useState<Message[]>([]);
  const [error, fail] = useState("");
  const [busy, lock] = useState(false);
  async function run(task: () => Promise<void>) {
    lock(true);
    fail("");
    try {
      await task();
    } catch (e) {
      fail(String(e));
    } finally {
      lock(false);
    }
  }
  async function refresh(id?: number) {
    const chats: Chat[] = await api("sessions");
    setList(chats);
    const next = id ?? chats[0]?.id;
    show(next ? await api("sessions/" + next + "/messages") : []);
    select(next);
  }
  useEffect(() => {
    run(() => refresh());
  }, []);
  const [settings, configure] = useState({
    base_url: "",
    flash: "",
    pro: "",
    configured: false,
  });
  const [key, setKey] = useState<string | null>(null);
  const [model, choose] = useState<keyof typeof labels>("flash");
  const [think, setThink] = useState(false);
  const [search, setSearch] = useState(false);
  const [text, edit] = useState("");
  const [copied, copy] = useState<number>();
  useEffect(() => {
    api("config")
      .then(configure)
      .catch((e) => fail(String(e)));
  }, []);
  async function send(retry?: number) {
    copy(undefined);
    const r = await request("chat", "POST", {
      ...settings,
      base_url: settings.base_url || null,
      api_key: key,
      model,
      think,
      search,
      session_id: sid,
      question: text,
      retry,
    });
    const answer: Message = {
      id: -1,
      role: "assistant",
      content: "",
      thinking: "",
      model: labels[model],
      sources: [],
    };
    const pending = retry
      ? messages.map((m) => (m.id === retry ? answer : m))
      : [
          ...messages,
          { ...answer, id: -2, role: "user", content: text },
          answer,
        ];
    let id = sid,
      buffer = "",
      done = false;
    const reader = r.body!.pipeThrough(new TextDecoderStream()).getReader();
    try {
      while (true) {
        const chunk = await reader.read();
        if (chunk.done) break;
        buffer += chunk.value;
        const frames = buffer.split("\n\n");
        buffer = frames.pop()!;
        for (const frame of frames) {
          const [event, data] = frame.split("\n");
          const value = JSON.parse(data.slice(6));
          switch (event.slice(7)) {
            case "session":
              id = value;
              break;
            case "thinking":
              answer.thinking += value;
              break;
            case "content":
              answer.content += value;
              break;
            case "search":
              answer.sources = value;
              break;
            case "error":
              throw Error(value);
            case "done":
              done = true;
              break;
          }
          show(pending.map((m) => ({ ...m })));
        }
      }
      if (!done) throw Error("连接中断");
      if (!retry) edit("");
    } finally {
      await refresh(id);
    }
  }
  return (
    <>
      <p>
        {(key === null ? settings.configured : key.trim())
          ? "自定义真实 API 模式"
          : "本地测试流式模式"}
      </p>
      <details>
        <summary>更换 API Key / Base URL</summary>
        <p>
          密钥仅在本页生效。使用自己的密钥时，请确认服务地址可信。服务端密钥使用服务器预设地址。
        </p>
        <label>
          API Key{" "}
          <input
            type="password"
            autoComplete="off"
            value={key ?? ""}
            onChange={(e) => setKey(e.target.value)}
          />
        </label>
        <button onClick={() => setKey("")}>清空并使用测试模式</button>
        <button
          onClick={() => {
            setKey(null);
            api("config")
              .then(configure)
              .catch((e) => fail(String(e)));
          }}
        >
          恢复服务端设置
        </button>
        {(["base_url", "flash", "pro"] as const).map((field) => (
          <p key={field}>
            <label>
              {field === "base_url" ? "Base URL" : labels[field]}{" "}
              <input
                size={42}
                value={settings[field]}
                onChange={(e) =>
                  configure({ ...settings, [field]: e.target.value })
                }
              />
            </label>
          </p>
        ))}
      </details>
      <p>联网搜索使用模拟参考链接，未实时检索网页。</p>
      <section>
        <h2>会话</h2>
        <button
          disabled={busy}
          onClick={() =>
            run(async () => refresh((await api("sessions", "POST", {})).id))
          }
        >
          新建会话
        </button>
        <ul>
          {list.map((c) => (
            <li key={c.id}>
              <button
                disabled={busy || sid === c.id}
                onClick={() => run(() => refresh(c.id))}
              >
                {c.title}
              </button>
              <button
                disabled={busy}
                onClick={() => {
                  const title = prompt("新标题", c.title)?.trim();
                  if (title)
                    run(async () => {
                      await api("sessions/" + c.id, "PATCH", { title });
                      await refresh(sid);
                    });
                }}
              >
                重命名
              </button>
              <button
                disabled={busy}
                onClick={() => {
                  if (confirm("删除会话及全部消息？"))
                    run(async () => {
                      await api("sessions/" + c.id, "DELETE");
                      await refresh(c.id === sid ? undefined : sid);
                    });
                }}
              >
                删除
              </button>
            </li>
          ))}
        </ul>
      </section>
      <hr />
      {error && <p role="alert">{error}</p>}
      <h2>{list.find((c) => c.id === sid)?.title ?? "开始新对话"}</h2>
      {messages.map((m) => (
        <section key={m.id}>
          <h3>{m.role === "user" ? "你" : m.model}</h3>
          {m.sources.length > 0 && (
            <details open>
              <summary>参考来源（模拟）</summary>
              <ol>
                {m.sources.map((s) => (
                  <li key={s.url}>
                    <a href={s.url} target="_blank" rel="noreferrer">
                      {s.title}
                    </a>{" "}
                    · {s.site} · {s.summary}
                  </li>
                ))}
              </ol>
            </details>
          )}
          {m.thinking && (
            <details open>
              <summary>深度思考</summary>
              <Markdown>{m.thinking}</Markdown>
            </details>
          )}
          {m.role === "user" ? (
            <p>{m.content}</p>
          ) : (
            <>
              <Markdown
                remarkPlugins={[gfm]}
                skipHtml
                disallowedElements={["img"]}
              >
                {m.content}
              </Markdown>
              <button
                disabled={busy}
                onClick={() =>
                  navigator.clipboard
                    .writeText(m.content)
                    .then(() => copy(m.id))
                    .catch(() => fail("请允许剪贴板访问"))
                }
              >
                {copied === m.id ? "已复制" : "复制"}
              </button>
              <button disabled={busy} onClick={() => run(() => send(m.id))}>
                重新生成
              </button>
            </>
          )}
        </section>
      ))}
      <hr />
      <form
        onSubmit={(e) => {
          e.preventDefault();
          run(() => send());
        }}
      >
        <fieldset disabled={busy}>
          <legend>发送消息</legend>
          <label>
            模型{" "}
            <select
              value={model}
              onChange={(e) => choose(e.target.value as keyof typeof labels)}
            >
              <option value="flash">{labels.flash}</option>
              <option value="pro">{labels.pro}</option>
            </select>
          </label>
          <label>
            <input
              type="checkbox"
              checked={think}
              onChange={(e) => setThink(e.target.checked)}
            />
            深度思考
          </label>
          <label>
            <input
              type="checkbox"
              checked={search}
              onChange={(e) => setSearch(e.target.checked)}
            />
            联网搜索
          </label>
          <p>
            <label>
              问题
              <br />
              <textarea
                rows={4}
                cols={40}
                maxLength={8000}
                required
                value={text}
                onChange={(e) => edit(e.target.value)}
              />
            </label>
          </p>
          <button disabled={!text.trim()}>{busy ? "加载中…" : "发送"}</button>
        </fieldset>
      </form>
    </>
  );
}
