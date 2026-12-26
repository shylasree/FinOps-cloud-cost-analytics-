from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
import streamlit as st
from sklearn.ensemble import IsolationForest, RandomForestRegressor
from sklearn.preprocessing import LabelEncoder

st.set_page_config(page_title="FinOpsFlow AI Dashboard", page_icon="🚀", layout="wide")

st.title("🚀 FinOpsFlow AI — Real-Time Cloud Cost Analytics & Predictor")
st.caption("Powered by DuckDB • Apache Parquet • Isolation Forest • Random Forest ML")

parquet_path = Path("data/processed/focus_cloud_costs.parquet")
report_path = Path("reports/finops_summary.md")

if not parquet_path.exists():
    st.error("Parquet file found illa! First run: `python src/transform_to_parquet.py`")
    st.stop()


@st.cache_data
def load_parquet_data(path_str: str) -> pd.DataFrame:
    con = duckdb.connect()
    try:
        return con.execute(f"SELECT * FROM '{path_str}'").fetchdf()
    finally:
        con.close()


df = load_parquet_data(parquet_path.as_posix())

# Auto-detect key columns safely
cost_col = next((c for c in df.columns if "cost" in c.lower()), None)
provider_col = next((c for c in df.columns if "provider" in c.lower()), None)
date_col = next((c for c in df.columns if "date" in c.lower() or "time" in c.lower()), None)
service_col = next((c for c in df.columns if "service" in c.lower()), None)

if not cost_col or not provider_col:
    st.error("Required cost/provider columns Parquet dataset-la kidaikkala.")
    st.stop()

df[cost_col] = pd.to_numeric(df[cost_col], errors="coerce").fillna(0)
if date_col:
    df[date_col] = pd.to_datetime(df[date_col], errors="coerce")

# Sidebar Filters
st.sidebar.header("🎛️ Live Dashboard Filters")
selected_providers = st.sidebar.multiselect(
    "Select Cloud Providers",
    options=sorted(df[provider_col].dropna().astype(str).unique()),
    default=sorted(df[provider_col].dropna().astype(str).unique()),
)
filtered_df = df[df[provider_col].astype(str).isin(selected_providers)].copy()

if filtered_df.empty:
    st.warning("At least oru cloud provider select pannunga.")
    st.stop()

# Navigation Tabs
tab1, tab2, tab3, tab4 = st.tabs([
    "📊 Overview & Live Analytics",
    "🤖 AI Cost & Anomaly Predictor",
    "🚨 ML Anomaly Detection",
    "💡 What-If Savings Simulator",
])

# --- TAB 1: Overview ---
with tab1:
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Records", f"{len(filtered_df):,}")
    col2.metric("Total Cloud Cost", f"${filtered_df[cost_col].sum():,.2f}")
    col3.metric("Average Daily/Item Cost", f"${filtered_df[cost_col].mean():,.2f}")
    col4.metric("Cloud Providers", filtered_df[provider_col].nunique())

    st.divider()
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("💰 Total Cost by Provider")
        st.bar_chart(filtered_df.groupby(provider_col)[cost_col].sum().sort_values(ascending=False))
    with c2:
        if date_col and filtered_df[date_col].notna().any():
            st.subheader("📈 Cost Trend Over Time")
            trend = filtered_df.groupby(filtered_df[date_col].dt.date)[cost_col].sum()
            st.line_chart(trend)
        elif service_col:
            st.subheader("🧩 Top Services by Cost")
            st.bar_chart(
                filtered_df.groupby(service_col)[cost_col]
                .sum()
                .sort_values(ascending=False)
                .head(10)
            )

    if report_path.exists():
        with st.expander("📝 View Automated Pipeline Report"):
            st.markdown(report_path.read_text(encoding="utf-8"))

