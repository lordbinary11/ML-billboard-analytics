# 📊 Billboard Analytics Dashboard

A comprehensive traffic analytics system for billboard companies to monitor and analyze vehicle and pedestrian traffic at their billboard locations with continuous rolling averages and professional location management.

## 🎯 Features

### For Billboard Companies
- **Location-based Analytics**: Each camera monitors one billboard location
- **Professional Location Display**: Real location names and addresses instead of camera IDs
- **Weekly Metrics**: Monday-Sunday 24/7 data collection
- **Vehicle & Pedestrian Tracking**: Complete traffic analysis
- **Continuous Rolling Averages**: Historical data that improves over time
- **Daily Averages**: Monday-Sunday patterns that accumulate
- **Weekly Averages**: Rolling weekly performance metrics
- **Historical Trends**: Long-term performance analysis

### Dashboard Metrics
1. **Total Vehicle Count per Week** (Mon-Sun 24/7)
2. **Total Pedestrian Count per Week** (NEW!)
3. **Vehicle Type Breakdown**:
   - Cars
   - Trucks
   - Buses
   - Motorcycles
   - Pedestrians (NEW!)
4. **Continuous Daily Averages** for each day of the week (all historical data)
5. **Continuous Weekly Averages** (all historical data)
6. **Peak Traffic Analysis**
7. **Location-specific Analytics** with professional display

## 🏗️ System Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Camera 1      │    │   Camera 2      │    │   Camera N      │
│   (Billboard A) │    │   (Billboard B)  │    │   (Billboard N) │
└─────────┬───────┘    └─────────┬───────┘    └─────────┬───────┘
          │                      │                      │
          └──────────────────────┼──────────────────────┘
                                 │
                    ┌─────────────▼─────────────┐
                    │     Central Server         │
                    │   (FastAPI + SQLite)      │
                    └─────────────┬─────────────┘
                                  │
                    ┌─────────────▼─────────────┐
                    │   Streamlit Dashboard     │
                    │   (Billboard Analytics)   │
                    └───────────────────────────┘
```

## 📁 Project Structure

```
project-x/
├── Scripts/
│   └── worker_node.py          # Camera monitoring script
├── api/
│   ├── manager_api.py          # FastAPI server for data ingestion
│   ├── billboard_dashboard.py  # Main Streamlit dashboard
│   ├── setup_sample_locations.py # Sample data setup
│   └── traffic_manager.db      # SQLite database
├── data/
│   └── *.mp4                   # Video files for testing
└── requirements_dashboard.txt   # Python dependencies
```

## 🚀 Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements_dashboard.txt
```

### 2. Setup Sample Data
```bash
cd api
python setup_sample_locations.py
```

### 3. Start the API Server
```bash
cd api
uvicorn manager_api:app --reload
# Server runs on http://127.0.0.1:5000
```

### 4. Start the Dashboard
```bash
cd api
streamlit run billboard_dashboard.py
# Dashboard runs on http://localhost:8501
```

### 5. Run Camera Monitoring
```bash
python Scripts/worker_node.py
```

## 📊 Dashboard Features

### Professional Location Management
- **Real Location Names**: "Times Square Billboard" instead of "cam01"
- **Complete Addresses**: Full address with city and state
- **Billboard IDs**: Business reference for each location
- **Location Selection**: User-friendly dropdown with location names

### Time Period Analysis
- **This Week**: Current Monday-Sunday
- **Last Week**: Previous Monday-Sunday  
- **Custom Week**: Select any week
- **Last 4 Weeks**: Historical comparison

### Key Metrics Display
- **Current Week Metrics**: This week's performance
- **Continuous Historical Averages**: All-time data
- **Total Vehicles**: Weekly vehicle count
- **Total Pedestrians**: Weekly pedestrian count (NEW!)
- **Peak Day**: Highest traffic day
- **Daily Average**: Average vehicles per day

### Continuous Analytics (NEW!)
- **Rolling Daily Averages**: Monday-Sunday patterns that improve over time
- **Rolling Weekly Averages**: Weekly performance that accumulates
- **All Historical Data**: Uses every data point for accuracy
- **Best Performing Day**: Based on all historical data

### Visualizations
1. **Vehicle Type Pie Chart**: Distribution of vehicle types
2. **Daily Trends**: Line chart showing daily counts
3. **Continuous Daily Averages**: Bar chart by day of week (all time)
4. **Continuous Weekly Averages**: Rolling weekly performance
5. **Historical Trends**: Long-term performance

