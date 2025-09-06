# dashboard.py
import dashboard as st
import pandas as pd
from pathlib import Path
from datetime import datetime
import streamlit as st

EXCEL_DIR = "exports"

def latest_excel():
    files = sorted(Path(EXCEL_DIR).glob("smart_tshirt_*.xlsx"))
    return files[-1] if files else None

st.title("👕 Smart T-Shirt Live Dashboard")

xlsx_path = latest_excel()
if not xlsx_path:
    st.warning("⚠️ No Excel file found yet. Run your logger script first.")
else:
    st.success(f"📂 Showing data from {xlsx_path.name}")

    df = pd.read_excel(xlsx_path, sheet_name="measurements")

    # Show raw data
    st.subheader("📋 Latest Measurements")
    st.dataframe(df.tail(20))  # show last 20 rows

    # Charts
    st.subheader("📈 ECG over Time")
    st.line_chart(df[["device_ts_sec", "ecg"]].set_index("device_ts_sec"))

    if "bpm" in df:
        st.subheader("❤️ BPM over Time")
        st.line_chart(df[["device_ts_sec", "bpm"]].set_index("device_ts_sec"))

    if "temperature_c" in df:
        st.subheader("🌡️ Temperature over Time")
        st.line_chart(df[["device_ts_sec", "temperature_c"]].set_index("device_ts_sec"))

    if "humidity_pct" in df:
        st.subheader("💧 Humidity over Time")
        st.line_chart(df[["device_ts_sec", "humidity_pct"]].set_index("device_ts_sec"))
