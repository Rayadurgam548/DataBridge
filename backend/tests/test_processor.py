"""Unit tests for Pandas data cleaning, duplicate removal, and standardization."""

from app.processor import process_records


def test_process_records_cleans_missing_values():
    raw_data = [
        {"id": 1, "name": "Alice", "email": None, "company": {"name": "Acme"}, "price": None},
        {"id": 2, "title": None, "category": None, "price": "not-a-number"},
    ]

    cleaned = process_records(raw_data, source_name="Test API")

    assert len(cleaned) == 2
    assert cleaned[0]["email_or_detail"] == "N/A"
    assert cleaned[0]["category_or_group"] == "Acme"
    assert cleaned[0]["numeric_value"] == 0.0

    assert cleaned[1]["title_or_name"] == "Untitled Record"
    assert cleaned[1]["category_or_group"] == "General"
    assert cleaned[1]["numeric_value"] == 0.0


def test_process_records_removes_duplicates_and_missing_ids():
    raw_data = [
        {"id": 1, "name": "First Entry", "email": "first@example.com"},
        {"id": 1, "name": "Duplicate Entry", "email": "dup@example.com"},
        {"id": None, "name": "Missing ID"},
        {"id": 2, "name": "Second Entry", "price": 49.99},
    ]

    cleaned = process_records(raw_data, source_name="Test API")

    assert len(cleaned) == 2
    assert [row["external_id"] for row in cleaned] == ["1", "2"]
    assert cleaned[0]["title_or_name"] == "First Entry"
    assert cleaned[1]["numeric_value"] == 49.99


def test_process_records_empty_input():
    assert process_records([], source_name="Empty API") == []

