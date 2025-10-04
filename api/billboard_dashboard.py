import streamlit as st
import sqlite3
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
from typing import Dict, List, Optional

DB_PATH = "traffic_manager.db"

# =====================================================
# Database Functions for Billboard Analytics
# =====================================================

def get_locations():
    """Get all billboard locations with details"""
    conn = sqlite3.connect(DB_PATH)
    query = """
        SELECT DISTINCT 
            vl.camera_id,
            bl.location_name,
            bl.address,
            bl.city,
            bl.state
        FROM vehicle_logs vl
        LEFT JOIN billboard_locations bl ON vl.camera_id = bl.camera_id
        WHERE vl.camera_id IS NOT NULL 
        ORDER BY vl.camera_id
    """
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df

def get_location_details(camera_id: str):
    """Get detailed location information for a camera"""
    conn = sqlite3.connect(DB_PATH)
    query = """
        SELECT location_name, address, city, state, billboard_id
        FROM billboard_locations 
        WHERE camera_id = ?
    """
    df = pd.read_sql_query(query, conn, params=[camera_id])
    conn.close()
    return df.iloc[0] if not df.empty else None

def get_weekly_metrics(location_id: str, start_date: str, end_date: str) -> Dict:
    """Get comprehensive weekly metrics for a billboard location"""
    conn = sqlite3.connect(DB_PATH)
    
    # Total vehicle count for the week
    vehicle_query = """
        SELECT vehicle_type, COUNT(*) as count
        FROM vehicle_logs 
        WHERE camera_id = ? 
        AND DATE(datetime(received_at, 'localtime')) BETWEEN ? AND ?
        GROUP BY vehicle_type
    """
    vehicle_data = pd.read_sql_query(vehicle_query, conn, params=[location_id, start_date, end_date])
    
    # Total pedestrian count (assuming pedestrian detection is added)
    pedestrian_query = """
        SELECT COUNT(*) as pedestrian_count
        FROM vehicle_logs 
        WHERE camera_id = ? 
        AND vehicle_type = 'person'
        AND DATE(datetime(received_at, 'localtime')) BETWEEN ? AND ?
    """
    pedestrian_data = pd.read_sql_query(pedestrian_query, conn, params=[location_id, start_date, end_date])
    
    # Daily breakdown for the week
    daily_query = """
        SELECT 
            DATE(datetime(received_at, 'localtime')) as date,
            vehicle_type,
            COUNT(*) as count
        FROM vehicle_logs 
        WHERE camera_id = ? 
        AND DATE(datetime(received_at, 'localtime')) BETWEEN ? AND ?
        GROUP BY DATE(datetime(received_at, 'localtime')), vehicle_type
        ORDER BY date
    """
    daily_data = pd.read_sql_query(daily_query, conn, params=[location_id, start_date, end_date])
    
    conn.close()
    
    return {
        'vehicle_breakdown': vehicle_data,
        'pedestrian_count': pedestrian_data['pedestrian_count'].iloc[0] if not pedestrian_data.empty else 0,
        'daily_data': daily_data
    }

def get_daily_averages(location_id: str) -> Dict:
    """Get continuous average counts for each day of the week (all historical data)"""
    conn = sqlite3.connect(DB_PATH)
    
    # Get ALL historical data for continuous averages
    query = """
        SELECT 
            strftime('%w', datetime(received_at, 'localtime')) as day_of_week,
            vehicle_type,
            COUNT(*) as count
        FROM vehicle_logs 
        WHERE camera_id = ? 
        GROUP BY strftime('%w', datetime(received_at, 'localtime')), vehicle_type
    """
    
    data = pd.read_sql_query(query, conn, params=[location_id])
    conn.close()
    
    # Convert SQLite day format (0=Sunday) to readable format
    day_names = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']
    data['day_name'] = data['day_of_week'].astype(int).map(lambda x: day_names[x])
    
    # Calculate continuous averages (all historical data)
    if not data.empty:
        avg_data = data.groupby(['day_name', 'vehicle_type'])['count'].mean().reset_index()
        return avg_data
    else:
        return pd.DataFrame(columns=['day_name', 'vehicle_type', 'count'])

