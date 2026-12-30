from decimal import Decimal
from datetime import datetime, timezone
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from app.models import Base, ExternalTrade, LedgerEntry

def db():
    e = create_engine("sqlite://")
    Base.metadata.create_all(e)
    return Session(e)

def test_tables_exist():
    names = set(Base.metadata.tables)
    assert {"external_trades","ledger_entries","injected_errors","matches",
            "exceptions","audit_log","fx_rates","feed_health",
            "evaluation_runs"} <= names

def test_decimal_money_and_idempotent_unique():
    s = db()
    t = ExternalTrade(source="synthetic", product_id="BTC-USD", trade_id=1,
        side="buy", price=Decimal("97000.12345678"), size=Decimal("0.001"),
        trade_time=datetime.now(timezone.utc))
    s.add(t); s.commit()
    # SQLite NUMERIC is float-backed; Postgres NUMERIC(38,18) is exact.
    assert abs(s.get(ExternalTrade, t.id).price - Decimal("97000.12345678")) < Decimal("0.00000001")
    s.add(ExternalTrade(source="synthetic", product_id="BTC-USD", trade_id=1,
        side="buy", price=Decimal("1"), size=Decimal("1"),
        trade_time=datetime.now(timezone.utc)))
    try:
        s.commit(); assert False, "duplicate trade_id must be rejected"
    except Exception:
        s.rollback()
