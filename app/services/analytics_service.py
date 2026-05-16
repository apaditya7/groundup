import math

import numpy as np
import pandas as pd
from scipy import stats

from app.models.response_models import (
    ColumnStats,
    DataQuality,
    Metadata,
    PerformanceMetrics,
    ReportResponse,
)
from app.config.settings import settings
from app.utils.anomaly_detection import detect_anomalies


def _safe(val: float) -> float:
    """Return 0.0 for any non-finite float so JSON serialisation never breaks."""
    return 0.0 if (math.isnan(val) or math.isinf(val)) else round(float(val), 4)


def compute_column_stats(series: pd.Series) -> ColumnStats:
    clean = series.dropna()
    if len(clean) == 0:
        # All values missing — sensor fully offline or column entirely null
        return ColumnStats(
            min=0.0, max=0.0, mean=0.0, std=0.0,
            kurtosis=0.0, skewness=0.0,
            percentile_25=0.0, percentile_50=0.0, percentile_75=0.0,
        )
    return ColumnStats(
        min=_safe(clean.min()),
        max=_safe(clean.max()),
        mean=_safe(clean.mean()),
        std=_safe(clean.std()),
        kurtosis=_safe(stats.kurtosis(clean)),   # Fisher definition: normal dist = 0
        skewness=_safe(stats.skew(clean)),
        percentile_25=_safe(float(np.percentile(clean, 25))),
        percentile_50=_safe(float(np.percentile(clean, 50))),
        percentile_75=_safe(float(np.percentile(clean, 75))),
    )


def generate_report(
    df: pd.DataFrame,
    filename: str,
    file_size_bytes: int,
    processing_time_ms: float,
) -> ReportResponse:
    numeric_cols = df.select_dtypes(include="number").columns.tolist()
    non_numeric_cols = df.select_dtypes(exclude="number").columns.tolist()

    column_stats = {col: compute_column_stats(df[col]) for col in numeric_cols}
    anomaly_summary = {col: detect_anomalies(df[col], settings.anomaly_z_threshold) for col in numeric_cols}

    null_per_column = {col: int(df[col].isnull().sum()) for col in df.columns}
    total_null_count = sum(null_per_column.values())
    total_cells = len(df) * len(df.columns)

    duplicate_rows = int(df.duplicated().sum())

    rows_per_second = round(
        len(df) / max(processing_time_ms / 1000, 0.001)
    )

    return ReportResponse(
        metadata=Metadata(
            filename=filename,
            rows_processed=len(df),
            columns_detected=len(df.columns),
            numeric_columns=numeric_cols,
            non_numeric_columns=non_numeric_cols,
            total_missing_values=int(df.isnull().sum().sum()),
        ),
        statistics=column_stats,
        anomaly_summary=anomaly_summary,
        data_quality=DataQuality(
            duplicate_rows=duplicate_rows,
            duplicate_percentage=_safe(duplicate_rows / len(df) * 100),
            total_null_count=total_null_count,
            null_percentage=_safe(total_null_count / max(total_cells, 1) * 100),
            null_per_column=null_per_column,
        ),
        performance=PerformanceMetrics(
            processing_time_ms=processing_time_ms,
            rows_per_second=float(rows_per_second),
            file_size_kb=round(file_size_bytes / 1024, 2),
        ),
    )
