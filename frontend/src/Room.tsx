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
  return (
    <>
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
        <p key={m.id}>{m.content}</p>
      ))}
    </>
  );
}
