import sqlite3
from datetime import datetime, timezone

DB_PATH = "traffic_manager.db"

def setup_sample_locations():
    """Add sample billboard locations for testing"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Sample billboard locations
    sample_locations = [
        {
            'billboard_id': 'BB001',
            'location_name': 'Times Square Billboard',
            'camera_id': 'cam01',
            'address': 'Times Square, New York',
            'city': 'New York',
            'state': 'NY',
            'latitude': 40.7580,
            'longitude': -73.9855
        },
        {
            'billboard_id': 'BB002',
            'location_name': 'Highway 101 Billboard',
            'camera_id': 'cam02',
            'address': 'Highway 101, San Francisco',
            'city': 'San Francisco',
            'state': 'CA',
            'latitude': 37.7749,
            'longitude': -122.4194
        },
        {
            'billboard_id': 'BB003',
            'location_name': 'Downtown LA Billboard',
            'camera_id': 'cam03',
            'address': 'Downtown LA, California',
            'city': 'Los Angeles',
            'state': 'CA',
            'latitude': 34.0522,
            'longitude': -118.2437
        },
        {
            'billboard_id': 'BB004',
            'location_name': 'Chicago Loop Billboard',
            'camera_id': 'cam04',
            'address': 'Chicago Loop, Illinois',
            'city': 'Chicago',
            'state': 'IL',
            'latitude': 41.8781,
            'longitude': -87.6298
        }
    ]
    
    # Insert sample locations
    for location in sample_locations:
        cursor.execute("""
            INSERT OR REPLACE INTO billboard_locations 
            (billboard_id, location_name, camera_id, address, city, state, latitude, longitude, created_at, is_active)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            location['billboard_id'],
            location['location_name'],
            location['camera_id'],
            location['address'],
            location['city'],
            location['state'],
            location['latitude'],
            location['longitude'],
            datetime.now(timezone.utc).isoformat(),
            1
        ))
    
    conn.commit()
    conn.close()
    print("✅ Sample billboard locations added successfully!")

if __name__ == "__main__":
    setup_sample_locations()
