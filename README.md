# IoT Log Analytics API

A REST API and operational UI dashboard for ingesting sensor log data from machines, to generate structured statistical reports with anomaly detection, and visualising results in real time.

---

## Architecture

```
┌─────────────────────────┐
│  Streamlit Dashboard    │  ← operational monitoring UI (port 8501)
│  (dashboard service)    │
└────────────┬────────────┘
             │  HTTP POST /generateReport
             ▼
┌─────────────────────────┐
│   FastAPI Layer         │  ← input validation, HTTP error handling, structured logging
│   (restapi service)     │
└────────────┬────────────┘
             │
             ▼
┌─────────────────────────┐
│   Validation Layer      │  ← file type, size, parseability, numeric column presence
└────────────┬────────────┘
             │
             ▼
┌─────────────────────────┐
│   Analytics Service     │  ← per-column stats (min/max/mean/std/kurtosis/skewness/percentiles)
└────────────┬────────────┘
             │
             ▼
┌─────────────────────────┐
│   Anomaly Detection     │  ← z-score outlier detection, high-anomaly-rate flagging
└────────────┬────────────┘
             │
             ▼
      Structured JSON Report
```

The dashboard and API are **decoupled services** — the dashboard is a pure client that calls the API over HTTP and renders the JSON response.

---

## Quick Start

```bash
docker compose up
```

The repository includes a root-level `M6.csv` so the assignment's sample upload snippet works unchanged.

| Service | URL | Description |
|---|---|---|
| Dashboard | `http://localhost:8501` | Streamlit operational monitoring UI |
| REST API | `http://localhost:10000` | FastAPI analytics endpoint |
| API Docs | `http://localhost:10000/docs` | Interactive Swagger UI |

---

## Streamlit Dashboard

The dashboard provides an interactive operational interface for uploading sensor CSVs and exploring the analytics report visually.

**Sidebar:**
- **▶ Run on M6 Sample Dataset** — one-click analysis using the bundled sample data, no upload needed
- **Upload sensor CSV** — analyse any CSV of sensor/machine log data

**Tabs:**

| Tab | Contents |
|---|---|
| 📊 Statistics | Full statistical summary table (min, max, mean, std, kurtosis, skewness, percentiles) |
| 🚨 Anomaly Detection | Per-column anomaly counts, rates, and sensor drift warnings |
| 📈 Visualizations | Time-series trends (if timestamp detected), box plots, value distributions |

---

## REST API

### `POST /generateReport`

Upload a CSV file of sensor/machine log data and receive a full analytics report.

**Request:** `multipart/form-data` with a `file` field containing a `.csv` file.

**Example (Python):**

```python
import requests

url = "http://localhost:10000/generateReport"
with open("M6.csv", "rb") as f:
    response = requests.post(url, files={"file": ("M6.csv", f)})

print(response.json())
```

**Example (curl):**

```bash
curl -X POST http://localhost:10000/generateReport \
  -F "file=@M6.csv"
```

**Sample Response:**

```json
{
  "metadata": {
    "filename": "M6.csv",
    "rows_processed": 10231,
    "columns_detected": 8,
    "numeric_columns": ["temperature", "pressure", "vibration"],
    "non_numeric_columns": ["timestamp", "machine_id"],
    "total_missing_values": 14
  },
  "statistics": {
    "temperature": {
      "min": 20.1,
      "max": 91.3,
      "mean": 52.8,
      "std": 11.2,
      "kurtosis": 2.9,
      "skewness": 0.43,
      "percentile_25": 44.1,
      "percentile_50": 53.2,
      "percentile_75": 61.7
    }
  },
  "anomaly_summary": {
    "temperature": {
      "anomalies_detected": 12,
      "anomaly_percentage": 0.11,
      "anomaly_flag": null
    }
  },
  "data_quality": {
    "duplicate_rows": 4,
    "duplicate_percentage": 0.04,
    "total_null_count": 14,
    "null_percentage": 0.18,
    "null_per_column": {
      "temperature": 8,
      "pressure": 6,
      "vibration": 0
    }
  },
  "performance": {
    "processing_time_ms": 128.4,
    "rows_per_second": 79687.0,
    "file_size_kb": 412.3
  }
}
```

