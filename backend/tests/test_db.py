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
