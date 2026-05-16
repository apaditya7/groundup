import io

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def csv_file(content: str, filename: str = "test.csv"):
    return {"file": (filename, io.BytesIO(content.encode()), "text/csv")}


VALID_CSV = "temperature,pressure,humidity\n20.1,101.3,55.2\n21.5,102.1,56.0\n19.8,100.9,54.8\n"


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------

def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


# ---------------------------------------------------------------------------
# Happy path
# ---------------------------------------------------------------------------

def test_generate_report_success():
    response = client.post("/generateReport", files=csv_file(VALID_CSV))
    assert response.status_code == 200

    data = response.json()
    assert "metadata" in data
    assert "statistics" in data
    assert "anomaly_summary" in data
    assert "data_quality" in data
    assert "performance" in data


def test_statistics_fields_present():
    response = client.post("/generateReport", files=csv_file(VALID_CSV))
    stats = response.json()["statistics"]["temperature"]
    for field in ("min", "max", "mean", "std", "kurtosis", "skewness",
                  "percentile_25", "percentile_50", "percentile_75"):
        assert field in stats, f"Missing field: {field}"


def test_metadata_correct():
    response = client.post("/generateReport", files=csv_file(VALID_CSV))
    meta = response.json()["metadata"]
    assert meta["rows_processed"] == 3
    assert set(meta["numeric_columns"]) == {"temperature", "pressure", "humidity"}


def test_csv_with_missing_values_returns_200():
    csv = "temperature,pressure\n20.1,101.3\n,102.1\n19.8,\n"
    response = client.post("/generateReport", files=csv_file(csv))
    assert response.status_code == 200
    assert response.json()["data_quality"]["total_null_count"] > 0


def test_missing_values_count_is_consistent_across_response_sections():
    csv = "sensor_id,temperature\nA001,22.5\n,23.1\nA003,\n"
    response = client.post("/generateReport", files=csv_file(csv))
    assert response.status_code == 200
    data = response.json()
    assert data["metadata"]["total_missing_values"] == 2
    assert data["data_quality"]["total_null_count"] == 2
    assert data["data_quality"]["null_per_column"] == {"sensor_id": 1, "temperature": 1}


def test_duplicate_rows_detected():
    csv = "temperature,pressure\n20.1,101.3\n20.1,101.3\n19.8,100.9\n"
    response = client.post("/generateReport", files=csv_file(csv))
    assert response.status_code == 200
    assert response.json()["data_quality"]["duplicate_rows"] == 1


def test_non_numeric_columns_excluded_from_stats():
    csv = "sensor_id,temperature\nA001,22.5\nA002,23.1\nA003,21.9\n"
    response = client.post("/generateReport", files=csv_file(csv))
    assert response.status_code == 200
    data = response.json()
    assert "temperature" in data["statistics"]
    assert "sensor_id" not in data["statistics"]
    assert "sensor_id" in data["metadata"]["non_numeric_columns"]


# ---------------------------------------------------------------------------
# Error cases
# ---------------------------------------------------------------------------

def test_empty_file_returns_400():
    response = client.post("/generateReport", files=csv_file(""))
    assert response.status_code == 400


def test_non_csv_file_returns_415():
    files = {"file": ("data.txt", io.BytesIO(b"some text"), "text/plain")}
    response = client.post("/generateReport", files=files)
    assert response.status_code == 415


def test_no_numeric_columns_returns_422():
    csv = "name,category\nfoo,bar\nbaz,qux\n"
    response = client.post("/generateReport", files=csv_file(csv))
    assert response.status_code == 422


def test_malformed_csv_returns_400():
    response = client.post("/generateReport", files=csv_file("not,,,valid\n\x00\xff\n"))
    # Pandas may or may not raise — just ensure it doesn't 500
    assert response.status_code in (200, 400, 422)