### `GET /health`

Returns service health status. Used by Docker's built-in healthcheck.

```json
{ "status": "ok", "version": "1.0.0" }
```

---

## Statistics Reference

| Metric | Description |
|---|---|
| `min` / `max` | Observed value range |
| `mean` | Average reading |
| `std` | Spread of readings | 
| `kurtosis` | Tail weight vs. normal distribution (Fisher: 0 = normal) | 
| `skewness` | Distribution asymmetry | 
| `percentile_25/50/75` | Quartile distribution | 

### Anomaly Detection

Outliers are flagged using the **z-score method**: readings more than 3 standard deviations from the mean are marked as anomalies. This is a standard, fast approach well-suited to continuous sensor streams.

Columns where more than **20% of readings are anomalies** receive an `anomaly_flag` warning — this typically indicates sensor drift, a miscalibrated device, or a persistent data quality issue rather than genuine outlier events.

---

## Design Decisions

### FastAPI over Flask
FastAPI provides automatic request validation via Pydantic, async I/O support, and auto-generated interactive documentation at `/docs` with zero extra code. For an IoT ingestion service that may need to handle concurrent uploads, async endpoints are the right foundation.

### Streamlit as the Dashboard Layer
Streamlit was chosen over a traditional frontend framework because the goal is an **operational engineering dashboard**, not a consumer UI. Streamlit is widely used in ML/AI infrastructure for exactly this purpose — it keeps the focus on data and engineering rather than frontend complexity. Critically, the dashboard calls the FastAPI endpoint rather than processing data directly, keeping the two layers independently deployable.

### Modular Service Architecture
The project is split into `routes/`, `services/`, `utils/`, and `models/` layers — the same pattern used in production data ingestion systems. This makes it straightforward to extend (e.g., add a `/streamReport` endpoint, swap in a different anomaly detection algorithm, or add a database persistence layer) without touching unrelated code.

### Pydantic Response Models
All API responses are fully typed with Pydantic models. This means the schema is self-documenting, serialisation errors surface at development time rather than in production, and the Swagger UI at `/docs` accurately reflects the actual response shape.

### Docker Healthcheck + Service Dependencies
The `docker-compose.yml` healthcheck polls `/health` every 30 seconds. The dashboard service uses `depends_on: condition: service_healthy` — it will not start until the API is confirmed healthy, preventing connection errors on boot.

### NaN / Inf Safety
All computed statistics are passed through a `_safe()` guard before serialisation. Sensor data commonly produces edge cases (e.g., a column of identical values produces `std=0` → `kurtosis=NaN`). Silently returning 0.0 rather than crashing is the correct behaviour for a data pipeline service.

---

## Running Tests

```bash
pip install -r requirements.txt
pytest
```

Tests cover: health check, happy path, statistics field completeness, missing values, duplicate detection, non-numeric column exclusion, empty file, wrong file type, no numeric columns, and malformed CSV.

---

## Project Structure

```
.
├── app/
│   ├── main.py                      # FastAPI app, /health endpoint
│   ├── config/
│   │   └── settings.py              # Pydantic settings (env-overridable)
│   ├── routes/
│   │   └── report.py                # POST /generateReport handler
│   ├── services/
│   │   └── analytics_service.py     # Statistical computation
│   ├── utils/
│   │   ├── validation.py            # File validation and CSV parsing
│   │   └── anomaly_detection.py     # Z-score anomaly detection
│   └── models/
│       └── response_models.py       # Pydantic response schemas
├── dashboard/
│   ├── app.py                       # Streamlit dashboard
│   ├── Dockerfile
│   ├── requirements.txt
│   └── sample_data/
│       └── sample_M6.csv            # Bundled sample dataset
├── tests/
│   └── test_api.py
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── README.md
```