## 🗄️ Database Schema

### `billboard_locations`
- `billboard_id`: Unique billboard identifier
- `location_name`: Human-readable location name
- `camera_id`: Associated camera ID
- `address`, `city`, `state`: Location details
- `latitude`, `longitude`: GPS coordinates

### `vehicle_logs`
- `track_id`: Unique vehicle tracking ID
- `vehicle_type`: Type of vehicle/pedestrian detected (car, truck, bus, motorcycle, bicycle, person)
- `camera_id`: Source camera
- `location_name`: Human-readable location name
- `billboard_id`: Associated billboard identifier
- `timestamp`: Detection time
- `received_at`: Server processing time

### `weekly_metrics`
- Pre-computed weekly aggregations
- Performance optimization for dashboard
- Historical trend data

## 🔧 Configuration

### Camera Setup
Each camera should be configured with:
- Unique `camera_id`
- Associated `billboard_id`
- Location metadata

### Worker Node Configuration
```python
# In worker_node.py
VIDEO_SOURCE = "data/vid3.mp4"  # or camera index
SERVER_URL = "http://127.0.0.1:5000/ingest"
```

## 📈 Analytics Use Cases

### For Billboard Companies
1. **Performance Comparison**: Compare traffic across locations
2. **Peak Time Analysis**: Identify best advertising times
3. **ROI Calculation**: Traffic data for pricing
4. **Location Optimization**: Data-driven site selection
5. **Continuous Monitoring**: Rolling averages that improve over time
6. **Professional Client Portal**: Real location names and addresses

### For Advertisers
1. **Audience Insights**: Vehicle and pedestrian demographics
2. **Traffic Patterns**: Daily/weekly trends with historical accuracy
3. **Location Performance**: Choose optimal billboards
4. **Campaign Timing**: Schedule based on continuous traffic data
5. **Foot Traffic Analysis**: Pedestrian vs vehicle traffic ratios
6. **Long-term Trends**: Continuous averages for better predictions

### Continuous Analytics Benefits
1. **Accurate Predictions**: More data = better averages
2. **Seasonal Patterns**: Long-term trend identification
3. **Performance Tracking**: Rolling metrics that improve over time
4. **Data-Driven Decisions**: Historical accuracy for business planning

## 🛠️ Customization

### Adding New Vehicle Types
```python
# In worker_node.py
vehicle_classes = ["car", "motorcycle", "bus", "truck", "bicycle", "person"]
```

### Adding New Locations
```python
# Use setup_sample_locations.py as template
# Add new locations to billboard_locations table
```

### Custom Metrics
- Modify `billboard_dashboard.py` for additional metrics
- Add new database tables for custom data
- Extend API endpoints for new features

## 🔍 Troubleshooting

### Common Issues
1. **No data showing**: Check camera_id matches between worker and database
2. **Dashboard not loading**: Ensure API server is running
3. **Missing locations**: Run `setup_sample_locations.py`

### Performance Optimization
- Use weekly aggregations for large datasets
- Implement data archiving for old records
- Consider database indexing for large deployments

## 📞 Support

For technical support or feature requests, please refer to the project documentation or contact the development team.

## 🆕 Latest Updates

### ✅ **New Features Added:**
1. **Pedestrian Detection**: Now tracks foot traffic alongside vehicles
2. **Professional Location Display**: Real location names and addresses
3. **Continuous Rolling Averages**: Historical data that improves over time
4. **Enhanced Database Schema**: Location and billboard ID tracking
5. **Improved Dashboard**: User-friendly location selection and display

### 🔄 **Continuous Analytics:**
- **Daily Averages**: Monday-Sunday patterns that accumulate
- **Weekly Averages**: Rolling weekly performance metrics
- **All Historical Data**: Uses every data point for accuracy
- **Best Performing Day**: Based on complete historical data

### 📊 **Professional Features:**
- **Location Names**: "Times Square Billboard" instead of "cam01"
- **Complete Addresses**: Full location details for clients
- **Billboard IDs**: Business reference for each location
- **User-Friendly Interface**: Professional client portal

---

**🎯 Perfect for billboard companies looking to provide comprehensive, data-driven insights to their clients with continuous rolling averages and professional location management!**
