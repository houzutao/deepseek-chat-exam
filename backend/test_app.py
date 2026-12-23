import os, tempfile
from pathlib import Path
import pytest
from fastapi.testclient import TestClient

tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
os.environ["DATABASE_URL"] = "sqlite:///" + Path(tmp.name, "test.db").as_posix()
os.environ["API_KEY"] = ""
from main import app


def test_auth():
    with TestClient(app) as c:
        assert c.get("/api/me").status_code == 401
        data = dict(username="exam", password="password")
        assert c.post("/api/register", json=data).status_code == 201
        assert c.post("/api/register", json=data).status_code == 409
        assert (
            c.post("/api/login", json={**data, "password": "incorrect"}).status_code
            == 401
        )
        c.headers["Authorization"] = (
            "Bearer " + c.post("/api/login", json=data).json()["token"]
        )
        assert c.get("/api/me").json()["username"] == "exam"
        assert c.post("/api/logout").is_success
        assert c.get("/api/me").status_code == 401
