from test_app import app, TestClient


def client(name):
    c = TestClient(app)
    data = dict(username=name, password="password")
    c.post("/api/register", json=data)
    c.headers["Authorization"] = (
        "Bearer " + c.post("/api/login", json=data).json()["token"]
    )
    return c


def test_sessions():
    url = "/api/sessions"
    assert TestClient(app).get(url).status_code == 401
    c = client("owner")
    sid = c.post(url, json={}).json()["id"]
    path = f"{url}/{sid}"
    assert c.get(path + "/messages").json() == []
    assert client("other").delete(path).status_code == 404
    assert c.patch(path, json={"title": "test"}).is_success
    assert c.get(url).json()[0]["title"] == "test"
    assert c.delete(path).is_success
    assert c.get(url).json() == []
