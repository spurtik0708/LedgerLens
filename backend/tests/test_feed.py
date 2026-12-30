from decimal import Decimal
from app.feed import GapTracker, parse_match

def test_gap_detection():
    g=GapTracker()
    assert g.observe("BTC-USD",100)==[]
    assert g.observe("BTC-USD",101)==[]
    assert g.observe("BTC-USD",105)==[102,103,104]
    assert g.gaps==1
    assert g.observe("BTC-USD",103)==[]  # late/backfill, no new gap

def test_parse_match_decimal():
    t=parse_match({"type":"match","product_id":"ETH-USD","trade_id":7,
        "side":"sell","price":"3400.50","size":"0.25",
        "time":"2026-01-01T00:00:00.000000Z"})
    assert t["price"]==Decimal("3400.50") and t["trade_time"].tzinfo
    assert parse_match({"type":"heartbeat"}) is None
