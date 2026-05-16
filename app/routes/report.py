import logging
import time

from fastapi import APIRouter, File, UploadFile

from app.models.response_models import ReportResponse
from app.services.analytics_service import generate_report
from app.utils.validation import parse_csv_bytes, validate_filename

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/generateReport", response_model=ReportResponse)
async def generate_report_endpoint(file: UploadFile = File(...)):
    start = time.perf_counter()

    validate_filename(file.filename)

    content = await file.read()
    df = parse_csv_bytes(content)

    processing_time_ms = round((time.perf_counter() - start) * 1000, 2)

    logger.info(
        "Processing report | file=%s rows=%d numeric_cols=%d size_kb=%.1f",
        file.filename,
        len(df),
        len(df.select_dtypes(include="number").columns),
        len(content) / 1024,
    )

    report = generate_report(df, file.filename, len(content), processing_time_ms)

    logger.info(
        "Report complete | file=%s time_ms=%.2f rows/s=%.0f",
        file.filename,
        report.performance.processing_time_ms,
        report.performance.rows_per_second,
    )

    return report