def get_continuous_weekly_averages(location_id: str) -> Dict:
    """Get continuous weekly averages (all historical data)"""
    conn = sqlite3.connect(DB_PATH)
    
    # Get all historical data grouped by week
    query = """
        SELECT 
            strftime('%Y-%W', datetime(received_at, 'localtime')) as week,
            vehicle_type,
            COUNT(*) as count
        FROM vehicle_logs 
        WHERE camera_id = ? 
        GROUP BY strftime('%Y-%W', datetime(received_at, 'localtime')), vehicle_type
        ORDER BY week
    """
    
    data = pd.read_sql_query(query, conn, params=[location_id])
    conn.close()
    
    if not data.empty:
        # Calculate average vehicles per week for each vehicle type
        weekly_avg = data.groupby('vehicle_type')['count'].mean().reset_index()
        weekly_avg.columns = ['vehicle_type', 'avg_per_week']
        return weekly_avg
    else:
        return pd.DataFrame(columns=['vehicle_type', 'avg_per_week'])

def get_weekly_trends(location_id: str, weeks_back: int = 8) -> pd.DataFrame:
    """Get weekly trends over time"""
    conn = sqlite3.connect(DB_PATH)
    
    end_date = datetime.now().date()
    start_date = end_date - timedelta(weeks=weeks_back)
    
    query = """
        SELECT 
            DATE(datetime(received_at, 'localtime')) as date,
            vehicle_type,
            COUNT(*) as count
        FROM vehicle_logs 
        WHERE camera_id = ? 
        AND DATE(datetime(received_at, 'localtime')) BETWEEN ? AND ?
        GROUP BY DATE(datetime(received_at, 'localtime')), vehicle_type
        ORDER BY date
    """
    
    data = pd.read_sql_query(query, conn, params=[location_id, start_date.strftime('%Y-%m-%d'), end_date.strftime('%Y-%m-%d')])
    conn.close()
    
    return data

# =====================================================
# Billboard Analytics Dashboard
# =====================================================

st.set_page_config(
    page_title="📊 Billboard Analytics Dashboard", 
    layout="wide",
    initial_sidebar_state="expanded"
)

st.title("📊 Billboard Performance Analytics")
st.markdown("**Real-time traffic metrics for billboard locations**")

# Sidebar
st.sidebar.header("🎯 Location & Time Selection")

# Location selection
locations_df = get_locations()
if locations_df.empty:
    st.error("No camera locations found. Please ensure data is being collected.")
    st.stop()

# Create display names for locations
location_options = []
for _, row in locations_df.iterrows():
    if pd.notna(row['location_name']):
        display_name = f"{row['location_name']} ({row['camera_id']})"
    else:
        display_name = f"{row['camera_id']} (No location details)"
    location_options.append(display_name)

selected_display = st.sidebar.selectbox(
    "Select Billboard Location",
    location_options,
    help="Each location represents one billboard with its monitoring camera"
)

# Extract camera_id from selection
selected_location = selected_display.split(' (')[0] if ' (' in selected_display else selected_display
if ' (' in selected_display:
    selected_location = selected_display.split(' (')[1].rstrip(')')

# Time period selection
time_period = st.sidebar.selectbox(
    "Select Time Period",
    ["This Week", "Last Week", "Custom Week", "Last 4 Weeks"],
    index=0
)

# Calculate date ranges
today = datetime.now().date()
if time_period == "This Week":
    # Monday to Sunday of current week
    monday = today - timedelta(days=today.weekday())
    sunday = monday + timedelta(days=6)
    start_date = monday.strftime('%Y-%m-%d')
    end_date = sunday.strftime('%Y-%m-%d')
elif time_period == "Last Week":
    # Previous Monday to Sunday
    last_monday = today - timedelta(days=today.weekday() + 7)
    last_sunday = last_monday + timedelta(days=6)
    start_date = last_monday.strftime('%Y-%m-%d')
    end_date = last_sunday.strftime('%Y-%m-%d')
elif time_period == "Custom Week":
    selected_date = st.sidebar.date_input("Select any day in the week", value=today)
    week_start = selected_date - timedelta(days=selected_date.weekday())
    week_end = week_start + timedelta(days=6)
    start_date = week_start.strftime('%Y-%m-%d')
    end_date = week_end.strftime('%Y-%m-%d')
else:  # Last 4 Weeks
    start_date = (today - timedelta(weeks=4)).strftime('%Y-%m-%d')
    end_date = today.strftime('%Y-%m-%d')

# Display selected period
st.sidebar.info(f"**Selected Period:** {start_date} to {end_date}")

# Main Dashboard
# Get location details
location_details = get_location_details(selected_location)
if location_details is not None:
    st.header(f"📍 {location_details['location_name']}")
    st.subheader(f"🏢 {location_details['address']}, {location_details['city']}, {location_details['state']}")
    st.caption(f"📷 Camera ID: {selected_location} | 🆔 Billboard ID: {location_details['billboard_id']}")
