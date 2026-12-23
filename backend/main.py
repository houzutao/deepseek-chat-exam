from fastapi import FastAPI

app = FastAPI()


@app.get("/api/health")
def health():
    return {"ok": True}


from auth import router

app.include_router(router)

import sessions

app.include_router(sessions.router)
