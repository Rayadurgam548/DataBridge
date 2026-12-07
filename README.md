# DataBridge – Simple Data Integration and Processing System

DataBridge is a full-stack Python web application that connects to public REST APIs, fetches JSON data, cleans missing values and removes duplicates using Pandas, standardizes records, and stores them in PostgreSQL with full import history tracking.

---

## Problem Statement

Data fetched from different public REST APIs often arrives in inconsistent JSON structures, contains missing or null fields, or includes duplicate entries when imported multiple times. Manually cleaning and loading this data into a relational database is repetitive and error-prone. DataBridge automates this workflow through a simple, user-friendly web interface.

---

## Technologies Used

- **Backend:** Python, FastAPI, SQLAlchemy, Requests, Pandas, python-dotenv
- **Database:** PostgreSQL
- **Frontend:** HTML, CSS, JavaScript (Vanilla)
- **Testing:** Pytest

---

## Features

1. **Connect to Public REST APIs:** Pre-configured with two public APIs (`JSONPlaceholder Users` and `DummyJSON Products`), plus support for adding and testing new public REST API URLs.
2. **Fetch & Preview JSON Data:** Extracts JSON arrays or nested lists (`products`, `users`, `data`, etc.) using `requests`.
3. **Data Cleaning & Deduplication:** Uses `pandas` to handle missing values, drop invalid rows, remove duplicate records, and standardize fields.
4. **PostgreSQL Storage:** Saves standardized records into PostgreSQL while preventing duplicate `(source_id, external_id)` entries.
5. **Import History & Error Handling:** Logs every successful and failed import run with record counts and meaningful API/database error messages.
6. **4-Page Web Interface:**
   - **Dashboard:** Summary cards, recent import activity, and recently stored records.
   - **Data Sources:** View, add, and test live connectivity for REST API sources.
   - **Import Data:** Preview cleaned API data, run imports to PostgreSQL, and filter stored records.
   - **Import History:** View execution logs and error messages.

---

## Database Structure

1. **`data_sources`**: Stores configured REST API endpoints (`id`, `name`, `api_url`, `description`, `status`, `created_at`).
2. **`imported_records`**: Stores standardized records (`id`, `source_id`, `external_id`, `title_or_name`, `category_or_group`, `email_or_detail`, `numeric_value`, `raw_source_name`, `imported_at`) with a unique constraint on `(source_id, external_id)`.
3. **`import_history`**: Tracks every import run (`id`, `source_id`, `source_name`, `status`, `records_fetched`, `records_cleaned`, `records_inserted`, `error_message`, `created_at`).

---

## Installation Instructions

### 1. Create a PostgreSQL Database
Create a database named `databridge` in PostgreSQL:
```sql
CREATE DATABASE databridge;
```

### 2. Set Up the Backend Environment
```bash
cd backend
python -m venv venv

# Windows:
venv\Scripts\activate
# macOS / Linux:
source venv/bin/activate

pip install -r requirements.txt
```

### 3. Configure Environment Variables
Copy `.env.example` to `.env` inside `backend/` and update your PostgreSQL credentials:
```bash
cp .env.example .env
```
Example `.env`:
```env
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/databridge
APP_NAME=DataBridge
API_TIMEOUT_SECONDS=10
LOG_LEVEL=INFO
```

### 4. Run the Application
From the `backend/` directory:
```bash
uvicorn app.main:app --reload
```
Open your browser and visit:
- **Web App:** `http://127.0.0.1:8000`
- **FastAPI Docs:** `http://127.0.0.1:8000/docs`

---

## Running Tests

From the `backend/` directory:
```bash
pytest
```

---

## Screenshots

> Add screenshots of your running application here before submitting or publishing your portfolio:
> - `docs/screenshots/dashboard.png` – Dashboard overview
> - `docs/screenshots/sources.png` – Data Sources page
> - `docs/screenshots/import.png` – Import Data & Preview page
> - `docs/screenshots/history.png` – Import History log

---

## Future Improvements

- Add support for API key / Bearer token authentication headers.
- Add CSV/JSON export for imported PostgreSQL records.
- Add scheduled background imports using a task scheduler.
- Add pagination support for large multi-page REST APIs.

