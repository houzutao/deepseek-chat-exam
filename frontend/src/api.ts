export async function request(path: string, method = "GET", data?: unknown) {
  const token = localStorage.token;
  const r = await fetch("/api/" + path, {
    method,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: "Bearer " + token } : {}),
    },
    body: JSON.stringify(data),
  });
  if (!r.ok) {
    if (r.status === 401 && token) {
      localStorage.removeItem("token");
      location.reload();
    }
    const detail = (await r.json()).detail;
    throw Error(typeof detail === "string" ? detail : "请检查输入内容");
  }
  return r;
}
export async function api(...args: Parameters<typeof request>) {
  return (await request(...args)).json();
}
