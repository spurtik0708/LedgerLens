"""LedgerLens data model. SIMULATED ledger; no employer/client data."""
from datetime import datetime, date
from decimal import Decimal
from sqlalchemy import (BigInteger, Integer, Date, DateTime, ForeignKey, JSON,
                        Numeric, String, Text, UniqueConstraint, func)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

MONEY = Numeric(38, 18)

class Base(DeclarativeBase):
    pass

class ExternalTrade(Base):
    __tablename__ = "external_trades"
    __table_args__ = (UniqueConstraint("source", "product_id", "trade_id"),)
    id: Mapped[int] = mapped_column(BigInteger().with_variant(Integer,"sqlite"), primary_key=True, autoincrement=True)
    source: Mapped[str] = mapped_column(String(32))  # coinbase|replay|synthetic
    product_id: Mapped[str] = mapped_column(String(16), index=True)
    trade_id: Mapped[int] = mapped_column(BigInteger)
    side: Mapped[str] = mapped_column(String(4))
    price: Mapped[Decimal] = mapped_column(MONEY)
    size: Mapped[Decimal] = mapped_column(MONEY)
    trade_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    raw: Mapped[dict] = mapped_column(JSON, default=dict)

class LedgerEntry(Base):
    """SIMULATED internal ledger entry."""
    __tablename__ = "ledger_entries"
    id: Mapped[int] = mapped_column(BigInteger().with_variant(Integer,"sqlite"), primary_key=True, autoincrement=True)
    product_id: Mapped[str] = mapped_column(String(16), index=True)
    side: Mapped[str] = mapped_column(String(4))
    price: Mapped[Decimal] = mapped_column(MONEY)
    quantity: Mapped[Decimal] = mapped_column(MONEY)
    amount: Mapped[Decimal] = mapped_column(MONEY)
    posted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    source_trade_ref: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    status: Mapped[str] = mapped_column(String(16), default="posted")

class InjectedError(Base):
    """Ground-truth labels. Matching/detection must never read this table."""
    __tablename__ = "injected_errors"
    id: Mapped[int] = mapped_column(BigInteger().with_variant(Integer,"sqlite"), primary_key=True, autoincrement=True)
    run_id: Mapped[str] = mapped_column(String(64), index=True)
    error_type: Mapped[str] = mapped_column(String(32), index=True)
    external_trade_id: Mapped[int | None] = mapped_column(ForeignKey("external_trades.id"), nullable=True)
    ledger_entry_id: Mapped[int | None] = mapped_column(ForeignKey("ledger_entries.id"), nullable=True)
    details: Mapped[dict] = mapped_column(JSON, default=dict)

class Match(Base):
    __tablename__ = "matches"
    id: Mapped[int] = mapped_column(BigInteger().with_variant(Integer,"sqlite"), primary_key=True, autoincrement=True)
    external_trade_id: Mapped[int] = mapped_column(ForeignKey("external_trades.id"), index=True)
    ledger_entry_ids: Mapped[list] = mapped_column(JSON, default=list)
    stage: Mapped[str] = mapped_column(String(16))  # exact|tolerance|fuzzy|many_to_one
    score: Mapped[Decimal] = mapped_column(Numeric(10, 6))
    matched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

class Exception_(Base):
    __tablename__ = "exceptions"
    id: Mapped[int] = mapped_column(BigInteger().with_variant(Integer,"sqlite"), primary_key=True, autoincrement=True)
    exception_type: Mapped[str] = mapped_column(String(32), index=True)
    severity: Mapped[str] = mapped_column(String(8))  # low|medium|high|critical
    reason: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(16), default="open", index=True)
    assignee: Mapped[str | None] = mapped_column(String(64), nullable=True)
    external_trade_id: Mapped[int | None] = mapped_column(ForeignKey("external_trades.id"), nullable=True)
    ledger_entry_id: Mapped[int | None] = mapped_column(ForeignKey("ledger_entries.id"), nullable=True)
    features: Mapped[dict] = mapped_column(JSON, default=dict)
    detected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    detection_delay_ms: Mapped[int | None] = mapped_column(BigInteger, nullable=True)

class ExceptionComment(Base):
    __tablename__ = "exception_comments"
    id: Mapped[int] = mapped_column(BigInteger().with_variant(Integer,"sqlite"), primary_key=True, autoincrement=True)
    exception_id: Mapped[int] = mapped_column(ForeignKey("exceptions.id"), index=True)
    author: Mapped[str] = mapped_column(String(64))
    body: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

class AuditLog(Base):
    __tablename__ = "audit_log"
    id: Mapped[int] = mapped_column(BigInteger().with_variant(Integer,"sqlite"), primary_key=True, autoincrement=True)
    entity: Mapped[str] = mapped_column(String(32), index=True)
    entity_id: Mapped[int] = mapped_column(BigInteger, index=True)
    action: Mapped[str] = mapped_column(String(32))
    actor: Mapped[str] = mapped_column(String(64))
    details: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

class FxRate(Base):
    __tablename__ = "fx_rates"
    __table_args__ = (UniqueConstraint("pair", "rate_date", "source"),)
    id: Mapped[int] = mapped_column(BigInteger().with_variant(Integer,"sqlite"), primary_key=True, autoincrement=True)
    pair: Mapped[str] = mapped_column(String(8))  # USDINR
    rate: Mapped[Decimal] = mapped_column(MONEY)
    rate_date: Mapped[date] = mapped_column(Date)
    source: Mapped[str] = mapped_column(String(32), default="frankfurter")
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

class FeedHealth(Base):
    __tablename__ = "feed_health"
    product_id: Mapped[str] = mapped_column(String(16), primary_key=True)
    last_trade_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    last_heartbeat_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    gaps_detected: Mapped[int] = mapped_column(BigInteger, default=0)
    reconnects: Mapped[int] = mapped_column(BigInteger, default=0)

class EvaluationRun(Base):
    __tablename__ = "evaluation_runs"
    id: Mapped[int] = mapped_column(BigInteger().with_variant(Integer,"sqlite"), primary_key=True, autoincrement=True)
    run_id: Mapped[str] = mapped_column(String(64), index=True)
    mode: Mapped[str] = mapped_column(String(16))  # rules_only|rules_ml
    precision: Mapped[Decimal] = mapped_column(Numeric(10, 6))
    recall: Mapped[Decimal] = mapped_column(Numeric(10, 6))
    f1: Mapped[Decimal] = mapped_column(Numeric(10, 6))
    by_error_type: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
