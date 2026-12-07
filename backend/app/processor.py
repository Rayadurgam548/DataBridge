"""Data cleaning, duplicate removal, and standardization using Pandas."""

from typing import Any, Dict, List

import pandas as pd

from app.config import logger


def _safe_str(value: Any, default: str = "N/A") -> str:
    """Convert a value to a stripped string, returning default if missing/empty."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return default
    text = str(value).strip()
    return text if text else default


def _safe_float(value: Any, default: float = 0.0) -> float:
    """Convert a value to float safely, returning default if missing or invalid."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return default
    try:
        return round(float(value), 2)
    except (ValueError, TypeError):
        return default


def _extract_nested_field(record: Dict[str, Any], *keys: str) -> Any:
    """Look up the first available top-level or nested field from a record."""
    for key in keys:
        if "." in key:
            parts = key.split(".")
            current: Any = record
            for part in parts:
                if isinstance(current, dict):
                    current = current.get(part)
                else:
                    current = None
                    break
            if current is not None:
                return current
        elif key in record and record[key] is not None:
            return record[key]
    return None


def _map_to_standard_row(record: Dict[str, Any], source_name: str) -> Dict[str, Any]:
    """
    Map a raw API JSON object (e.g., User, Product, Post) into DataBridge's
    standardized schema.
    """
    external_id = _extract_nested_field(record, "id", "userId", "code")
    title_or_name = _extract_nested_field(record, "name", "title", "username", "fullName")
    category_or_group = _extract_nested_field(
        record,
        "category",
        "company.name",
        "address.city",
        "role",
        "department",
    )
    email_or_detail = _extract_nested_field(
        record,
        "email",
        "brand",
        "description",
        "website",
        "body",
    )
    numeric_value = _extract_nested_field(record, "price", "rating", "age", "stock", "userId")

    return {
        "external_id": _safe_str(external_id, default=""),
        "title_or_name": _safe_str(title_or_name, default="Untitled Record")[:255],
        "category_or_group": _safe_str(category_or_group, default="General")[:100],
        "email_or_detail": _safe_str(email_or_detail, default="N/A")[:255],
        "numeric_value": _safe_float(numeric_value, default=0.0),
        "raw_source_name": source_name[:100],
    }


def process_records(raw_records: List[Dict[str, Any]], source_name: str) -> List[Dict[str, Any]]:
    """
    Clean missing values, remove duplicates, and transform raw API records
    into a standardized list of dictionaries ready for PostgreSQL insertion.
    """
    if not raw_records:
        logger.warning("No raw records provided for source '%s'.", source_name)
        return []

    standardized_rows = [_map_to_standard_row(rec, source_name) for rec in raw_records]
    df = pd.DataFrame(standardized_rows)

    # 1. Clean missing values: drop rows with no external_id, fill remaining blanks
    df["external_id"] = df["external_id"].astype(str).str.strip()
    df = df[df["external_id"] != ""]

    df["title_or_name"] = df["title_or_name"].fillna("Untitled Record").astype(str).str.strip()
    df["category_or_group"] = df["category_or_group"].fillna("General").astype(str).str.strip()
    df["email_or_detail"] = df["email_or_detail"].fillna("N/A").astype(str).str.strip()
    df["numeric_value"] = pd.to_numeric(df["numeric_value"], errors="coerce").fillna(0.0)

    # 2. Remove duplicate records based on external_id
    before_dedup = len(df)
    df = df.drop_duplicates(subset=["external_id"], keep="first")
    duplicates_removed = before_dedup - len(df)

    logger.info(
        "Processed %d raw records -> %d cleaned records (%d duplicates removed) for '%s'.",
        len(raw_records),
        len(df),
        duplicates_removed,
        source_name,
    )

    return df.to_dict(orient="records")

