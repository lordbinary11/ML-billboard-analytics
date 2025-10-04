from fastapi import FastAPI, Request
from pydantic import BaseModel
from typing import Dict, Optional
from datetime import datetime, timezone
import sqlite3

# ==========================================
# CONFIG
# ==========================================
DB_FILE = "traffic_manager.db"

# Initialize DB
def init_db():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    # Vehicle logs table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS vehicle_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            track_id INTEGER,
            vehicle_type TEXT,
            frame INTEGER,
            timestamp REAL,
            camera_id TEXT,
            received_at TEXT,
            location_name TEXT,
            billboard_id TEXT
        )
    """)
    
    # Cumulative counts table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS cumulative_counts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            camera_id TEXT,
            vehicle_type TEXT,
            count INTEGER,
            updated_at TEXT,
            location_name TEXT,
            billboard_id TEXT
        )
    """)
    
    # Billboard locations table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS billboard_locations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            billboard_id TEXT UNIQUE,
            location_name TEXT,
            camera_id TEXT UNIQUE,
            address TEXT,
            city TEXT,
            state TEXT,
            latitude REAL,
            longitude REAL,
            created_at TEXT,
            is_active BOOLEAN DEFAULT 1
        )
    """)
    
    # Weekly aggregations table for performance
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS weekly_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            billboard_id TEXT,
            week_start_date TEXT,
            week_end_date TEXT,
            vehicle_type TEXT,
            total_count INTEGER,
            daily_averages TEXT,
            created_at TEXT
        )
    """)
    
    conn.commit()
    conn.close()

init_db()

# ==========================================
# FastAPI App
# ==========================================
app = FastAPI(title="Traffic Manager API")

# Request schema for /ingest
class IngestPayload(BaseModel):
    track_id: int
    vehicle_type: str
    frame: int
    timestamp: float
    cumulative_counts: Dict[str, int]
    camera_id: Optional[str] = "cam01"   # Default camera ID if worker doesn't send
    billboard_id: Optional[str] = None
    location_name: Optional[str] = None

# ==========================================
# ENDPOINTS
# ==========================================
@app.post("/ingest")
async def ingest(data: IngestPayload):
    """Receive data from worker node and store in DB"""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()

    # Insert raw log
    cursor.execute("""
        INSERT INTO vehicle_logs (track_id, vehicle_type, frame, timestamp, camera_id, received_at, location_name, billboard_id)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        data.track_id,
        data.vehicle_type,
        data.frame,
        data.timestamp,
        data.camera_id,
        datetime.now(timezone.utc).isoformat(),
        data.location_name,
        data.billboard_id
    ))

    # Update cumulative counts
    for v_type, count in data.cumulative_counts.items():
        cursor.execute("""
            INSERT INTO cumulative_counts (camera_id, vehicle_type, count, updated_at, location_name, billboard_id)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (data.camera_id, v_type, count, datetime.now(timezone.utc).isoformat(), data.location_name, data.billboard_id))

    conn.commit()
    conn.close()

    return {"status": "success", "vehicle_type": data.vehicle_type, "track_id": data.track_id}

@app.get("/logs")
def get_logs(camera_id: Optional[str] = None, limit: int = 50):
    """Fetch recent raw logs"""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    if camera_id:
        cursor.execute("SELECT * FROM vehicle_logs WHERE camera_id=? ORDER BY id DESC LIMIT ?", (camera_id, limit))
    else:
        cursor.execute("SELECT * FROM vehicle_logs ORDER BY id DESC LIMIT ?", (limit,))
    rows = cursor.fetchall()
    conn.close()
    return {"logs": rows}

@app.get("/stats")
def get_stats(camera_id: Optional[str] = None):
    """Fetch cumulative counts (latest snapshot)"""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    if camera_id:
        cursor.execute("""
            SELECT vehicle_type, MAX(count) 
            FROM cumulative_counts
            WHERE camera_id=?
            GROUP BY vehicle_type
        """, (camera_id,))
    else:
        cursor.execute("""
            SELECT vehicle_type, MAX(count)
            FROM cumulative_counts
            GROUP BY vehicle_type
        """)
    rows = cursor.fetchall()
    conn.close()
    return {"stats": {r[0]: r[1] for r in rows}}
