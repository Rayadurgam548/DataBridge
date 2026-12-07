"""FastAPI application and REST API endpoints for DataBridge."""

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, HttpUrl
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app import crud
from app.config import APP_NAME, logger
from app.connector import APIConnectorError, check_api_connection, fetch_api_data
from app.database import Base, SessionLocal, engine, get_db
from app.processor import process_records


class DataSourceCreate(BaseModel):
    name: str
    api_url: HttpUrl
    description: str = ""


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Create database tables and seed default public APIs on startup."""
    try:
        Base.metadata.create_all(bind=engine)
        db = SessionLocal()
        try:
            crud.seed_default_sources(db)
        finally:
            db.close()
        logger.info("Database initialized successfully.")
    except SQLAlchemyError as exc:
        logger.error("Database initialization failed: %s", exc)
    yield


app = FastAPI(title=APP_NAME, version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health_check():
    return {"status": "ok", "app": APP_NAME}


@app.get("/api/dashboard")
def get_dashboard(db: Session = Depends(get_db)):
    return crud.get_dashboard_stats(db)


@app.get("/api/sources")
def list_sources(db: Session = Depends(get_db)):
    return crud.get_all_sources(db)


@app.post("/api/sources", status_code=201)
def add_source(payload: DataSourceCreate, db: Session = Depends(get_db)):
    try:
        return crud.create_source(
            db=db,
            name=payload.name,
            api_url=str(payload.api_url),
            description=payload.description,
        )
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="A data source with this name already exists.")


@app.post("/api/sources/{source_id}/test")
def test_source_connection(source_id: int, db: Session = Depends(get_db)):
    source = crud.get_source_by_id(db, source_id)
    if not source:
        raise HTTPException(status_code=404, detail="Data source not found.")

    try:
        result = check_api_connection(source.api_url)
        crud.update_source_status(db, source_id, "Active")
        return result
    except APIConnectorError as exc:
        crud.update_source_status(db, source_id, "Error")
        raise HTTPException(status_code=502, detail=str(exc))


@app.post("/api/import/{source_id}/preview")
def preview_import(source_id: int, db: Session = Depends(get_db)):
    """Fetch and clean records from the API without saving to PostgreSQL yet."""
    source = crud.get_source_by_id(db, source_id)
    if not source:
        raise HTTPException(status_code=404, detail="Data source not found.")

    try:
        raw_records = fetch_api_data(source.api_url)
        cleaned_records = process_records(raw_records, source.name)
        crud.update_source_status(db, source_id, "Active")
        return {
            "source_id": source.id,
            "source_name": source.name,
            "records_fetched": len(raw_records),
            "records_cleaned": len(cleaned_records),
            "preview_records": cleaned_records,
        }
    except APIConnectorError as exc:
        crud.update_source_status(db, source_id, "Error")
        raise HTTPException(status_code=502, detail=str(exc))


@app.post("/api/import/{source_id}")
def run_import(source_id: int, db: Session = Depends(get_db)):
    """Fetch, clean, deduplicate, and store records in PostgreSQL."""
    source = crud.get_source_by_id(db, source_id)
    if not source:
        raise HTTPException(status_code=404, detail="Data source not found.")

    try:
        raw_records = fetch_api_data(source.api_url)
        cleaned_records = process_records(raw_records, source.name)
        inserted_count = crud.save_imported_records(db, source.id, cleaned_records)
        crud.update_source_status(db, source_id, "Active")

        history_entry = crud.create_import_history(
            db=db,
            source_id=source.id,
            source_name=source.name,
            status="Success",
            records_fetched=len(raw_records),
            records_cleaned=len(cleaned_records),
            records_inserted=inserted_count,
        )
        return {
            "message": f"Successfully imported {inserted_count} new records from {source.name}.",
            "records_fetched": len(raw_records),
            "records_cleaned": len(cleaned_records),
            "records_inserted": inserted_count,
            "history_id": history_entry.id,
        }
    except APIConnectorError as exc:
        crud.update_source_status(db, source_id, "Error")
        crud.create_import_history(
            db=db,
            source_id=source.id,
            source_name=source.name,
            status="Failed",
            error_message=str(exc),
        )
        raise HTTPException(status_code=502, detail=str(exc))
    except SQLAlchemyError as exc:
        db.rollback()
        err_msg = f"Database error while saving records: {exc}"
        logger.error(err_msg)
        crud.create_import_history(
            db=db,
            source_id=source.id,
            source_name=source.name,
            status="Failed",
            error_message=err_msg,
        )
        raise HTTPException(status_code=500, detail="Failed to store records in PostgreSQL.")


@app.get("/api/records")
def list_records(
    source_id: Optional[int] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    return crud.get_imported_records(db, source_id=source_id, limit=limit)


@app.get("/api/history")
def list_history(
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    return crud.get_import_history(db, limit=limit)


# Serve the simple HTML/CSS/JS frontend from the project root's frontend/ folder
FRONTEND_DIR = Path(__file__).resolve().parent.parent.parent / "frontend"
if FRONTEND_DIR.exists():
    app.mount("/css", StaticFiles(directory=FRONTEND_DIR / "css"), name="css")
    app.mount("/js", StaticFiles(directory=FRONTEND_DIR / "js"), name="js")

    @app.get("/")
    def serve_dashboard():
        return FileResponse(FRONTEND_DIR / "index.html")

    @app.get("/{page_name}.html")
    def serve_page(page_name: str):
        allowed_pages = {"index", "sources", "import", "history"}
        if page_name not in allowed_pages:
            raise HTTPException(status_code=404, detail="Page not found.")
        return FileResponse(FRONTEND_DIR / f"{page_name}.html")

