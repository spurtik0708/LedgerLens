from fastapi.testclient import TestClient
from app.main import app
c = TestClient(app)

def test_health_and_overview():
    assert c.get("/health").json()["ledger"] == "SIMULATED"
    o = c.get("/api/overview").json()
    assert o["trades"] == 2000 and 0 < o["match_rate"] <= 1

def test_exceptions_filter_and_action():
    items = c.get("/api/exceptions", params={"type": "missing"}).json()["items"]
    assert items and all(i["type"] == "missing" for i in items)
    r = c.post(f"/api/exceptions/{items[0]['id']}/approve",
               json={"actor": "spurthik", "comment": "confirmed"})
    assert r.json()["status"] == "approved"

def test_evaluation():
    e = c.get("/api/evaluation").json()
    assert e["rules_ml"]["overall"]["f1"] >= e["rules_only"]["overall"]["f1"]
