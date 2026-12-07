"""Unit tests for database insertion, duplicate prevention, and import history."""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app import crud
from app.database import Base


def _create_test_session():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    return TestingSession()


def test_save_imported_records_inserts_and_prevents_duplicates():
    db = _create_test_session()
    try:
        source = crud.create_source(
            db,
            name="Sample Users",
            api_url="https://jsonplaceholder.typicode.com/users",
            description="Test source",
        )

        batch = [
            {
                "external_id": "1",
                "title_or_name": "Leanne Graham",
                "category_or_group": "Romaguera-Crona",
                "email_or_detail": "Sincere@april.biz",
                "numeric_value": 0.0,
                "raw_source_name": "Sample Users",
            },
            {
                "external_id": "2",
                "title_or_name": "Ervin Howell",
                "category_or_group": "Deckow-Crist",
                "email_or_detail": "Shanna@melissa.tv",
                "numeric_value": 0.0,
                "raw_source_name": "Sample Users",
            },
        ]

        first_insert = crud.save_imported_records(db, source.id, batch)
        second_insert = crud.save_imported_records(db, source.id, batch)

        assert first_insert == 2
        assert second_insert == 0
        assert len(crud.get_imported_records(db)) == 2
    finally:
        db.close()


def test_create_import_history_and_dashboard_stats():
    db = _create_test_session()
    try:
        crud.seed_default_sources(db)
        sources = crud.get_all_sources(db)
        assert len(sources) == 2

        crud.create_import_history(
            db,
            source_id=sources[0].id,
            source_name=sources[0].name,
            status="Success",
            records_fetched=10,
            records_cleaned=10,
            records_inserted=10,
        )
        crud.create_import_history(
            db,
            source_id=sources[1].id,
            source_name=sources[1].name,
            status="Failed",
            error_message="Request timed out",
        )

        stats = crud.get_dashboard_stats(db)
        assert stats["total_sources"] == 2
        assert stats["successful_imports"] == 1
        assert stats["failed_imports"] == 1
    finally:
        db.close()

