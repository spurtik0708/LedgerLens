import os
from fastapi.testclient import TestClient
from app.main import app
c=TestClient(app)
def test_readonly_blocks_writes():
    os.environ["LEDGERLENS_READONLY"]="1"
    try:
        items=c.get("/api/exceptions").json()["items"]
        r=c.post(f"/api/exceptions/{items[0]['id']}/approve",json={"actor":"visitor"})
        assert r.status_code==403
        assert c.get("/api/overview").status_code==200
    finally:
        os.environ.pop("LEDGERLENS_READONLY",None)
