import cv2
import csv
import time
import json
import requests
from ultralytics import YOLO
from deep_sort_realtime.deepsort_tracker import DeepSort

# ================================
# CONFIGURATION
# ================================
VIDEO_SOURCE = "data/highway2.mp4"   # or 0 for webcam
CSV_OUTPUT = "vehicle_log.csv"
SEND_TO_SERVER = True                # Toggle sending results to central server
SERVER_URL = "http://127.0.0.1:8000/ingest"   # Replace with Manager API endpoint
COUNT_DIRECTION = "down"            # 'down' (towards bottom), 'up' (towards top), 'both'
CROSS_BAND = 12                      # half-band in pixels around the line for crossing
CLASS_ANCHOR_RATIO = {              # vertical anchor within bbox: 0=top, 1=bottom
    "truck": 0.85,
    "bus": 0.85,
}

# Billboard Location Configuration
CAMERA_ID = "cam02"                  # This camera's ID
BILLBOARD_ID = "BB002"               # Associated billboard ID
LOCATION_NAME = "Highway 101 Billboard"  # Human-readable location name

# ================================
# MODEL + TRACKER SETUP
# ================================
model = YOLO("yolov8n.pt")   # lightweight model
tracker = DeepSort(max_age=30)

# Vehicle classes in COCO (including pedestrians)
vehicle_classes = ["car", "motorcycle", "bus", "truck", "bicycle", "person"]

# Dictionary to count vehicles
vehicle_counts = {cls: 0 for cls in vehicle_classes}
counted_ids = set()
last_center_y = {}

# Open video
cap = cv2.VideoCapture(VIDEO_SOURCE)
fps = int(cap.get(cv2.CAP_PROP_FPS)) or 30
line_y = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) * 0.7)

# CSV logging
csv_file = open(CSV_OUTPUT, mode="w", newline="")
csv_writer = csv.writer(csv_file)
csv_writer.writerow(["TrackID", "VehicleType", "Frame", "Timestamp (s)"])

start_time = time.time()
frame_num = 0

# ================================
# MAIN LOOP
# ================================
while True:
    ret, frame = cap.read()
    if not ret:
        break

    # Draw counting line (blue)
    cv2.line(frame, (0, line_y), (frame.shape[1], line_y), (255, 0, 0), 2)

    frame_num += 1
    results = model(frame, verbose=False)[0]

    detections = []
    for box in results.boxes:
        cls_id = int(box.cls[0])
        cls_name = model.names[cls_id]
        conf = float(box.conf[0])

        if cls_name in vehicle_classes and conf > 0.4:
            x1, y1, x2, y2 = map(int, box.xyxy[0])
            detections.append(([x1, y1, x2 - x1, y2 - y1], conf, cls_name))

    tracks = tracker.update_tracks(detections, frame=frame)

    for track in tracks:
        if not track.is_confirmed():
            continue

        track_id = track.track_id
        ltrb = track.to_ltrb()
        x1, y1, x2, y2 = map(int, ltrb)
        cls_name = track.get_det_class()
        center_x = int((x1 + x2) / 2)
        anchor_ratio = CLASS_ANCHOR_RATIO.get(cls_name, 0.5)
        center_y = int(y1 + anchor_ratio * (y2 - y1))

        # Draw bounding box (green) and label
        cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 200, 0), 2)
        label = f"{cls_name}-{track_id}"
        cv2.putText(frame, label, (x1, max(0, y1 - 8)), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 200, 0), 2)

        # Draw center point (red)
        cv2.circle(frame, (center_x, center_y), 4, (0, 0, 255), -1)

        # Determine direction using previous center_y
        prev_center_y = last_center_y.get(track_id)
        last_center_y[track_id] = center_y

        is_crossing_band = (line_y - CROSS_BAND) < center_y < (line_y + CROSS_BAND)
        direction_ok = True
        if prev_center_y is not None:
            dy = center_y - prev_center_y  # >0 moving down, <0 moving up
            if COUNT_DIRECTION == "down":
                direction_ok = dy > 0
            elif COUNT_DIRECTION == "up":
                direction_ok = dy < 0
            else:  # 'both'
                direction_ok = True

        # Vehicle crosses the line in desired direction and not yet counted
        if track_id not in counted_ids and is_crossing_band and direction_ok:
            counted_ids.add(track_id)
            if cls_name in vehicle_counts:
                vehicle_counts[cls_name] += 1

            timestamp = round(time.time() - start_time, 2)

            # Log to CSV
            csv_writer.writerow([track_id, cls_name, frame_num, timestamp])

            # Send to central server
            if SEND_TO_SERVER:
                payload = {
                    "track_id": track_id,
                    "vehicle_type": cls_name,
                    "frame": frame_num,
                    "timestamp": timestamp,
                    "cumulative_counts": vehicle_counts,
                    "camera_id": CAMERA_ID,
                    "billboard_id": BILLBOARD_ID,
                    "location_name": LOCATION_NAME
                }
                try:
                    requests.post(SERVER_URL, json=payload, timeout=1)
                except Exception as e:
                    print(f"[WARN] Could not send to server: {e}")

    # Overlay per-class counts (cyan) in top-left
    y_offset = 24
    for v_type in vehicle_counts:
        count = vehicle_counts[v_type]
        cv2.putText(frame, f"{v_type}: {count}", (10, y_offset), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
        y_offset += 24

    # (Optional) Debug view — comment out in production
    cv2.imshow("Worker Debug", frame)
    if cv2.waitKey(int(1000 / fps)) & 0xFF == ord("q"):
        break

cap.release()
csv_file.close()
cv2.destroyAllWindows()
print("✅ Worker finished processing.")
