from fastapi import FastAPI
import auth, sessions, chat

app = FastAPI()
for module in (auth, sessions, chat):
    app.include_router(module.router)


@app.get("/api/health")
def health():
    return {"ok": True}
