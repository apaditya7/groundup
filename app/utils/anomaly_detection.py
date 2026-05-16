import numpy as np
import pandas as pd
from scipy import stats

from app.models.response_models import AnomalySummary

# Columns where more than this share of readings are outliers likely have sensor issues
HIGH_ANOMALY_RATE_THRESHOLD = 20.0  # percent


def detect_anomalies(series: pd.Series, z_threshold: float = 3.0) -> AnomalySummary:
    clean = series.dropna()

    if len(clean) < 3:
        return AnomalySummary(anomalies_detected=0, anomaly_percentage=0.0)

    z_scores = np.abs(stats.zscore(clean))
    anomaly_count = int((z_scores > z_threshold).sum())
    anomaly_pct = round(anomaly_count / len(clean) * 100, 2)

    flag = None
    if anomaly_pct > HIGH_ANOMALY_RATE_THRESHOLD:
        flag = "high_anomaly_rate — possible sensor drift or persistent data quality issue"

    return AnomalySummary(
        anomalies_detected=anomaly_count,
        anomaly_percentage=anomaly_pct,
        anomaly_flag=flag,
    )
