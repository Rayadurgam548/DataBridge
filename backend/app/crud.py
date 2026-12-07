"""Database CRUD helper functions for DataBridge."""

from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.config import logger
from app.models import DataSource, ImportHistory, ImportedRecord

DEFAULT_SOURCES = [
    {
        "name": "JSONPlaceholder Users",
        "api_url": "https://jsonplaceholder.typicode.com/users",
        "description": "Public REST API providing sample user profiles and company details.",
        "status": "Active",
    },
    {
        "name": "DummyJSON Products",
        "api_url": "https://dummyjson.com/products",
        "description": "Public REST API providing sample product catalog data with prices and categories.",
        "status": "Active",
    },
]


def seed_default_sources(db: Session) -> None:
    """Insert the two default public REST APIs if no data sources exist yet."""
    if db.query(DataSource).count() == 0:
        for item in DEFAULT_SOURCES:
            db.add(DataSource(**item))
        db.commit()
        logger.info("Seeded %d default public REST API sources.", len(DEFAULT_SOURCES))


def get_all_sources(db: Session) -> List[DataSource]:
    return db.query(DataSource).order_by(DataSource.id.asc()).all()


def get_source_by_id(db: Session, source_id: int) -> Optional[DataSource]:
    return db.query(DataSource).filter(DataSource.id == source_id).first()


def create_source(db: Session, name: str, api_url: str, description: str = "") -> DataSource:
    source = DataSource(name=name.strip(), api_url=api_url.strip(), description=description.strip())
    db.add(source)
    db.commit()
    db.refresh(source)
    return source


def update_source_status(db: Session, source_id: int, status: str) -> None:
    source = get_source_by_id(db, source_id)
    if source:
        source.status = status
        db.commit()


def save_imported_records(
    db: Session,
    source_id: int,
    cleaned_records: List[Dict[str, Any]],
) -> int:
    """
    Insert cleaned records into PostgreSQL while skipping records whose
    (source_id, external_id) already exists in the database.
    Returns the number of newly inserted records.
    """
    if not cleaned_records:
        return 0

    existing_ids = {
        row[0]
        for row in db.query(ImportedRecord.external_id)
        .filter(ImportedRecord.source_id == source_id)
        .all()
    }

    new_objects = []
    for rec in cleaned_records:
        ext_id = str(rec["external_id"])
        if ext_id in existing_ids:
            continue
        existing_ids.add(ext_id)
        new_objects.append(
            ImportedRecord(
                source_id=source_id,
                external_id=ext_id,
                title_or_name=rec["title_or_name"],
                category_or_group=rec["category_or_group"],
                email_or_detail=rec["email_or_detail"],
                numeric_value=rec["numeric_value"],
                raw_source_name=rec["raw_source_name"],
            )
        )

    if new_objects:
        db.add_all(new_objects)
        db.commit()

    logger.info("Inserted %d new records for source_id=%d.", len(new_objects), source_id)
    return len(new_objects)


def create_import_history(
    db: Session,
    source_id: int,
    source_name: str,
    status: str,
    records_fetched: int = 0,
    records_cleaned: int = 0,
    records_inserted: int = 0,
    error_message: str = "",
) -> ImportHistory:
    entry = ImportHistory(
        source_id=source_id,
        source_name=source_name,
        status=status,
        records_fetched=records_fetched,
        records_cleaned=records_cleaned,
        records_inserted=records_inserted,
        error_message=error_message,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


def get_imported_records(
    db: Session,
    source_id: Optional[int] = None,
    limit: int = 100,
) -> List[ImportedRecord]:
    query = db.query(ImportedRecord)
    if source_id is not None:
        query = query.filter(ImportedRecord.source_id == source_id)
    return query.order_by(ImportedRecord.imported_at.desc(), ImportedRecord.id.desc()).limit(limit).all()


def get_import_history(db: Session, limit: int = 50) -> List[ImportHistory]:
    return db.query(ImportHistory).order_by(ImportHistory.created_at.desc(), ImportHistory.id.desc()).limit(limit).all()


def get_dashboard_stats(db: Session) -> Dict[str, Any]:
    total_sources = db.query(DataSource).count()
    total_records = db.query(ImportedRecord).count()
    successful_imports = db.query(ImportHistory).filter(ImportHistory.status == "Success").count()
    failed_imports = db.query(ImportHistory).filter(ImportHistory.status == "Failed").count()
    recent_history = get_import_history(db, limit=5)
    recent_records = get_imported_records(db, limit=8)

    return {
        "total_sources": total_sources,
        "total_records": total_records,
        "successful_imports": successful_imports,
        "failed_imports": failed_imports,
        "recent_history": recent_history,
        "recent_records": recent_records,
    }

