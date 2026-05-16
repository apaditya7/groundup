from typing import Dict, List, Optional
from pydantic import BaseModel


class ColumnStats(BaseModel):
    min: float
    max: float
    mean: float
    std: float
    kurtosis: float
    skewness: float
    percentile_25: float
    percentile_50: float
    percentile_75: float


class AnomalySummary(BaseModel):
    anomalies_detected: int
    anomaly_percentage: float
    anomaly_flag: Optional[str] = None


class DataQuality(BaseModel):
    duplicate_rows: int
    duplicate_percentage: float
    total_null_count: int
    null_percentage: float
    null_per_column: Dict[str, int]


class PerformanceMetrics(BaseModel):
    processing_time_ms: float
    rows_per_second: float
    file_size_kb: float


class Metadata(BaseModel):
    filename: str
    rows_processed: int
    columns_detected: int
    numeric_columns: List[str]
    non_numeric_columns: List[str]
    total_missing_values: int


class ReportResponse(BaseModel):
    metadata: Metadata
    statistics: Dict[str, ColumnStats]
    anomaly_summary: Dict[str, AnomalySummary]
    data_quality: DataQuality
    performance: PerformanceMetrics