else:
    st.header(f"📍 Location: {selected_location}")
    st.warning("Location details not found in database")

# Get metrics
metrics = get_weekly_metrics(selected_location, start_date, end_date)

# Key Metrics Row
col1, col2, col3, col4 = st.columns(4)

# Total vehicles this week
total_vehicles = metrics['vehicle_breakdown']['count'].sum() if not metrics['vehicle_breakdown'].empty else 0
col1.metric("🚗 Total Vehicles (This Week)", f"{total_vehicles:,}")

# Total pedestrians this week
col2.metric("🚶 Total Pedestrians (This Week)", f"{metrics['pedestrian_count']:,}")

# Peak day
if not metrics['daily_data'].empty:
    daily_totals = metrics['daily_data'].groupby('date')['count'].sum()
    peak_day = daily_totals.idxmax()
    peak_count = daily_totals.max()
    col3.metric("📈 Peak Day (This Week)", f"{peak_count:,} vehicles", f"on {peak_day}")
else:
    col3.metric("📈 Peak Day (This Week)", "No data")

# Average per day
if not metrics['daily_data'].empty:
    avg_per_day = total_vehicles / 7
    col4.metric("📊 Daily Average (This Week)", f"{avg_per_day:.1f} vehicles/day")
else:
    col4.metric("📊 Daily Average (This Week)", "No data")

# Continuous Metrics Row
st.subheader("🔄 Continuous Historical Averages")
col1, col2, col3, col4 = st.columns(4)

# Get continuous averages
continuous_weekly = get_continuous_weekly_averages(selected_location)
continuous_daily = get_daily_averages(selected_location)

# Continuous weekly average
if not continuous_weekly.empty:
    total_weekly_avg = continuous_weekly['avg_per_week'].sum()
    col1.metric("📈 Avg Vehicles/Week (All Time)", f"{total_weekly_avg:.1f}")
else:
    col1.metric("📈 Avg Vehicles/Week (All Time)", "No data")

# Continuous daily average
if not continuous_daily.empty:
    total_daily_avg = continuous_daily.groupby('day_name', observed=True)['count'].sum().mean()
    col2.metric("📊 Avg Vehicles/Day (All Time)", f"{total_daily_avg:.1f}")
else:
    col2.metric("📊 Avg Vehicles/Day (All Time)", "No data")

# Best performing day
if not continuous_daily.empty:
    daily_totals = continuous_daily.groupby('day_name', observed=True)['count'].sum()
    best_day = daily_totals.idxmax()
    best_count = daily_totals.max()
    col3.metric("🏆 Best Day (All Time)", f"{best_count:.1f} avg", f"{best_day}")
else:
    col3.metric("🏆 Best Day (All Time)", "No data")

# Data points
if not continuous_daily.empty:
    total_data_points = continuous_daily['count'].sum()
    col4.metric("📊 Total Data Points", f"{total_data_points:,}")
else:
    col4.metric("📊 Total Data Points", "No data")

# Vehicle Type Breakdown
st.subheader("🚗 Vehicle Type Breakdown")
if not metrics['vehicle_breakdown'].empty:
    col1, col2 = st.columns([2, 1])
    
    with col1:
        # Pie chart
        fig_pie = px.pie(
            metrics['vehicle_breakdown'], 
            values='count', 
            names='vehicle_type',
            title="Vehicle Distribution",
            color_discrete_sequence=px.colors.qualitative.Set3
        )
        st.plotly_chart(fig_pie, use_container_width=True)
    
    with col2:
        # Bar chart
        fig_bar = px.bar(
            metrics['vehicle_breakdown'], 
            x='vehicle_type', 
            y='count',
            title="Vehicle Counts by Type",
            color='vehicle_type',
            color_discrete_sequence=px.colors.qualitative.Set3
        )
        fig_bar.update_layout(showlegend=False)
        st.plotly_chart(fig_bar, use_container_width=True)
        
        # Data table
        st.dataframe(
            metrics['vehicle_breakdown'].set_index('vehicle_type'),
            width='stretch'
        )
else:
    st.warning("No vehicle data available for the selected period.")

