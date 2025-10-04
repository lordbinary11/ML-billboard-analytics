import cv2
import csv
import time
import torch
from ultralytics import YOLO
from deep_sort_realtime.deepsort_tracker import DeepSort

# Load YOLOv8 model (COCO pretrained)
model = YOLO("yolov8n.pt")

# Init DeepSort tracker
tracker = DeepSort(max_age=30)

# Vehicle classes in COCO dataset
vehicle_classes = ["car", "motorcycle", "bus", "truck", "bicycle"]

# Dictionary to count vehicles
vehicle_counts = {cls: 0 for cls in vehicle_classes}
seen_ids = set()

# Open video stream (0 = webcam, or replace with "video.mp4")
cap = cv2.VideoCapture("data/hwy.mp4")

# Get video FPS for smooth playback
fps = int(cap.get(cv2.CAP_PROP_FPS)) or 30

# Define counting line (horizontal across frame center)
line_y = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) * 0.7)

# Setup CSV logging
csv_file = open("vehicle_log.csv", mode="w", newline="")
csv_writer = csv.writer(csv_file)
csv_writer.writerow(["TrackID", "VehicleType", "Frame", "Timestamp (s)"])

start_time = time.time()
frame_num = 0

while True:
    ret, frame = cap.read()
    if not ret:
        break

    frame_num += 1

    # Draw counting line
    cv2.line(frame, (0, line_y), (frame.shape[1], line_y), (0, 0, 255), 2)

    # Run YOLO inference
    results = model(frame, verbose=False)[0]

    detections = []
    for box in results.boxes:
        cls_id = int(box.cls[0])
        cls_name = model.names[cls_id]
        conf = float(box.conf[0])

        if cls_name in vehicle_classes and conf > 0.4:
            x1, y1, x2, y2 = map(int, box.xyxy[0])
            detections.append(([x1, y1, x2 - x1, y2 - y1], conf, cls_name))

    # Update tracker
    tracks = tracker.update_tracks(detections, frame=frame)

    for track in tracks:
        if not track.is_confirmed():
            continue
        track_id = track.track_id
        ltrb = track.to_ltrb()
        x1, y1, x2, y2 = map(int, ltrb)
        cls_name = track.get_det_class()

        # Draw bounding box
        cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
        cv2.putText(frame, f"{cls_name}-{track_id}", (x1, y1 - 5),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)

        # Vehicle center
        center_x = int((x1 + x2) / 2)
        center_y = int((y1 + y2) / 2)

        # Draw red dot at vehicle center
        cv2.circle(frame, (center_x, center_y), 4, (0, 0, 255), -1)

        # Count vehicle only if it crosses the line
        if track_id not in seen_ids and line_y - 5 < center_y < line_y + 5:
            seen_ids.add(track_id)
            if cls_name in vehicle_counts:
                vehicle_counts[cls_name] += 1

            # Log to CSV
            timestamp = round(time.time() - start_time, 2)
            csv_writer.writerow([track_id, cls_name, frame_num, timestamp])

    # Show counts on screen
    y_offset = 30
    for cls, count in vehicle_counts.items():
        cv2.putText(frame, f"{cls}: {count}", (10, y_offset),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 0, 0), 2)
        y_offset += 25

    cv2.imshow("Vehicle Detection + Counting", frame)

    # Sync playback with video FPS
    if cv2.waitKey(int(1000 / fps)) & 0xFF == ord("q"):
        break

cap.release()
csv_file.close()
cv2.destroyAllWindows()
