const API_BASE = "/api";

function formatDate(isoString) {
  if (!isoString) return "-";
  const date = new Date(isoString);
  return date.toLocaleString();
}

function showAlert(elementId, message, type = "info") {
  const el = document.getElementById(elementId);
  if (!el) return;
  el.className = `alert alert-${type}`;
  el.textContent = message;
  el.classList.remove("hidden");
}

function hideAlert(elementId) {
  const el = document.getElementById(elementId);
  if (!el) return;
  el.classList.add("hidden");
}

function escapeHtml(value) {
  if (value === null || value === undefined) return "";
  return String(value)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

async function apiRequest(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.detail || `Request failed with status ${response.status}`);
  }
  return data;
}

/* ---------------- 1. DASHBOARD PAGE ---------------- */
async function loadDashboard() {
  try {
    const data = await apiRequest("/dashboard");
    document.getElementById("stat-sources").textContent = data.total_sources;
    document.getElementById("stat-records").textContent = data.total_records;
    document.getElementById("stat-success").textContent = data.successful_imports;
    document.getElementById("stat-failed").textContent = data.failed_imports;

    const historyBody = document.getElementById("recent-history-body");
    if (data.recent_history.length === 0) {
      historyBody.innerHTML = `<tr><td colspan="6" class="empty-state">No imports run yet. Go to Import Data to start.</td></tr>`;
    } else {
      historyBody.innerHTML = data.recent_history
        .map(
          (item) => `
        <tr>
          <td>${escapeHtml(item.source_name)}</td>
          <td><span class="badge ${item.status === "Success" ? "badge-success" : "badge-error"}">${escapeHtml(item.status)}</span></td>
          <td>${item.records_fetched}</td>
          <td>${item.records_cleaned}</td>
          <td>${item.records_inserted}</td>
          <td>${formatDate(item.created_at)}</td>
        </tr>`
        )
        .join("");
    }

    const recordsBody = document.getElementById("recent-records-body");
    if (data.recent_records.length === 0) {
      recordsBody.innerHTML = `<tr><td colspan="5" class="empty-state">No records stored in PostgreSQL yet.</td></tr>`;
    } else {
      recordsBody.innerHTML = data.recent_records
        .map(
          (rec) => `
        <tr>
          <td>${escapeHtml(rec.raw_source_name)}</td>
          <td>${escapeHtml(rec.external_id)}</td>
          <td>${escapeHtml(rec.title_or_name)}</td>
          <td>${escapeHtml(rec.category_or_group)}</td>
          <td>${rec.numeric_value}</td>
        </tr>`
        )
        .join("");
    }
  } catch (err) {
    showAlert("dashboard-alert", err.message, "error");
  }
}

/* ---------------- 2. DATA SOURCES PAGE ---------------- */
async function loadSourcesPage() {
  const tbody = document.getElementById("sources-body");
  try {
    const sources = await apiRequest("/sources");
    if (sources.length === 0) {
      tbody.innerHTML = `<tr><td colspan="5" class="empty-state">No data sources configured.</td></tr>`;
      return;
    }

    tbody.innerHTML = sources
      .map(
        (src) => `
      <tr>
        <td><strong>${escapeHtml(src.name)}</strong><br><small>${escapeHtml(src.description)}</small></td>
        <td><code>${escapeHtml(src.api_url)}</code></td>
        <td><span class="badge ${src.status === "Active" ? "badge-success" : "badge-error"}">${escapeHtml(src.status)}</span></td>
        <td>${formatDate(src.created_at)}</td>
        <td>
          <button class="btn btn-secondary btn-small" onclick="testSource(${src.id}, this)">Test Connection</button>
        </td>
      </tr>`
      )
      .join("");
  } catch (err) {
    showAlert("sources-alert", err.message, "error");
  }
}

async function testSource(sourceId, button) {
  hideAlert("sources-alert");
  button.disabled = true;
  button.textContent = "Testing...";
  try {
    const result = await apiRequest(`/sources/${sourceId}/test`, { method: "POST" });
    showAlert("sources-alert", result.message, "success");
    await loadSourcesPage();
  } catch (err) {
    showAlert("sources-alert", err.message, "error");
    await loadSourcesPage();
  } finally {
    button.disabled = false;
    button.textContent = "Test Connection";
  }
}

async function handleAddSource(event) {
  event.preventDefault();
  hideAlert("sources-alert");

  const name = document.getElementById("source-name").value.trim();
  const api_url = document.getElementById("source-url").value.trim();
  const description = document.getElementById("source-desc").value.trim();

  try {
    await apiRequest("/sources", {
      method: "POST",
      body: JSON.stringify({ name, api_url, description }),
    });
    event.target.reset();
    showAlert("sources-alert", `Added data source "${name}" successfully.`, "success");
    await loadSourcesPage();
  } catch (err) {
    showAlert("sources-alert", err.message, "error");
  }
}

