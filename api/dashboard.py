import streamlit as st
import sqlite3
import pandas as pd
from datetime import datetime, timedelta

DB_PATH = "traffic_manager.db"  # same DB used by FastAPI

# =====================================================
# Database Functions
# =====================================================
def load_logs(limit=200, camera_id=None, day=None, weekday=None, start_day=None, end_day=None):
    conn = sqlite3.connect(DB_PATH)
    query = "SELECT * FROM vehicle_logs"
    filters = []
    params = []

    if camera_id:
        filters.append("camera_id=?")
        params.append(camera_id)
    if day:
        filters.append("DATE(datetime(received_at, 'localtime'))=?")
        params.append(day)
    if start_day and end_day:
        filters.append("DATE(datetime(received_at, 'localtime')) BETWEEN ? AND ?")
        params.extend([start_day, end_day])
    if weekday is not None:  # SQLite: Sunday=0..Saturday=6
        filters.append("strftime('%w', datetime(received_at, 'localtime'))=?")
        params.append(str(weekday))

    if filters:
        query += " WHERE " + " AND ".join(filters)

    query += " ORDER BY id DESC LIMIT ?"
    params.append(limit)

    logs = pd.read_sql_query(query, conn, params=params)
    conn.close()
    return logs


def load_stats(camera_id=None, day=None, weekday=None):
    conn = sqlite3.connect(DB_PATH)
    query = """
        SELECT vehicle_type, MAX(count) as total
        FROM cumulative_counts
    """
    filters = []
    params = []

    if camera_id:
        filters.append("camera_id=?")
        params.append(camera_id)
    if day:
        filters.append("DATE(datetime(updated_at, 'localtime'))=?")
        params.append(day)
    if weekday is not None:  # SQLite: Sunday=0..Saturday=6
        filters.append("strftime('%w', datetime(updated_at, 'localtime'))=?")
        params.append(str(weekday))

    if filters:
        query += " WHERE " + " AND ".join(filters)

    query += " GROUP BY vehicle_type"

    stats = pd.read_sql_query(query, conn, params=params)
    conn.close()
    return stats


def list_camera_ids():
    conn = sqlite3.connect(DB_PATH)
    query = "SELECT DISTINCT camera_id FROM vehicle_logs WHERE camera_id IS NOT NULL ORDER BY camera_id"
    df = pd.read_sql_query(query, conn)
    conn.close()
    return [row for row in df["camera_id"].dropna().tolist()]


def load_weekly_stats(camera_id=None, start_day=None, end_day=None):
    """Compute weekly per-vehicle_type counts from raw logs within [start_day, end_day]."""
    if not (start_day and end_day):
        return pd.DataFrame(columns=["vehicle_type", "total"])
    conn = sqlite3.connect(DB_PATH)
    query = """
        SELECT vehicle_type, COUNT(*) as total
        FROM vehicle_logs
    """
    filters = ["DATE(datetime(received_at, 'localtime')) BETWEEN ? AND ?"]
    params = [start_day, end_day]
    if camera_id:
        filters.append("camera_id=?")
        params.append(camera_id)
    query += " WHERE " + " AND ".join(filters)
    query += " GROUP BY vehicle_type"
    stats = pd.read_sql_query(query, conn, params=params)
    conn.close()
    return stats

# =====================================================
# Streamlit App
# =====================================================
st.set_page_config(page_title="🚦 Traffic Dashboard", layout="wide")
st.title("🚦 Real-time Traffic Dashboard")

# Sidebar filters
st.sidebar.header("🔎 Filters")
camera_options = ["All"] + list_camera_ids()
camera_choice = st.sidebar.selectbox("Camera", options=camera_options, index=0)
camera_id = None if camera_choice == "All" else camera_choice

# Date or Week filter
use_week = st.sidebar.checkbox("Filter by Week", value=False)
day = None
week_start = None
week_end = None
if use_week:
    selected_date = st.sidebar.date_input("Week of (any day in week)", value=datetime.now().date())
    # Compute Monday as start of week (ISO) and Sunday as end
    week_start_dt = selected_date - timedelta(days=(selected_date.weekday()))
    week_end_dt = week_start_dt + timedelta(days=6)
    week_start = week_start_dt.strftime("%Y-%m-%d")
    week_end = week_end_dt.strftime("%Y-%m-%d")
else:
    day = st.sidebar.date_input("Select Date (optional)", value=None)
weekday_filter = st.sidebar.selectbox(
    "Filter by Day of Week",
    ["All", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
    index=0,
)

# UI uses Monday=0..Sunday=6, SQLite uses Sunday=0..Saturday=6
# Convert selected index to SQLite convention: sqlite_w = (ui_w + 1) % 7
ui_weekday = None if weekday_filter == "All" else ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"].index(weekday_filter)
weekday = None if ui_weekday is None else (ui_weekday + 1) % 7

# Convert day to string if selected
day_str = day.strftime("%Y-%m-%d") if (day and not use_week) else None

# Tabs
tab1, tab2, tab3 = st.tabs(["📄 Vehicle Logs", "📊 Stats", "📈 Trends"])

with tab1:
    st.subheader("Recent Vehicle Logs")
    logs = load_logs(
        limit=200,
        camera_id=camera_id or None,
        day=day_str,
        weekday=weekday,
        start_day=week_start,
        end_day=week_end,
    )
    st.dataframe(logs, use_container_width=True)

with tab2:
    st.subheader("Cumulative Vehicle Counts")
    if use_week:
        weekly_stats = load_weekly_stats(camera_id=camera_id or None, start_day=week_start, end_day=week_end)
        if not weekly_stats.empty:
            st.bar_chart(weekly_stats.set_index("vehicle_type")["total"])
        st.dataframe(weekly_stats)
    else:
        stats = load_stats(camera_id=camera_id or None, day=day_str, weekday=weekday)
        if not stats.empty:
            st.bar_chart(stats.set_index("vehicle_type")["total"])
        st.dataframe(stats)

with tab3:
    st.subheader("Trends Over Time")
    logs = load_logs(
        limit=1000,
        camera_id=camera_id or None,
        day=day_str,
        weekday=weekday,
        start_day=week_start,
        end_day=week_end,
    )
    if not logs.empty:
        logs["received_at"] = pd.to_datetime(logs["received_at"])
        logs["minute"] = logs["received_at"].dt.floor("min")
        trend = logs.groupby(["minute", "vehicle_type"]).size().reset_index(name="count")

        for v_type in trend["vehicle_type"].unique():
            st.line_chart(
                trend[trend["vehicle_type"] == v_type].set_index("minute")["count"],
                height=200,
            )
