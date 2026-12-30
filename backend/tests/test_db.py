import os
os.environ["DATABASE_URL"]="sqlite:///./test_ledgerlens.db"
from fastapi.testclient import TestClient
from app.main import app
c=TestClient(app)
def test_action_persists_in_db():
    items=c.get("/api/exceptions").json()["items"]
    c.post(f"/api/exceptions/{items[0]['id']}/assign",json={"actor":"dbtest"})
    again=c.get("/api/exceptions",params={"status":"assigned"}).json()["items"]
    assert any(i["assignee"]=="dbtest" for i in again)
    audit=c.get("/api/audit").json()
    assert any(a["actor"]=="dbtest" for a in audit["items"])

def test_overview_open_count_from_db():
    before=c.get("/api/overview").json()["open_exceptions"]
    items=c.get("/api/exceptions",params={"status":"open"}).json()["items"]
    if items:
        c.post(f"/api/exceptions/{items[0]['id']}/approve",json={"actor":"counter"})
        after=c.get("/api/overview").json()["open_exceptions"]
        assert after==before-1