/* ---------------- 3. IMPORT DATA PAGE ---------------- */
async function loadImportPage() {
  const select = document.getElementById("import-source-select");
  const filterSelect = document.getElementById("filter-source-select");

  try {
    const sources = await apiRequest("/sources");
    select.innerHTML = sources
      .map((s) => `<option value="${s.id}">${escapeHtml(s.name)} (${escapeHtml(s.api_url)})</option>`)
      .join("");

    filterSelect.innerHTML =
      `<option value="">All Sources</option>` +
      sources.map((s) => `<option value="${s.id}">${escapeHtml(s.name)}</option>`).join("");

    await loadStoredRecords();
  } catch (err) {
    showAlert("import-alert", err.message, "error");
  }
}

async function previewImportData() {
  hideAlert("import-alert");
  const sourceId = document.getElementById("import-source-select").value;
  const previewSection = document.getElementById("preview-section");
  const previewBody = document.getElementById("preview-body");
  const previewStats = document.getElementById("preview-stats");

  try {
    showAlert("import-alert", "Fetching and cleaning data from API...", "info");
    const data = await apiRequest(`/import/${sourceId}/preview`, { method: "POST" });
    hideAlert("import-alert");

    previewStats.textContent = `Fetched: ${data.records_fetched} | After Cleaning & Deduplication: ${data.records_cleaned}`;
    previewBody.innerHTML = data.preview_records
      .map(
        (rec) => `
      <tr>
        <td>${escapeHtml(rec.external_id)}</td>
        <td>${escapeHtml(rec.title_or_name)}</td>
        <td>${escapeHtml(rec.category_or_group)}</td>
        <td>${escapeHtml(rec.email_or_detail)}</td>
        <td>${rec.numeric_value}</td>
      </tr>`
      )
      .join("");
    previewSection.classList.remove("hidden");
  } catch (err) {
    previewSection.classList.add("hidden");
    showAlert("import-alert", err.message, "error");
  }
}

async function runImportToDb() {
  hideAlert("import-alert");
  const sourceId = document.getElementById("import-source-select").value;
  const btn = document.getElementById("run-import-btn");
  btn.disabled = true;
  btn.textContent = "Importing...";

  try {
    const data = await apiRequest(`/import/${sourceId}`, { method: "POST" });
    showAlert(
      "import-alert",
      `${data.message} (Fetched: ${data.records_fetched}, Cleaned: ${data.records_cleaned}, Inserted: ${data.records_inserted})`,
      "success"
    );
    await loadStoredRecords();
  } catch (err) {
    showAlert("import-alert", err.message, "error");
  } finally {
    btn.disabled = false;
    btn.textContent = "Import & Save to PostgreSQL";
  }
}

async function loadStoredRecords() {
  const filterVal = document.getElementById("filter-source-select").value;
  const tbody = document.getElementById("stored-records-body");
  const query = filterVal ? `?source_id=${filterVal}` : "";

  try {
    const records = await apiRequest(`/records${query}`);
    if (records.length === 0) {
      tbody.innerHTML = `<tr><td colspan="7" class="empty-state">No imported records found.</td></tr>`;
      return;
    }

    tbody.innerHTML = records
      .map(
        (rec) => `
      <tr>
        <td>${escapeHtml(rec.raw_source_name)}</td>
        <td>${escapeHtml(rec.external_id)}</td>
        <td>${escapeHtml(rec.title_or_name)}</td>
        <td>${escapeHtml(rec.category_or_group)}</td>
        <td>${escapeHtml(rec.email_or_detail)}</td>
        <td>${rec.numeric_value}</td>
        <td>${formatDate(rec.imported_at)}</td>
      </tr>`
      )
      .join("");
  } catch (err) {
    showAlert("import-alert", err.message, "error");
  }
}

/* ---------------- 4. IMPORT HISTORY PAGE ---------------- */
async function loadHistoryPage() {
  const tbody = document.getElementById("history-body");
  try {
    const history = await apiRequest("/history");
    if (history.length === 0) {
      tbody.innerHTML = `<tr><td colspan="7" class="empty-state">No import history recorded yet.</td></tr>`;
      return;
    }

    tbody.innerHTML = history
      .map(
        (item) => `
      <tr>
        <td>${escapeHtml(item.source_name)}</td>
        <td><span class="badge ${item.status === "Success" ? "badge-success" : "badge-error"}">${escapeHtml(item.status)}</span></td>
        <td>${item.records_fetched}</td>
        <td>${item.records_cleaned}</td>
        <td>${item.records_inserted}</td>
        <td>${item.error_message ? escapeHtml(item.error_message) : "-"}</td>
        <td>${formatDate(item.created_at)}</td>
      </tr>`
      )
      .join("");
  } catch (err) {
    showAlert("history-alert", err.message, "error");
  }
}

