import io
import os

import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import requests
import streamlit as st

API_URL = os.getenv("API_URL", "http://localhost:10000")
SAMPLE_DATA_PATH = "sample_data/sample_M6.csv"

st.set_page_config(
    page_title="IoT Sensor Analytics",
    page_icon="📡",
    layout="wide",
    initial_sidebar_state="expanded",
)


def run_analysis(file_bytes: bytes, filename: str) -> None:
    """Send CSV bytes to the analytics API and store results in session state."""
    try:
        resp = requests.post(
            f"{API_URL}/generateReport",
            files={"file": (filename, file_bytes, "text/csv")},
            timeout=30,
        )
        if resp.status_code == 200:
            st.session_state["report"] = resp.json()
            st.session_state["df"] = pd.read_csv(io.BytesIO(file_bytes))
        else:
            detail = resp.json().get("detail", "Unknown error")
            st.error(f"API error {resp.status_code}: {detail}")
    except requests.exceptions.ConnectionError:
        st.error("Could not reach the analytics API. Is it running?")
    except Exception as exc:
        st.error(f"Unexpected error: {exc}")


# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.title("📡 IoT Analytics")
    st.caption("Sensor telemetry analysis platform")
    st.divider()


    st.divider()

    # Sample dataset button
    st.caption("Quick start")
    if st.button("▶ Run on M6 Dataset", use_container_width=True, type="primary"):
        with st.spinner("Analysing M6 sample dataset..."):
            with open(SAMPLE_DATA_PATH, "rb") as f:
                run_analysis(f.read(), "sample_M6.csv")

    st.divider()

    # Manual upload
    st.caption("Or upload your own CSV")
    uploaded_file = st.file_uploader(
        "Upload sensor CSV",
        type=["csv"],
        help="Telemetry / sensor log datasets",
        label_visibility="collapsed",
    )

    if st.button(
        "Run Analysis",
        use_container_width=True,
        disabled=uploaded_file is None,
    ):
        with st.spinner("Sending data to analytics API..."):
            run_analysis(uploaded_file.getvalue(), uploaded_file.name)

    st.divider()

    if st.button("Clear Results", use_container_width=True):
        st.session_state.pop("report", None)
        st.session_state.pop("df", None)
        st.rerun()

# ── Header ────────────────────────────────────────────────────────────────────
st.title("AI-IoT Sensor Analytics Dashboard")
st.caption("Real-time CSV telemetry analysis and anomaly detection")

# ── Dashboard ─────────────────────────────────────────────────────────────────
if "report" in st.session_state:
    report = st.session_state["report"]
    df: pd.DataFrame = st.session_state["df"]

    meta = report["metadata"]
    stats = report["statistics"]
    anomalies = report["anomaly_summary"]
    quality = report["data_quality"]
    perf = report["performance"]

    numeric_cols = meta["numeric_columns"]
    total_anomalies = sum(v["anomalies_detected"] for v in anomalies.values())

    # ── Overview metrics ──────────────────────────────────────────────────────
    st.subheader("Overview")
    c1, c2, c3, c4, c5, c6 = st.columns(6)
    c1.metric("Rows Processed", f"{meta['rows_processed']:,}")
    c2.metric("Numeric Columns", len(numeric_cols))
    c3.metric("Missing Values", meta["total_missing_values"])
    c4.metric("Duplicate Rows", quality["duplicate_rows"])
    c5.metric("Anomalies Detected", total_anomalies)
    c6.metric("Processing Time", f"{perf['processing_time_ms']} ms")

    st.divider()

    # ── Tabs ──────────────────────────────────────────────────────────────────
    tab_stats, tab_anomaly, tab_viz = st.tabs([
        "📊 Statistics",
        "🚨 Anomaly Detection",
        "📈 Visualizations",
    ])

    # ── Statistics ────────────────────────────────────────────────────────────
    with tab_stats:
        st.subheader("Statistical Summary — Numeric Columns")
        rows = [
            {
                "Column": col,
                "Min": s["min"],
                "Max": s["max"],
                "Mean": s["mean"],
                "Std Dev": s["std"],
                "Kurtosis": s["kurtosis"],
                "Skewness": s["skewness"],
                "P25": s["percentile_25"],
                "Median (P50)": s["percentile_50"],
                "P75": s["percentile_75"],
            }
            for col, s in stats.items()
        ]
        st.dataframe(
            pd.DataFrame(rows).set_index("Column"),
            use_container_width=True,
        )

    # ── Anomaly Detection ─────────────────────────────────────────────────────
    with tab_anomaly:
        st.subheader("Anomaly Detection")
        st.caption("Outliers identified via z-score (threshold: 3σ — values more than 3 standard deviations from the mean)")

        for col, a in anomalies.items():
            with st.expander(f"**{col}**", expanded=True):
                ac1, ac2, ac3 = st.columns(3)
                ac1.metric("Anomalies Detected", a["anomalies_detected"])
                ac2.metric("Anomaly Rate", f"{a['anomaly_percentage']}%")
                if a["anomaly_flag"]:
                    ac3.error(f"⚠ {a['anomaly_flag']}")
                elif a["anomalies_detected"] > 0:
                    ac3.warning("Low-level anomalies — monitor for trend")
                else:
                    ac3.success("✓ No anomalies detected")

    # ── Visualizations ────────────────────────────────────────────────────────
    with tab_viz:
        timestamp_col = next(
            (c for c in meta["non_numeric_columns"]
             if any(k in c.lower() for k in ("time", "date", "ts", "stamp"))),
            None,
        )

        if timestamp_col:
            st.subheader("Sensor Trends Over Time")
            selected = st.multiselect(
                "Select channels to plot",
                numeric_cols,
                default=numeric_cols[:min(3, len(numeric_cols))],
            )
            if selected:
                df_ts = df.copy()
                df_ts[timestamp_col] = pd.to_datetime(df_ts[timestamp_col], errors="coerce")
                fig_ts = px.line(
                    df_ts, x=timestamp_col, y=selected,
                    title="Sensor Readings Over Time",
                    labels={"value": "Reading", "variable": "Channel"},
                )
                fig_ts.update_layout(height=420, xaxis_title="Time", hovermode="x unified")
                st.plotly_chart(fig_ts, use_container_width=True)

        st.subheader("Box Plots — Outlier Visualisation")
        fig_box = go.Figure()
        for col in numeric_cols:
            fig_box.add_trace(go.Box(
                y=df[col].dropna(),
                name=col,
                boxpoints="outliers",
                marker=dict(size=3, opacity=0.5),
            ))
        fig_box.update_layout(
            title="All Numeric Channels — Spread and Outliers",
            height=420,
            showlegend=False,
        )
        st.plotly_chart(fig_box, use_container_width=True)

        st.subheader("Value Distribution")
        hist_col = st.selectbox("Select channel", numeric_cols)
        fig_hist = px.histogram(
            df, x=hist_col, nbins=60,
            title=f"{hist_col} — Reading Distribution",
            marginal="box",
        )
        fig_hist.update_layout(height=380)
        st.plotly_chart(fig_hist, use_container_width=True)


