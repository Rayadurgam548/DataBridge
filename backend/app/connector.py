"""REST API connector functions for fetching JSON data from public APIs."""

from typing import Any, Dict, List

import requests

from app.config import API_TIMEOUT_SECONDS, logger


class APIConnectorError(Exception):
    """Custom exception raised when an external API call fails."""


def _extract_record_list(payload: Any) -> List[Dict[str, Any]]:
    """
    Extract a list of JSON objects from an API response.
    Handles both top-level lists ([...]) and wrapped objects ({"products": [...]}).
    """
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]

    if isinstance(payload, dict):
        # Common wrapper keys used by public REST APIs
        for key in ("products", "users", "data", "results", "items"):
            value = payload.get(key)
            if isinstance(value, list):
                return [item for item in value if isinstance(item, dict)]

        # Fallback: pick the first list of dicts found in the response object
        for value in payload.values():
            if isinstance(value, list) and all(isinstance(item, dict) for item in value):
                return value

    raise APIConnectorError("API response does not contain a recognizable list of JSON records.")


def fetch_api_data(api_url: str, timeout: int = API_TIMEOUT_SECONDS) -> List[Dict[str, Any]]:
    """
    Fetch JSON records from a public REST API endpoint.
    Raises APIConnectorError with a clear message on timeout, network, HTTP, or JSON errors.
    """
    logger.info("Fetching data from API: %s", api_url)
    try:
        response = requests.get(api_url, timeout=timeout)
        response.raise_for_status()
    except requests.exceptions.Timeout:
        msg = f"Request timed out after {timeout} seconds while connecting to {api_url}."
        logger.error(msg)
        raise APIConnectorError(msg)
    except requests.exceptions.ConnectionError:
        msg = f"Could not connect to {api_url}. Please check the URL or your internet connection."
        logger.error(msg)
        raise APIConnectorError(msg)
    except requests.exceptions.HTTPError as exc:
        status_code = exc.response.status_code if exc.response is not None else "Unknown"
        msg = f"API returned HTTP error {status_code} for {api_url}."
        logger.error(msg)
        raise APIConnectorError(msg)
    except requests.exceptions.RequestException as exc:
        msg = f"Unexpected network error while calling {api_url}: {exc}"
        logger.error(msg)
        raise APIConnectorError(msg)

    try:
        payload = response.json()
    except ValueError:
        msg = f"Invalid JSON response received from {api_url}."
        logger.error(msg)
        raise APIConnectorError(msg)

    records = _extract_record_list(payload)
    logger.info("Successfully fetched %d raw records from %s", len(records), api_url)
    return records


def check_api_connection(api_url: str) -> Dict[str, Any]:
    """
    Verify that a public REST API is reachable and returns valid JSON records.
    Returns a dictionary with status and record count.
    """
    records = fetch_api_data(api_url)
    return {
        "status": "Active",
        "records_available": len(records),
        "message": f"Connection successful. Found {len(records)} records.",
    }

