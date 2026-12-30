"""DB wiring. DATABASE_URL=postgresql+psycopg://... in prod, sqlite in tests."""
import os
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from app.models import Base, Exception_, AuditLog, ExceptionComment

URL = os.getenv("DATABASE_URL", "sqlite:///./ledgerlens.db")
engine = create_engine(URL, connect_args={"check_same_thread": False} if URL.startswith("sqlite") else {})
Session = sessionmaker(bind=engine, expire_on_commit=False)

def init_and_seed(flags):
    Base.metadata.create_all(engine)
    with Session() as s:
        if s.scalar(select(Exception_).limit(1)) is None:
            for f in flags:
                s.add(Exception_(exception_type=f.exception_type, severity=f.severity,
                    reason=f.reason, status="open",
                    features={"trade_id": f.trade_id, "source": f.source}))
            s.commit()

def list_exceptions(type=None, severity=None, status=None, limit=50):
    with Session() as s:
        q = select(Exception_)
        if type: q = q.where(Exception_.exception_type == type)
        if severity: q = q.where(Exception_.severity == severity)
        if status: q = q.where(Exception_.status == status)
        rows = s.scalars(q.limit(limit)).all()
        return [dict(id=r.id, trade_id=r.features.get("trade_id"), type=r.exception_type,
                     severity=r.severity, reason=r.reason, source=r.features.get("source"),
                     status=r.status, assignee=r.assignee) for r in rows]

def count_open():
    with Session() as s:
        return len(s.scalars(select(Exception_).where(Exception_.status == "open")).all())

def act(exc_id, action, actor, comment=None):
    with Session() as s:
        r = s.get(Exception_, exc_id)
        if not r: return None
        if action == "assign": r.assignee = actor; r.status = "assigned"
        if action == "approve": r.status = "approved"
        if action == "reject": r.status = "rejected"
        if comment: s.add(ExceptionComment(exception_id=exc_id, author=actor, body=comment))
        s.add(AuditLog(entity="exception", entity_id=exc_id, action=action, actor=actor))
        s.commit(); s.refresh(r)
        return dict(id=r.id, trade_id=r.features.get("trade_id"), type=r.exception_type,
                    severity=r.severity, reason=r.reason, status=r.status, assignee=r.assignee)

def audit(limit=100):
    with Session() as s:
        rows = s.scalars(select(AuditLog).order_by(AuditLog.id.desc()).limit(limit)).all()
        return [dict(id=r.id, exception_id=r.entity_id, action=r.action, actor=r.actor,
                     created_at=str(r.created_at)) for r in rows]