# Daily Trends
st.subheader("📈 Daily Trends")
if not metrics['daily_data'].empty:
    # Pivot data for better visualization
    daily_pivot = metrics['daily_data'].pivot(index='date', columns='vehicle_type', values='count').fillna(0)
    
    # Line chart
    fig_line = px.line(
        daily_pivot.reset_index(), 
        x='date', 
        y=daily_pivot.columns,
        title="Daily Vehicle Counts",
        labels={'value': 'Count', 'date': 'Date'}
    )
    st.plotly_chart(fig_line, use_container_width=True)
    
    # Daily totals table
    daily_totals = metrics['daily_data'].groupby('date')['count'].sum().reset_index()
    daily_totals.columns = ['Date', 'Total Vehicles']
    st.dataframe(daily_totals, width='stretch')
else:
    st.warning("No daily trend data available.")

# Continuous Weekly Averages
st.subheader("📈 Continuous Weekly Averages (All Historical Data)")
weekly_avg = get_continuous_weekly_averages(selected_location)

if not weekly_avg.empty:
    col1, col2 = st.columns([2, 1])
    
    with col1:
        # Bar chart for weekly averages
        fig_weekly = px.bar(
            weekly_avg, 
            x='vehicle_type', 
            y='avg_per_week',
            title="Average Vehicles per Week (Continuous)",
            color='vehicle_type',
            color_discrete_sequence=px.colors.qualitative.Set2
        )
        fig_weekly.update_layout(showlegend=False)
        st.plotly_chart(fig_weekly, use_container_width=True)
    
    with col2:
        # Data table
        st.dataframe(weekly_avg, width='stretch')
        
        # Total weekly average
        total_weekly = weekly_avg['avg_per_week'].sum()
        st.metric("📊 Total Avg/Week", f"{total_weekly:.1f} vehicles")
else:
    st.warning("No historical data available for weekly averages.")

# Continuous Daily Averages by Day of Week
st.subheader("📅 Continuous Daily Averages by Day of Week (All Historical Data)")
daily_averages = get_daily_averages(selected_location)

if not daily_averages.empty:
    # Create day order for proper sorting
    day_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    daily_averages['day_name'] = pd.Categorical(daily_averages['day_name'], categories=day_order, ordered=True)
    daily_averages = daily_averages.sort_values('day_name')
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        # Bar chart for continuous daily averages
        fig_avg = px.bar(
            daily_averages, 
            x='day_name', 
            y='count',
            color='vehicle_type',
            title="Continuous Daily Averages (All Historical Data)",
            labels={'count': 'Average Count', 'day_name': 'Day of Week'}
        )
        st.plotly_chart(fig_avg, use_container_width=True)
    
    with col2:
        # Pivot table for averages
        avg_pivot = daily_averages.pivot(index='day_name', columns='vehicle_type', values='count').fillna(0)
        st.dataframe(avg_pivot, width='stretch')
        
        # Show total daily average
        total_daily = daily_averages.groupby('day_name', observed=True)['count'].sum().mean()
        st.metric("📊 Avg Daily Total", f"{total_daily:.1f} vehicles")
else:
    st.warning("No historical data available for daily averages.")

# Historical Trends
st.subheader("📈 Historical Trends (Last 8 Weeks)")
trends_data = get_weekly_trends(selected_location, weeks_back=8)

if not trends_data.empty:
    # Group by week and vehicle type
    trends_data['date'] = pd.to_datetime(trends_data['date'])
    trends_data['week'] = trends_data['date'].dt.to_period('W-MON')
    weekly_trends = trends_data.groupby(['week', 'vehicle_type'])['count'].sum().reset_index()
    weekly_trends['week_str'] = weekly_trends['week'].astype(str)
    
    # Line chart for trends
    fig_trends = px.line(
        weekly_trends, 
        x='week_str', 
        y='count',
        color='vehicle_type',
        title="Weekly Vehicle Counts Over Time",
        labels={'count': 'Count', 'week_str': 'Week'}
    )
    fig_trends.update_xaxes(tickangle=45)
    st.plotly_chart(fig_trends, use_container_width=True)
    
    # Weekly totals
    weekly_totals = weekly_trends.groupby('week')['count'].sum().reset_index()
    weekly_totals['week_str'] = weekly_totals['week'].astype(str)
    st.dataframe(weekly_totals, width='stretch')
else:
    st.warning("No historical trend data available.")

# Footer
st.markdown("---")
st.markdown("**💡 Analytics Features:**")
st.markdown("- **Continuous Averages**: All calculations include ALL historical data for accurate long-term trends")
st.markdown("- **Daily Patterns**: Monday-Sunday averages that improve with more data")
st.markdown("- **Weekly Trends**: Rolling weekly averages that accumulate over time")
st.markdown("- **Real-time Data**: 24/7 collection for comprehensive billboard performance metrics")
st.markdown("- **Location-based**: Each camera monitors one specific billboard location")
