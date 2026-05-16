import io

import pandas as pd
from fastapi import HTTPException

from app.config.settings import settings


def validate_filename(filename: str) -> None:
    if not filename or not filename.lower().endswith(".csv"):
        raise HTTPException(status_code=415, detail="Only CSV files are accepted.")


def parse_csv_bytes(content: bytes) -> pd.DataFrame:
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    if len(content) > settings.max_file_size_mb * 1024 * 1024:
        raise HTTPException(
            status_code=413,
            detail=f"File exceeds the {settings.max_file_size_mb}MB size limit.",
        )

    try:
        df = pd.read_csv(io.BytesIO(content))
    except Exception as exc:
        raise HTTPException(
            status_code=400, detail=f"Could not parse CSV: {exc}"
        ) from exc

    if df.empty:
        raise HTTPException(status_code=422, detail="CSV file contains no data rows.")

    if df.select_dtypes(include="number").empty:
        raise HTTPException(
            status_code=422, detail="No numerical columns found in the uploaded CSV."
        )

    return df
