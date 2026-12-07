"""SQLAlchemy database models for DataBridge."""

from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import relationship

from app.database import Base


def utc_now():
    """Return current UTC timestamp."""
    return datetime.now(timezone.utc)


class DataSource(Base):
    """Stores public REST API configurations."""

    __tablename__ = "data_sources"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, unique=True)
    api_url = Column(Text, nullable=False)
    description = Column(Text, default="")
    status = Column(String(20), default="Active")
    created_at = Column(DateTime(timezone=True), default=utc_now)

    records = relationship("ImportedRecord", back_populates="source", cascade="all, delete-orphan")
    history = relationship("ImportHistory", back_populates="source", cascade="all, delete-orphan")


class ImportedRecord(Base):
    """Stores cleaned and standardized records imported from external APIs."""

    __tablename__ = "imported_records"
    __table_args__ = (
        UniqueConstraint("source_id", "external_id", name="uq_source_external_id"),
    )

    id = Column(Integer, primary_key=True, index=True)
    source_id = Column(Integer, ForeignKey("data_sources.id"), nullable=False, index=True)
    external_id = Column(String(100), nullable=False)
    title_or_name = Column(String(255), nullable=False)
    category_or_group = Column(String(100), default="General")
    email_or_detail = Column(String(255), default="N/A")
    numeric_value = Column(Float, default=0.0)
    raw_source_name = Column(String(100), nullable=False)
    imported_at = Column(DateTime(timezone=True), default=utc_now)

    source = relationship("DataSource", back_populates="records")


class ImportHistory(Base):
    """Tracks every data import attempt (successful or failed)."""

    __tablename__ = "import_history"

    id = Column(Integer, primary_key=True, index=True)
    source_id = Column(Integer, ForeignKey("data_sources.id"), nullable=False, index=True)
    source_name = Column(String(100), nullable=False)
    status = Column(String(20), nullable=False)  # "Success" or "Failed"
    records_fetched = Column(Integer, default=0)
    records_cleaned = Column(Integer, default=0)
    records_inserted = Column(Integer, default=0)
    error_message = Column(Text, default="")
    created_at = Column(DateTime(timezone=True), default=utc_now)

    source = relationship("DataSource", back_populates="history")