# --- TAB 2: Interactive ML Predictor (User Input) ---
with tab2:
    st.subheader("🤖 Predict Cloud Cost & Anomaly Risk (User Input)")
    st.write("Provider & Service select panni daily cost-ai instant-aa predict pannunga:")

    ml_df = df.copy()
    le_prov = LabelEncoder()
    ml_df["prov_enc"] = le_prov.fit_transform(ml_df[provider_col].astype(str))

    features = ["prov_enc"]
    le_serv = None
    if service_col:
        le_serv = LabelEncoder()
        ml_df["serv_enc"] = le_serv.fit_transform(ml_df[service_col].astype(str))
        features.append("serv_enc")
    if date_col and ml_df[date_col].notna().any():
        ml_df["day_of_week"] = ml_df[date_col].dt.dayofweek.fillna(0)
        features.append("day_of_week")

    X = ml_df[features]
    y = ml_df[cost_col]
    model = RandomForestRegressor(n_estimators=50, random_state=42)
    model.fit(X, y)

    p_col1, p_col2, p_col3 = st.columns(3)
    with p_col1:
        in_prov = st.selectbox("Cloud Provider", options=sorted(df[provider_col].astype(str).unique()))
    with p_col2:
        if service_col and le_serv is not None:
            in_serv = st.selectbox("Service", options=sorted(df[service_col].astype(str).unique()))
        else:
            in_serv = None
    with p_col3:
        usage_multiplier = st.slider("Expected Usage Scale (1.0x = Normal)", 0.5, 3.0, 1.0, 0.1)

    if st.button("🔮 Predict Cost & Risk", type="primary"):
        inp = {"prov_enc": [le_prov.transform([in_prov])[0]]}
        if service_col and le_serv is not None and in_serv is not None:
            inp["serv_enc"] = [le_serv.transform([in_serv])[0]]
        if "day_of_week" in features:
            inp["day_of_week"] = [2]

        pred_cost = float(model.predict(pd.DataFrame(inp))[0]) * usage_multiplier
        avg_cost = float(df[df[provider_col].astype(str) == in_prov][cost_col].mean())

        st.metric(
            "Predicted Daily/Record Cost",
            f"${pred_cost:,.2f}",
            delta=f"{((pred_cost - avg_cost) / max(avg_cost, 1.0)) * 100:.1f}% vs avg",
        )
        if pred_cost > 1.5 * avg_cost:
            st.error("⚠️ High Anomaly Risk! Intha usage scale-la billing spike aaga chance irukku.")
        else:
            st.success("✅ Normal Spend Range. Budget threshold-kulla irukku.")

# --- TAB 3: Isolation Forest Anomaly Detection ---
with tab3:
    st.subheader("🚨 Unsupervised ML Anomaly Detection (Isolation Forest)")
    contamination = st.slider("Anomaly Sensitivity", 0.01, 0.20, 0.05, 0.01)

    iso = IsolationForest(contamination=contamination, random_state=42)
    filtered_df["anomaly"] = iso.fit_predict(filtered_df[[cost_col]])
    anomalies = filtered_df[filtered_df["anomaly"] == -1].sort_values(by=cost_col, ascending=False)

    st.metric("ML Detected Anomalies", len(anomalies))
    st.dataframe(anomalies.drop(columns=["anomaly"]).head(50), use_container_width=True)

    csv_bytes = anomalies.drop(columns=["anomaly"]).to_csv(index=False).encode("utf-8")
    st.download_button(
        "⬇️ Download Anomaly Report (CSV)",
        data=csv_bytes,
        file_name="finops_ml_anomalies.csv",
        mime="text/csv",
    )

# --- TAB 4: What-If Savings Simulator ---
with tab4:
    st.subheader("💡 Cloud Optimization 'What-If' Savings Simulator")
    total_cost = float(filtered_df[cost_col].sum())

    s1, s2 = st.columns(2)
    with s1:
        ri_shift = st.slider("Shift On-Demand to Reserved Instances (%)", 0, 80, 30)
    with s2:
        idle_cut = st.slider("Shutdown Idle Dev/Test Resources (%)", 0, 50, 15)

    estimated_savings = total_cost * ((ri_shift / 100) * 0.30 + (idle_cut / 100) * 0.50)
    new_cost = max(total_cost - estimated_savings, 0.0)

    m1, m2, m3 = st.columns(3)
    m1.metric("Current Total Spend", f"${total_cost:,.2f}")
    m2.metric("Projected Optimized Spend", f"${new_cost:,.2f}")
    m3.metric(
        "Estimated Total Savings",
        f"${estimated_savings:,.2f}",
        delta=f"-{(estimated_savings / max(total_cost, 1.0)) * 100:.1f}%",
    )