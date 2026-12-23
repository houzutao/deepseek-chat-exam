import Room from "./Room";
import { createRoot } from "react-dom/client";
import { useState, useEffect } from "react";
import { api } from "./api";
function App() {
  const [name, setName] = useState("");
  const [register, setRegister] = useState(false);
  const [error, fail] = useState("");
  useEffect(() => {
    if (localStorage.token)
      api("me")
        .then((u) => setName(u.username))
        .catch((e) => fail(e.message));
  }, []);
  return (
    <>
      <h1>DeepSeek 聊天</h1>
      {error && <p role="alert">{error}</p>}
      {name ? (
        <>
          <p>
            {name}{" "}
            <button
              onClick={async () => {
                try {
                  await api("logout", "POST");
                  localStorage.removeItem("token");
                  setName("");
                } catch (e) {
                  fail(String(e));
                }
              }}
            >
              退出登录
            </button>
          </p>
          <hr />
          <Room />
        </>
      ) : (
        <form
          onSubmit={async (e) => {
            e.preventDefault();
            const data = Object.fromEntries(new FormData(e.currentTarget));
            try {
              if (register) await api("register", "POST", data);
              localStorage.token = (await api("login", "POST", data)).token;
              setName(String(data.username));
              fail("");
            } catch (e) {
              fail(String(e));
            }
          }}
        >
          <h2>{register ? "注册" : "登录"}</h2>
          <p>
            <label>
              用户名{" "}
              <input
                name="username"
                required
                maxLength={64}
                pattern="\S+"
                autoComplete="username"
              />
            </label>
          </p>
          <p>
            <label>
              密码{" "}
              <input
                name="password"
                type="password"
                minLength={8}
                maxLength={128}
                required
                autoComplete={register ? "new-password" : "current-password"}
              />
            </label>{" "}
            至少 8 位
          </p>
          <button>{register ? "注册并登录" : "登录"}</button>{" "}
          <button type="button" onClick={() => setRegister(!register)}>
            {register ? "已有账号" : "注册账号"}
          </button>
        </form>
      )}
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
