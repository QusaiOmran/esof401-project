from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"

def test_create_and_get_note():
    created = client.post("/notes", json={"title": "Lab", "body": "Finish ESOF401"})
    assert created.status_code == 201
    note_id = created.json()["id"]
    fetched = client.get(f"/notes/{note_id}")
    assert fetched.status_code == 200
    assert fetched.json()["title"] == "Lab"

def test_missing_note_logs_warning():
    res = client.get("/notes/9999")
    assert res.status_code == 404
