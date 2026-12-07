"""Unit tests for the REST API connector module."""

from unittest.mock import MagicMock, patch

import pytest
import requests

from app.connector import APIConnectorError, check_api_connection, fetch_api_data


def test_fetch_api_data_top_level_list():
    mock_response = MagicMock()
    mock_response.json.return_value = [{"id": 1, "name": "Alice"}, {"id": 2, "name": "Bob"}]
    mock_response.raise_for_status.return_value = None

    with patch("app.connector.requests.get", return_value=mock_response):
        records = fetch_api_data("https://example.com/users")

    assert len(records) == 2
    assert records[0]["name"] == "Alice"


def test_fetch_api_data_wrapped_products_list():
    mock_response = MagicMock()
    mock_response.json.return_value = {"products": [{"id": 10, "title": "Laptop"}], "total": 1}
    mock_response.raise_for_status.return_value = None

    with patch("app.connector.requests.get", return_value=mock_response):
        records = fetch_api_data("https://example.com/products")

    assert len(records) == 1
    assert records[0]["title"] == "Laptop"


def test_fetch_api_data_timeout_raises_connector_error():
    with patch("app.connector.requests.get", side_effect=requests.exceptions.Timeout("Timed out")):
        with pytest.raises(APIConnectorError, match="timed out"):
            fetch_api_data("https://example.com/slow")


def test_fetch_api_data_http_error_raises_connector_error():
    mock_response = MagicMock()
    mock_response.status_code = 404
    http_err = requests.exceptions.HTTPError(response=mock_response)
    mock_response.raise_for_status.side_effect = http_err

    with patch("app.connector.requests.get", return_value=mock_response):
        with pytest.raises(APIConnectorError, match="HTTP error 404"):
            fetch_api_data("https://example.com/missing")


def test_check_api_connection_returns_summary():
    mock_response = MagicMock()
    mock_response.json.return_value = [{"id": 1, "name": "Test"}]
    mock_response.raise_for_status.return_value = None

    with patch("app.connector.requests.get", return_value=mock_response):
        result = check_api_connection("https://example.com/users")

    assert result["status"] == "Active"
    assert result["records_available"] == 1

